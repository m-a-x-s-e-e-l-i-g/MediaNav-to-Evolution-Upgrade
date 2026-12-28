/* GPL-3.0. Private MgrUSB audio provider, WinCE MIPS o32.
 * No global codec registrations. Only the six interfaces held by CDShowManager
 * use these tables. Their lifetime is bounded by the manager's graph release. */
typedef unsigned U;
typedef unsigned char B;
typedef unsigned short W;
typedef unsigned long long Q;
volatile U imports[50] __attribute__((section(".data")));
#define API(i,t) ((t)imports[i])
#define closeHandle API(5,U(*)(U))
#define sleepMs API(7,void(*)(U))
#define exchange API(48,U(*)(volatile U*,U))
void *malloc(U);
void free(void *);
void *memcpy(void *,const void *,U);
void *memset(void *,int,U);
int ff_open(U,const char*,const B*,U);
void ff_close(void);
int ff_send(U,B*,U,long long);
int ff_audio(short*,U,U);
U entry(void){return 1;}

enum {MP3=1,WMA,FLAC,ADTS,M4A,VORBIS};
static U format(const W *s){
    if(!s)return 0;
    U n=0;
    while(n<260 && s[n])n++;
    if(n==260 || n<5)return 0;
    const W *p=s+n-4;
    if(*p=='.'){
        U tail=((p[1]|32)<<16)|((p[2]|32)<<8)|(p[3]|32);
        if(tail==0x6d7033)return MP3;
        if(tail==0x776d61)return WMA;
        if(tail==0x616163)return ADTS;
        if(tail==0x6d3461)return M4A;
#ifdef MAX_VORBIS
        if(tail==0x6f6767 || tail==0x6f6761)return VORBIS;
#endif
    }
    return p[-1]=='.' && (*p|32)=='f' && (p[1]|32)=='l' &&
           (p[2]|32)=='a' && (p[3]|32)=='c' ? FLAC : 0;
}
U scan(U suffix,U mp3,const W *name){
    (void)suffix;(void)mp3;
    U kind=format(name);
    return kind==MP3 || kind>=FLAC;
}
U playlist(U self,const W *name){
    (void)self;
    U kind=format(name);
    return kind>=FLAC ? MP3 : kind;
}

