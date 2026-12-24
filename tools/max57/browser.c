#include "avi.h"
/* The original mapping belongs to MgrUSB. Render an augmented snapshot for this
   dialog only. Music indexes, the current highlight and all IPC stay native. */
typedef struct {
    U count;
    B flags[8];
    U mode;
    W path[260];
    /* Keep a blank guard row for the native last-page renderer. */
    W names[5001][60];
} List;
_Static_assert(__builtin_offsetof(List,names)==0x218,"USB layout");
typedef struct {
    List *copy;
    U original;
    U owner;
    U active;
    B *prefix;
} State;
extern State videoState;
extern B *app;
extern const U *systemManager;
extern void *iat_1852c4;
extern void *iat_1852bc;
/* Same media gate as MgrUSB Run (0x11514) and AppMain USB resume
   (0xd5358). Despite its firmware name, FadeOut sends mute=0.
   Never change system mute, source, volume or USB transport. */
static void videoAudio(void){
    const U *sys=systemManager;
    if(!sys)return;
    U index=sys[0xac/4];
    if(!index || index>9 || sys[0x84/4+index]!=2 ||
       sys[0x23bc/4] || sys[0x23c0/4] || sys[0x23e8/4] ||
       sys[0x22e0/4] || sys[0xe4/4])return;
    U mute=0;
    U result=((U(*)(U,U,U,U,U*))iat_1852c4)(21,3,0x8b,4,&mute);
    ((void(*)(U,U,const W*,U))iat_1852bc)(21,3,L"MAX56 video USB media start result=%u",result);
}
extern U originalTap(U owner,U key,U event);
#define API(addr) (addr)
extern void *iat_1851d0;
extern void *iat_185220;
extern void *iat_185100;
extern void *iat_215004;
extern void *iat_185114;
extern void *iat_185084;
extern void *iat_185028;
extern void *iat_185080;
extern void *iat_18506c;
extern void *iat_185014;
extern void *iat_185000;
#define alloc ((void*(*)(U))API(iat_1851d0))
#define copyBytes ((void*(*)(void*,const void*,U))API(iat_185220))
#define first ((U(*)(W*,void*))API(iat_185100))
#define nextFile ((U(*)(U,void*))API(iat_215004))
#define findClose ((U(*)(U))API(iat_185114))
#define openFile ((U(*)(const W*,U,U,U,U,U,U))API(iat_185084))
#define closeFile ((U(*)(U))API(iat_185028))
#define readFile ((U(*)(U,void*,U,U*,U))API(iat_185080))
#define launch ((U(*)(const W*,W*,U,U,U,U,U,U,U,U*))API(iat_18506c))
#define message ((U(*)(U,const W*,const W*,U))API(iat_185014))
#define tick ((U(*)(void))API(iat_185000))
static U add(W *path,const W *name){
    U n=0,i=0;
    while(n<260 && path[n])n++;
    while(i<60 && n+i<260 && name[i]){
        if(name[i]=='\\')return 0;
        path[n+i]=name[i];i++;
    }
    if(i>=60 || n+i>=260)return 0;
    path[n+i]=0;
    return validPath(path,0);
}
static U same(List *a,List *b){
    if(a->mode!=b->mode)return 0;
    for(U i=0;i<260;i++){
        if(a->path[i]!=b->path[i])return 0;
        if(!a->path[i])return 1;
    }
    return 0;
}
static U accept(W *path,U bytes){
    if(bytes<256)return 0;
#ifndef SNURK_MKV
    if(bytes>0x7fffffffu)return 0;
#endif
    U file=openFile(path,0x80000000u,1,0,3,0x80,0);
    if(file==~0u)return 0;
    U n=0,want=bytes<PREFIX?bytes:PREFIX;
    Video meta;
    U ok=readFile(file,videoState.prefix,want,&n,0);
    closeFile(file);
    if(mkvPath(path))return ok && n==want && le32(videoState.prefix)==0xa3df451a;
    return ok && n==want && (mp4Path(path)?mp4Signature(videoState.prefix,n):
                             inspect(videoState.prefix,n,bytes,&meta));
}
U populate(U owner,List *src){
    State *s=&videoState;
    s->active=0;
    if(!src)return 0;
    U n=src->count;
    if(n>=5000 || src->mode!=1 || !validPath(src->path,1))return n;
    W path[260];
    copyBytes(path,src->path,sizeof(path));
    U len=0;
    while(len<260 && path[len])len++;
    if(len>254)return n;
    struct {U attr,time[6],high,low,oid;W name[264];} data;
    U start=tick(),scanned=0;
    List *dst=0;
#ifdef SNURK_MKV
    const U passes=3;
#else
    const U passes=2;
#endif
    for(U pass=0;pass<passes && scanned<256 && tick()-start<=300;pass++){
        copyBytes(path+len,pass==2?L"*.mkv":pass?L"*.mp4":L"*.avi",12);
        U find=first(path,&data);
        if(find==~0u)continue;
        if(!s->copy)s->copy=alloc(sizeof(List));
        if(!s->prefix)s->prefix=alloc(PREFIX);
        if(!s->copy || !s->prefix){findClose(find);return n;}
        if(!dst){
            dst=s->copy;
            copyBytes(dst,src,0x218+120*n);
        }
        do{
            if(++scanned>256 || tick()-start>300)break;
            if(data.attr&0x16 || data.high>=256 || (data.high && !pass))continue;
            path[len]=0;
            if(!add(path,data.name) || !accept(path,data.high?~0u:data.low))continue;
            W *out=dst->names[dst->count++];
            U i=0;
            while(data.name[i]){out[i]=data.name[i];i++;}
            out[i]=0;
        }while(dst->count<5000 && nextFile(find,&data));
        findClose(find);
        if(dst->count==5000)break;
    }
    if(dst && dst->count>n && src->count==n && same(src,dst)){
        s->owner=owner;s->original=n;s->active=1;
    }
    if(!s->active)return n;
    dst->names[dst->count][0]=0;
    return dst->count;
}
List *render(U owner,List *src){
    State *s=&videoState;
    return s->active && s->owner==owner?s->copy:src;
}
U tap(U owner,U key,U event){
    State *s=&videoState;
    if(s->active && owner==s->owner && key>=1002 && key<=1004){
        U page=*(U*)(owner+0x4598);
        if(page>1666 || *(U*)(owner+0x45b0))return 0;
        U row=3*page+key-1002;
        List *src=*(List**)(app+0xcc),*dst=s->copy;
        if(!src || src->count!=s->original || !same(src,dst) || row>=dst->count)return 0;
        if(row>=s->original){
            W path[260];
            copyBytes(path,dst->path,sizeof(path));
            U info[4];
            if(add(path,dst->names[row]) &&
               launch(L"\\Storage Card\\System\\MaxVideo.exe",path,0,0,0,0,0,0,0,info)){
                closeFile(info[1]);closeFile(info[0]);
                videoAudio();
            }else message(0,L"Unable to open SnurkPlayer.",L"USB",0x10);
            return 0;
        }
    }
    return originalTap(owner,key,event);
}
