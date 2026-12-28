/* GPL-3.0. Private fixed-point Vorbis decoder for MaxAudio, CE MIPS O32. */
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <errno.h>
#include "ivorbisfile.h"

typedef unsigned U;
typedef unsigned char B;
typedef struct {void *file; U bytes, pos;} Reader;
extern U usbRead(void *,U,B *,U);
extern void usbComment(B *,B *,U);
static OggVorbis_File stream;
static Reader input;
static U active,remaining,channels;
int abs(int x){return x<0?-x:x;}
long labs(long x){return x<0?-x:x;}

/* The freestanding CE link supplies no C runtime sorting or buffer comparison.
 * Both Tremor callers sort arrays of pointers. Use bounded-stack heapsort. */
static void sift(void **a,U i,U n,int (*cmp)(const void *,const void *)){
    while(i<n/2){
        U c=i*2+1;
        if(c+1<n && cmp(a+c,a+c+1)<0)c++;
        if(cmp(a+i,a+c)>=0)break;
        void *tmp=a[c];a[c]=a[i];a[i]=tmp;
        i=c;
    }
}
void qsort(void *base,size_t count,size_t width,int (*cmp)(const void *,const void *)){
    if(width!=sizeof(void*) || count<2)return;
    void **a=base;
    for(U i=count/2;i;i--)sift(a,i-1,count,cmp);
    for(U n=count-1;n;n--){
        void *tmp=a[0];a[0]=a[n];a[n]=tmp;
        sift(a,0,n,cmp);
    }
}
int memcmp(const void *x,const void *y,size_t n){
    const B *a=x,*b=y;
    for(U i=0;i<n;i++)if(a[i]!=b[i])return a[i]-b[i];
    return 0;
}

static size_t readBytes(void *dst,size_t size,size_t count,void *opaque){
    Reader *r=opaque;
    if(!size || !count || r->pos==r->bytes)return 0;
    U available=(r->bytes-r->pos)/size;
    if(count>available)count=available;
    U n=size*count;
    if(!dst || !n || !usbRead(r->file,r->pos,dst,n)){errno=EIO;return 0;}
    r->pos+=n;
    return count;
}
static int reposition(void *opaque,ogg_int64_t off,int whence){
    Reader *r=opaque;
    if(whence!=SEEK_SET && whence!=SEEK_CUR && whence!=SEEK_END)return -1;
    U base=whence==SEEK_SET?0:whence==SEEK_CUR?r->pos:r->bytes;
    if(off<-(ogg_int64_t)base || off>(ogg_int64_t)(r->bytes-base))return -1;
    r->pos=base+off;
    return 0;
}
static long tell(void *opaque){return ((Reader*)opaque)->pos;}

static U le32(const B *b){
    return b[0]|(U)b[1]<<8|(U)b[2]<<16|(U)b[3]<<24;
}
/* Single logical Vorbis stream only. The identification packet must occupy
 * the complete first page. Reject Opus and other Ogg codecs before opening. */
