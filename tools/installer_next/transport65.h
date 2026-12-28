/* The worker is the sole owner of the file, libavcodec and waveOut.
 * Only publish a graph after validating and decoding the first packet. */
typedef struct {B *data;U size,recorded,user;volatile U flags;U loops,next,reserved;} Wave;
typedef struct {W tag,channels;U rate,bytes;W block,bits,extra;} WaveFmt;
typedef struct {Wave header;short data[32768];} Slot;
static Slot queue[4];
static U wave,head,depth,thread,window;
static W pathCopy[260];
static volatile U ready,mode,muted,position,request,event;
#define waveOp(i) API(i,U(*)(U))(wave)
#define bufferOp(i,h) API(i,U(*)(U,Wave*,U))(wave,h,sizeof(Wave))
static U reap(void){
    while(depth){
        Wave *h=&queue[head].header;
        if(!(h->flags&1))break;
        if(bufferOp(20,h))return 0;
        position+=h->user;
        head=(head+1)%4;depth--;
    }
    return 1;
}
static U flush(void){
    if(wave && waveOp(21))return 0;
    for(U i=0;depth && i<100;i++){
        if(reap() && !depth)break;
        sleepMs(2);
    }
    return !depth;
}
static U submit(U samples){
    if(t.discard>=samples){t.discard-=samples;return 1;}
    Slot *s=&queue[(head+depth)%4];
    Wave *h=&s->header;
    U n=samples-t.discard,bytes=n*t.channels*2;
    memcpy(s->data,pcm+t.discard*t.channels,bytes);
    t.discard=0;
    *h=(Wave){(B*)s->data,bytes,0,n,0,0,0,0};
    if(bufferOp(18,h))return 0;
    if(bufferOp(19,h)){bufferOp(20,h);return 0;}
    depth++;
    return 1;
}
static void notify(U code){
    mode=0;
    exchange(&event,code);
    API(47,U(*)(U,U,U,U))(window,0x8001,0,0);
}
static U readTrack(File *f){
#ifdef MAX_VORBIS
    if(t.kind==VORBIS)return openVorbis(f,f->size,&t.rate,&t.channels,&t.total);
#endif
    return t.kind==FLAC?flac(f):t.kind==ADTS?adts(f):mp4(f);
}
static U worker(U ignored){
    (void)ignored;
    File *f=&t.file;
    U opened=openFile(f,pathCopy);
    int pending=0;
    if(!opened || !readTrack(f) ||
       !beginDecode(0) || (pending=decode())<=0)goto done;
    WaveFmt fmt={1,t.channels,t.rate,t.rate*2*t.channels,t.channels*2,16,0};
    if(quit || API(17,U(*)(U*,U,WaveFmt*,U,U,U))(&wave,~0u,&fmt,0,0,0)){
        wave=0;goto done;
    }
    U paused=0,ended=0;
    exchange(&ready,1);
    while(!quit){
        U target=exchange(&request,~0u);
        if(target!=~0u){
            if(!flush() || !beginDecode(target))goto error;
            pending=0;ended=0;position=target;
        }
        if(!reap())goto error;
        if(mode!=2 || muted){
            if(depth && !paused){
                if(waveOp(43))goto error;
                paused=1;
            }
            sleepMs(10);continue;
        }
        if(paused && waveOp(44))goto error;
        paused=0;
        if(ended || depth==4){
            if(ended && !depth && request==~0u && mode==2)notify(1);
            sleepMs(5);continue;
        }
        if(!pending)pending=decode();
        if(pending<0)goto error;
        if(!pending)ended=1;
        else if(!submit((U)pending))goto error;
        pending=0;
    }
    goto done;
error:
    if(!quit)notify(3);
done:
    if(wave && flush() && !waveOp(22))wave=0;
#ifdef MAX_VORBIS
    if(t.kind==VORBIS)closeVorbis();
#endif
    ff_close();
    if(opened)closeHandle(f->fd);
    free(t.offset);t.offset=0;
    exchange(&ready,2);
    return 0;
}
static U shutdown(void){
    if(thread){
        exchange(&quit,1);
        if(API(46,U(*)(U,U))(thread,1500))return 0;
        closeHandle(thread);thread=0;
    }
    return !wave;
}
static U success(void){return 0;}
static U unsupported(void){return 0x80004001;}
static U releaseGraph(void){shutdown();return 0;}
static U run(void){
    if(ready!=1)return 0x80004005;
    if(position>=t.total)exchange(&request,0);
    event=0;mode=2;return 0;
}
static U pauseAudio(void){mode=1;return 0;}
static U stop(void){mode=0;event=0;exchange(&request,0);return 0;}
static U getState(U self,U timeout,U *state){
    (void)self;(void)timeout;*state=mode;return 0;
}
static U getEvent(U self,U *code,U *p1,U *p2){
    (void)self;
    U e=exchange(&event,0);
    if(!e)return 0x80004004;
    *code=e;*p1=e==3?0x80004005:0;*p2=0;
    return 0;
}
static U ticks(U *out,U samples){
    Q value=(Q)samples*10000000/t.rate;
    out[0]=(U)value;out[1]=(U)(value>>32);return 0;
}
static U duration(U self,U *out){(void)self;return ticks(out,t.total);}
static U current(U self,U *out){
    (void)self;
    U target=request;
    return ticks(out,target==~0u?position:target);
}
static U seek(U self,U *time,U flags){
    (void)self;
    if(!time || (flags&3)!=1)return 0x80070057;
    Q tick=((Q)time[1]<<32)|time[0];
    if(tick>=(Q)t.total*10000000/t.rate)return 0x80070057;
    exchange(&request,(U)(tick*t.rate/10000000));event=0;return 0;
}
static U volume(U self,int value){(void)self;muted=value<=-10000;return 0;}
static U methods[6][20],*interfaces[6];
static void attach(U *obj){
    for(U i=0;i<6;i++){
        for(U j=0;j<20;j++)methods[i][j]=(U)unsupported;
        methods[i][2]=(U)success;
        interfaces[i]=methods[i];
        obj[1+i]=(U)&interfaces[i];
    }
    methods[0][7]=(U)run;methods[0][8]=(U)pauseAudio;
    methods[0][9]=(U)stop;methods[0][10]=(U)getState;
    methods[1][8]=(U)getEvent;methods[1][12]=(U)success;methods[1][13]=(U)success;
    methods[2][10]=(U)duration;methods[2][12]=(U)current;methods[2][14]=(U)seek;
    methods[3][2]=(U)releaseGraph;
    methods[4][7]=(U)volume;
    obj[9]=0;
}
U loadTrack(U *obj,const W *path,U (*original)(U*,const W*),U (*release)(U*),U *app){
    U kind=format(path);
    if(kind<FLAC)return original(obj,path);
    if(!app || !obj[7] || (obj[4] && !release(obj)) || !shutdown())return 0;
    for(U i=0;i<260;i++)if(!(pathCopy[i]=path[i]))break;
    memset(&t,0,sizeof(t));t.kind=kind;
    window=obj[7];event=mode=muted=quit=ready=position=0;request=~0u;
    U tid=0;
    thread=API(45,U(*)(U,U,U,U,U,U*))(0,262144,(U)worker,0,0x10000,&tid);
    if(!thread)thread=API(45,U(*)(U,U,U,U,U,U*))(0,0,(U)worker,0,0,&tid);
    if(!thread)return 0;
    for(U i=0;!ready && i<500;i++)sleepMs(10);
    if(ready!=1){shutdown();return 0;}
    attach(obj);
    app[10]=1;
    return 1;
}
