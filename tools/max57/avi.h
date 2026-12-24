/* Restricted single-RIFF AVI profile shared by the browser and the CE player.
   All stream declarations must match. Never hand a file to a system graph. */
typedef unsigned char B;
typedef unsigned short W;
typedef unsigned U;
typedef struct {U start, end, width, height, usec, hz, channels, frames, codec, audio, bits;} Video;
#define ID(a,b,c,d) ((U)(a)|((U)(b)<<8)|((U)(c)<<16)|((U)(d)<<24))
#define MJPG ID('M','J','P','G')
#define MPNG ID('M','P','N','G')
#define MPG1 ID('m','p','g','1')
#define MP2 0x50
#define MP3 0x55
static U mpeg4Avi(U code){
#ifdef BUNDLED_MP4
    code|=0x20202020u;
    return code==ID('x','v','i','d') || code==ID('d','i','v','x') ||
           code==ID('d','x','5','0') || code==ID('f','m','p','4') ||
           code==ID('m','p','4','v');
#else
    (void)code;return 0;
#endif
}
static U le16(const B *p){return p[0]+((U)p[1]<<8);}
static U le32(const B *p){return le16(p)+(le16(p+2)<<16);}
static U chunk(const B *p,U left){
    if(left<8)return 0;
    U size=le32(p+4);
    if(size>left-8 || size+(size&1)>left-8)return 0;
    return 8+size+(size&1);
}
static U stream(const B *p,U n,U number,Video *v){
    const B *h=0,*fmt=0;
    U len=0;
    while(n){
        U step=chunk(p,n);
        if(!step)return 0;
        U code=le32(p),size=le32(p+4);
        if(code==ID('s','t','r','h')){
            if(h || size<56)return 0;
            h=p+8;
        }else if(code==ID('s','t','r','f')){
            if(fmt)return 0;
            fmt=p+8;len=size;
        }
        p+=step;n-=step;
    }
    if(!h || !fmt || le32(h+28))return 0;
    if(number==0){
        v->codec=le32(h+4);
        if(le32(h)!=ID('v','i','d','s') ||
           (v->codec!=MJPG && v->codec!=MPNG && v->codec!=MPG1 && !mpeg4Avi(v->codec)) ||
           len<40 || le32(fmt)!=40 || le32(fmt+16)!=v->codec ||
           le16(fmt+12)!=1 || le16(fmt+14)!=24)return 0;
        v->width=le32(fmt+4);v->height=le32(fmt+8);
        if(v->codec==MPG1 && ((v->width|v->height)&1))return 0;
        v->frames=le32(h+32);
        U scale=le32(h+20),rate=le32(h+24);
        if(!scale || scale>4000 || !rate || rate>scale*30 || rate<scale)return 0;
        v->usec=scale*1000000u/rate;
        return v->width && v->width<=800 && v->height && v->height<=480 && v->frames;
    }
    if(number!=1 || le32(h)!=ID('a','u','d','s') || le32(h+4)>1 || len<16)return 0;
    v->channels=le16(fmt+2);v->hz=le32(fmt+4);
    v->audio=le16(fmt);v->bits=le16(fmt+14);
    if((v->channels!=1 && v->channels!=2) ||
       (v->hz!=32000 && v->hz!=44100 && v->hz!=48000))return 0;
    if(v->audio==MP2 || v->audio==MP3){
        if(v->bits || len<20 || le16(fmt+16)>len-18)return 0;
        return v->audio==MP3 ? len>=30 && le16(fmt+18)==1 : len>=40 && le16(fmt+18)==2;
    }
    if(v->audio==1){
        if(v->bits!=8 && v->bits!=16)return 0;
    }else if((v->audio!=6 && v->audio!=7) || v->bits!=8)return 0;
    U block=(v->bits/8)*v->channels;
    return le16(fmt+12)==block && le32(fmt+8)==block*v->hz;
}
static U header(const B *p,U n,Video *v){
    const B *main=0;
    U count=0;
    while(n){
        U step=chunk(p,n);
        if(!step)return 0;
        U code=le32(p),size=le32(p+4);
        if(code==ID('a','v','i','h')){
            if(main || size<56)return 0;
            main=p+8;
        }else if(code==ID('L','I','S','T') && size>=4 && le32(p+8)==ID('s','t','r','l')){
            if(!stream(p+12,size-4,count++,v))return 0;
        }
        p+=step;n-=step;
    }
    return main && count && count==le32(main+24) && le32(main+32)==v->width &&
           le32(main+36)==v->height && le32(main+16)==v->frames;
}
#define PREFIX 16384
U inspect(const B *p,U n,U total,Video *v){
    if(n<12 || total<n || le32(p)!=ID('R','I','F','F') ||
       le32(p+8)!=ID('A','V','I',' ') || le32(p+4)!=total-8)return 0;
    U seen=0;
    v->hz=v->channels=v->audio=v->bits=0;
    for(U pos=12;pos<=n-12;){
        U size=le32(p+pos+4),step=chunk(p+pos,total-pos);
        if(!step)return 0;
        if(le32(p+pos)==ID('L','I','S','T') && size>=4){
            U kind=le32(p+pos+8);
            if(kind==ID('m','o','v','i')){
                v->start=pos+12;v->end=pos+8+size;
                return seen && size>=12;
            }
            if(kind==ID('h','d','r','l')){
                if(seen || step>n-pos || !header(p+pos+12,size-4,v))return 0;
                seen=1;
            }
        }
        pos+=step;
    }
    return 0;
}
static U mp4Path(const W *path){
    U i=0;
    while(i<260 && path[i])i++;
    return i<260 && i>=5 && path[i-4]=='.' && (path[i-3]|32)=='m' &&
           (path[i-2]|32)=='p' && path[i-1]=='4';
}
static U mkvPath(const W *path){
#ifndef SNURK_MKV
    (void)path;
    return 0;
#else
    U i=0;
    while(i<260 && path[i])i++;
    return i<260 && i>=5 && path[i-4]=='.' && (path[i-3]|32)=='m' &&
           (path[i-2]|32)=='k' && (path[i-1]|32)=='v';
#endif
}
static U mp4Signature(const B *p,U n){
    if(n<16 || le32(p+4)!=ID('f','t','y','p') || le16(p))return 0;
    U length=p[2]*256u+p[3];
    if(length<16 || length>n || (length&3))return 0;
    for(U i=8;i<length;i+=4){
        if(i==12)continue; /* minor version */
        U brand=le32(p+i);
        if(brand==ID('i','s','o','m') || brand==ID('m','p','4','1') ||
           brand==ID('m','p','4','2'))return 1;
    }
    return 0;
}
static U validPath(const W *path,U folder){
    U i=path[0]=='\\';
    if(path[i]!='M' || path[i+1]!='D' || path[i+2]!='\\')return 0;
    U start=i+3;
    for(i=start;i<260;i++){
        W c=path[i];
        if(!c){
            if(folder)return i==start;
            return i>=start+5 && (mp4Path(path) || mkvPath(path) || (path[i-4]=='.' && (path[i-3]|32)=='a' &&
                   (path[i-2]|32)=='v' && (path[i-1]|32)=='i'));
        }
        if(c=='\\'){
            if(i==start || path[i-1]=='.' || path[i-1]==' ')return 0;
            start=i+1;
        }else if(c<32 || c=='/' || c==':' || c=='"' || c=='*' || c=='?')return 0;
    }
    return 0;
}