enum {CACHE=32768, LIMIT=131072, MAX_PACKETS=262144};
typedef struct {
    U fd,size,base,used;
    B cache[CACHE];
} File;
static U openFile(File *f,const W *path){
    U high=0;
    f->used=0;f->base=0;
    f->fd=API(1,U(*)(const W*,U,U,U,U,U,U))(path,0x80000000,3,0,3,0,0);
    if(f->fd==~0u)return 0;
    f->size=API(4,U(*)(U,U*))(f->fd,&high);
    if(!high && f->size>=8 && f->size<0x80000000)return 1;
    closeHandle(f->fd);
    return 0;
}
static U readAt(File *f,U pos,B *dst,U n){
    if(!n || pos>f->size || n>f->size-pos)return 0;
    while(n){
        U i=pos-f->base;
        if(i>=f->used){
            if(API(3,U(*)(U,U,U,U))(f->fd,pos,0,0)!=pos)return 0;
            f->base=pos;f->used=i=0;
            U want=f->size-pos;
            if(want>CACHE)want=CACHE;
            if(!API(2,U(*)(U,B*,U,U*,U))(f->fd,f->cache,want,&f->used,0) || f->used!=want){
                f->used=0;
                return 0;
            }
        }
        U take=f->used-i;
        if(take>n)take=n;
        memcpy(dst,f->cache+i,take);
        pos+=take;dst+=take;n-=take;
    }
    return 1;
}
static U be(const B *p){return (U)p[0]<<24|p[1]<<16|p[2]<<8|p[3];}
static U word(File *f,U pos){B b[4];return readAt(f,pos,b,4)?be(b):0;}
typedef struct {U start,end;} Box;
static Box nextBox(File *f,U *pos,U end,U *type){
    U p=*pos;
    Box empty={0,0};
    *pos=end;
    if(p>=end || end-p<8)return empty;
    U size=word(f,p),head=8;
    *type=word(f,p+4);
    if(!size)size=end-p;
    else if(size==1){
        if(end-p<16 || word(f,p+8))return empty;
        size=word(f,p+12);head=16;
    }
    if(size<head || size>end-p)return empty;
    *pos=p+size;
    return (Box){p+head,*pos};
}
static Box findBox(File *f,Box parent,U key){
    U i=parent.start,type=0;
    for(U j=0;i<parent.end && j<4096;j++){
        Box b=nextBox(f,&i,parent.end,&type);
        if(type==key)return b;
    }
    return (Box){0,0};
}
#define BOX(b,key) findBox(f,b,be((const B*)key))
static Box movie(File *f){
    Box root={0,f->size};
    return BOX(root,"moov");
}
static U skipId3(File *f){
    B b[10];
    if(!readAt(f,0,b,10) || be(b)>>8!=0x494433)return 0;
    if(be(b+6)&0x80808080)return f->size;
    return 10+((b[3]==4 && (b[5]&16))?10:0)+(b[6]<<21)+(b[7]<<14)+(b[8]<<7)+b[9];
}
typedef struct {
    File file;
    U kind,rate,channels,total,trim,first,cursor,count,index,frame,discard;
    U *offset;
    B extra[34],data[LIMIT+64];
} Track;
static Track t;
static volatile U quit;
#ifdef MAX_VORBIS
U usbRead(void *file,U pos,B *dst,U n){
    return (file!=&t.file || !quit) && readAt(file,pos,dst,n);
}
int openVorbis(void *,U,U *,U *,U *);
int seekVorbis(U,U);
int decodeVorbis(short *);
void closeVorbis(void);
void vorbisTags(void *,U,B *);
#endif
static U aac(U index,U channels){
    const U rates[]={96000,88200,64000,48000,44100,32000,24000,22050,16000,12000,11025,8000};
    if(index<3 || index>=12 || !channels || channels>2)return 0;
    t.rate=rates[index];t.channels=channels;
    t.extra[0]=16+(index>>1);t.extra[1]=(index<<7)|(channels<<3);
    return 1;
}
static U adts(File *f){
    U pos=skipId3(f);
    U capacity=f->size/8;
    if(capacity>MAX_PACKETS)capacity=MAX_PACKETS;
    t.offset=malloc(capacity*sizeof(U));
    if(!t.offset)return 0;
    while(pos<f->size && !quit){
        B b[7];
        if(!readAt(f,pos,b,7))return 0;
        if(f->size-pos==128 && be(b)>>8==0x544147)break;
        if(b[0]!=255 || (b[1]&246)!=240 || b[2]>>6!=1 || (b[6]&3))return 0;
        U idx=(b[2]>>2)&15,ch=((b[2]&1)<<2)|(b[3]>>6);
        U size=((b[3]&3)<<11)+(b[4]<<3)+(b[5]>>5),head=(b[1]&1)?7:9;
        if(size<=head || size>f->size-pos || t.count>=capacity)return 0;
        if(t.count && (t.channels!=ch || t.extra[0]!=16+(idx>>1) || (t.extra[1]>>7)!=(idx&1)))return 0;
        if(!t.count && !aac(idx,ch))return 0;
        t.offset[t.count++]=pos;
        pos+=size;
    }
    t.total=t.count*1024;
    return t.total && !quit;
}
static U rows(File *f,Box b,U width){
    if(b.end-b.start<8)return 0;
    U n=word(f,b.start+4);
    return n && n<=(b.end-b.start-8)/width?n:0;
}
/* MPEG-4 descriptor lengths are base-128, at most four octets. */
static U descriptor(File *f,Box *b,U tag,U skip){
    if(skip>b->end-b->start)return 0;
    U p=b->start+skip,n=0;
    B c;
    if(p>=b->end || !readAt(f,p++,&c,1) || c!=tag)return 0;
    for(U i=0;i<4 && p<b->end;i++){
        if(!readAt(f,p++,&c,1))return 0;
        n=n*128+(c&127);
        if(!(c&128)){
            if(n>b->end-p)return 0;
            *b=(Box){p,p+n};
            return 1;
        }
    }
    return 0;
}
static U mp4(File *f){
    Box moov=movie(f),trak={0,0},media={0,0};
    U p=moov.start,type=0;
    for(U k=0;p<moov.end && k<512;k++){
        trak=nextBox(f,&p,moov.end,&type);
        if(type!=be((B*)"trak"))continue;
        media=BOX(trak,"mdia");
        Box handler=BOX(media,"hdlr");
        if(handler.end-handler.start>=12 && word(f,handler.start+8)==be((B*)"soun"))break;
        media=(Box){0,0};
    }
    Box table=BOX(BOX(media,"minf"),"stbl"),desc=BOX(table,"stsd");
    if(!media.end || desc.end-desc.start<8 || word(f,desc.start+4)!=1)return 0;
    desc.start+=8;
    Box entry=BOX(desc,"mp4a");
    if(entry.end-entry.start<28 || word(f,entry.start+8)>>16)return 0;
    entry.start+=28;
    Box es=BOX(entry,"esds");
    if(!descriptor(f,&es,3,4) || es.end-es.start<3 || (word(f,es.start)&0xe000) ||
       !descriptor(f,&es,4,3) || es.end-es.start<13 || word(f,es.start)>>24!=64 ||
       !descriptor(f,&es,5,13) || es.end-es.start<2)return 0;
    B asc[2];
    if(!readAt(f,es.start,asc,2) || asc[0]>>3!=2 || (asc[1]&7) ||
       !aac(((asc[0]&7)<<1)|(asc[1]>>7),(asc[1]>>3)&15))return 0;
    Box sizes=BOX(table,"stsz"),chunks=BOX(table,"stco"),map=BOX(table,"stsc");
    U step=4;
    if(!chunks.end){chunks=BOX(table,"co64");step=8;}
    U nc=rows(f,chunks,step),nm=rows(f,map,12);
    if(!nc || !nm || sizes.end-sizes.start<12)return 0;
    U fixed=word(f,sizes.start+4),n=word(f,sizes.start+8);
    if(!n || n>MAX_PACKETS || nc>n || nm>nc || (!fixed && n>(sizes.end-sizes.start-12)/4))return 0;
    t.offset=malloc(2*n*sizeof(U));
    if(!t.offset)return 0;
    U next=1,per=0,r=0;
    for(U c=1;c<=nc && !quit;c++){
        if(c==next){
            U a=map.start+8+r*12;
            if(word(f,a)!=c || word(f,a+8)!=1)return 0;
            per=word(f,a+4);
            next=++r<nm?word(f,a+12):nc+1;
            if(!per || next<=c || next>nc+1)return 0;
        }
        U a=chunks.start+8+(c-1)*step;
        if(step==8 && word(f,a))return 0;
        U off=word(f,a+step-4);
        if(per>n-t.count)return 0;
        for(U j=0;j<per;j++){
            U size=fixed?fixed:word(f,sizes.start+12+4*t.count);
            if(!size || size>8191 || off>f->size || size>f->size-off)return 0;
            t.offset[2*t.count]=off;t.offset[2*t.count+1]=size;
            t.count++;off+=size;
        }
    }
    if(t.count!=n || r!=nm)return 0;
    t.total=n*1024;
    Box md=BOX(media,"mdhd"),el=BOX(BOX(trak,"edts"),"elst");
    if(md.end-md.start>=20 && !(word(f,md.start)>>24) && word(f,md.start+12)==t.rate){
        U duration=word(f,md.start+16);
        if(duration<=t.total && t.total-duration<1024)t.total=duration;
        if(el.end-el.start>=20 && !word(f,el.start) && word(f,el.start+4)==1){
            U trim=word(f,el.start+12);
            if(trim<t.total && trim<=8192){t.trim=trim;t.total-=trim;}
        }
    }
    return t.total>0;
}
#include "packets65.h"
#include "transport65.h"
#include "tags65.h"