static int identify(void *file,U bytes,B *h){
    if(bytes<86 || !usbRead(file,0,h,58))return 0;
    U hz=le32(h+40);
    return !memcmp(h,"OggS\0\2",6) && !le32(h+18) && h[26]==1 && h[27]==30 &&
           !memcmp(h+28,"\1vorbis",7) && !le32(h+35) && h[39]>=1 && h[39]<=2 &&
           hz>=8000 && hz<=48000 && (h[56]&15)>=6 && (h[56]>>4)<=13 &&
           (h[56]&15)<=(h[56]>>4) && (h[57]&1);
}
static int hasEnd(void *file,U bytes,U serial){
    U n=bytes>65307?65307:bytes;
    B *buf=malloc(n);
    if(!buf)return 0;
    int ok=0;
    if(usbRead(file,bytes-n,buf,n)){
        for(U i=n-26;i-- >0;){
            B *p=buf+i;
            if(*p!='O' || memcmp(p,"OggS\0",5) || !(p[5]&4) || le32(p+14)!=serial)continue;
            U len=27+p[26];
            if(len>n-i)continue;
            for(U j=0;j<p[26];j++)len+=p[27+j];
            if(len==n-i){
                U checksum=le32(p+22),head=27+p[26];
                ogg_page page={p,head,p+head,len-head};
                ogg_page_checksum_set(&page);
                ok=le32(p+22)==checksum;
                break;
            }
        }
    }
    free(buf);
    return ok;
}
void closeVorbis(void){
    if(active)ov_clear(&stream);
    active=0;
}
int openVorbis(void *file,U bytes,U *rate,U *ch,U *total){
    B h[58];
    if(!identify(file,bytes,h) || !hasEnd(file,bytes,le32(h+14)))return 0;
    input=(Reader){file,bytes,0};
    ov_callbacks cb={readBytes,reposition,NULL,tell};
    if(ov_open_callbacks(&input,&stream,NULL,0,cb))return 0;
    active=1;
    vorbis_info *info=ov_info(&stream,0);
    ogg_int64_t samples=ov_pcm_total(&stream,-1);
    if(ov_streams(&stream)!=1 || !info || info->channels!=h[39] ||
       (U)info->rate!=le32(h+40) || samples<=0 || samples>0x7fffffff)return 0;
    *rate=info->rate;*ch=channels=info->channels;
    *total=remaining=(U)samples;
    return 1;
}
int seekVorbis(U target,U total){
    if(!active || target>=total)return 0;
    if((target || remaining!=total) && ov_pcm_seek(&stream,target))return 0;
    remaining=total-target;
    return 1;
}
int decodeVorbis(short *dst){
    if(!active)return -1;
    U done=0,limit=remaining<2048?remaining:2048;
    while(done<limit){
        int link=0;
        long n=ov_read(&stream,(char*)(dst+done*channels),(limit-done)*channels*2,&link);
        if(n<=0 || link || n%(channels*2))return -1;
        done+=n/(channels*2);
    }
    remaining-=done;
    return done;
}

/* The scanner may run concurrently with playback. Inspect only the first
 * two packets using independent framing state and a bounded comment budget. */
void vorbisTags(void *file,U bytes,B *obj){
    B h[58];
    if(!identify(file,bytes,h))return;
    ogg_sync_state sync;
    ogg_stream_state os;
    ogg_page page;
    ogg_packet packet;
    Reader r={file,bytes,0};
    if(ogg_sync_init(&sync))return;
    if(ogg_stream_init(&os,(int)le32(h+14))){ogg_sync_clear(&sync);return;}
    while(r.pos<1024*1024){
        int ret=ogg_sync_pageout(&sync,&page);
        if(ret<0)break;
        if(!ret){
            char *buf=ogg_sync_buffer(&sync,4096);
            U n=readBytes(buf,1,4096,&r);
            if(!n || ogg_sync_wrote(&sync,n))break;
            continue;
        }
        if(ogg_stream_pagein(&os,&page))break;
        while((ret=ogg_stream_packetout(&os,&packet))>0){
            if(packet.packetno==0)continue;
            B *p=packet.packet;
            if(packet.bytes<16 || memcmp(p,"\3vorbis",7))goto done;
            U n=(U)packet.bytes-11,skip=le32(p+7);
            if(skip>n-4)goto done;
            p+=11+skip;n-=skip;
            U count=le32(p);p+=4;n-=4;
            for(U j=0;j<count && j<1024 && n>=4;j++){
                U len=le32(p);p+=4;n-=4;
                if(len>n)break;
                usbComment(obj,p,len);
                n-=len;p+=len;
            }
            goto done;
        }
        if(ret<0)break;
    }
done:
    ogg_stream_clear(&os);
    ogg_sync_clear(&sync);
}
