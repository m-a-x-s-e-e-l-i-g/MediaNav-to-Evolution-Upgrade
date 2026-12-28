/* FLAC frames have no byte length. Verify header CRC and the expected
 * frame/sample number, including the short final fixed-block frame. */
static U header(B *b,U n,U *at,U *samples){
    if(n<6 || b[0]!=255 || (b[1]&254)!=248 || b[3]&1 || (b[3]>>4)>10)return 0;
    U block=b[2]>>4,rate=b[2]&15,i=4,k=0,v=b[i++];
    if(!block || rate==15)return 0;
    if(v&128){
        while(k<8 && v&(128>>k))k++;
        if(k<2 || k>7 || n<k+5)return 0;
        v&=127>>k;
        while(--k){
            if((b[i]&192)!=128 || v>0x3ffffff)return 0;
            v=(v<<6)|(b[i++]&63);
        }
    }
    if(i+1>=n)return 0;
    if(block==6)block=1+b[i++];
    else if(block==7){block=1+256*b[i]+b[i+1];i+=2;}
    else block=block==1?192:block<=5?576u<<(block-2):256u<<(block-8);
    i+=rate==12?1:rate>=13?2:0;
    if(i>=n || block>16384)return 0;
    U crc=0;
    for(U j=0;j<i;j++){
        crc^=b[j];
        for(U h=0;h<8;h++)crc=((crc<<1)^((crc&128)?7:0))&255;
    }
    if(crc!=b[i])return 0;
    if(!(b[1]&1)){
        if(v>~0u/t.frame)return 0;
        v*=t.frame;
    }
    *at=v;*samples=block;
    return v<t.total && block<=t.total-v;
}
static U flac(File *f){
    U p=skipId3(f);
    if(word(f,p)!=0x664c6143 || (word(f,p+4)&0x7fffffff)!=34 || !readAt(f,p+8,t.extra,34))return 0;
    t.rate=be(t.extra+10)>>12;
    t.channels=1+((t.extra[12]>>1)&7);
    t.frame=be(t.extra)&65535;
    t.total=be(t.extra+14);
    if((t.extra[13]&15) || !t.total || !t.frame || t.frame>16384 || t.channels>2 ||
       t.rate<8000 || t.rate>48000)return 0;
    p+=4;
    for(U i=0;i<1024 && p<=f->size-4;i++){
        U tag=word(f,p),len=tag&0xffffff;
        if(len>f->size-p-4)return 0;
        p+=4+len;
        if(tag>>31){t.first=t.cursor=p;return p<f->size;}
    }
    return 0;
}
static U locateFlac(U target){
    U lo=t.first,hi=t.file.size,found=0;
    while(hi-lo>2*LIMIT && !quit){
        U mid=lo+(hi-lo)/2,v=0,samples=0;
        if(!readAt(&t.file,mid,t.data,LIMIT))return 0;
        U i=0;
        for(;i<LIMIT-16;i++)if(t.data[i]==255 && header(t.data+i,LIMIT-i,&v,&samples))break;
        if(i==LIMIT-16)break;
        if(v>target)hi=mid;
        else {lo=mid+i;found=v;}
    }
    t.cursor=lo;t.index=found;t.discard=target-found;
    return 1;
}
static U beginDecode(U target){
    ff_close();
    if(target>=t.total)target=0;
#ifdef MAX_VORBIS
    if(t.kind==VORBIS)return seekVorbis(target,t.total);
#endif
    if(t.kind==FLAC)return locateFlac(target) && ff_open(1,"flac",t.extra,34);
    target+=t.trim;
    t.index=target/1024;
    if(t.index)t.index--; /* restore AAC overlap before the requested frame */
    t.discard=target-1024*t.index;
    return ff_open(1,"aac_fixed",t.extra,2);
}
static short pcm[32768];
static int decode(void){
#ifdef MAX_VORBIS
    if(t.kind==VORBIS)return decodeVorbis(pcm);
#endif
    File *f=&t.file;
    U n=0,expected=1024,take;
    if(t.kind==FLAC){
        if(t.index==t.total)return 0;
        U pos=t.cursor,at,samples;
        U available=f->size-pos;
        U maximum=be(t.extra+7)>>8;
        if(!maximum || maximum>LIMIT-16)maximum=LIMIT-16;
        U bytes=available<maximum+16?available:maximum+16;
        if(!readAt(f,pos,t.data,bytes) || !header(t.data,bytes,&at,&expected) || at!=t.index)return -1;
        if(t.index+expected==t.total)n=available;
        else {
            for(n=6;n<bytes;n++)
                if(t.data[n]==255 && header(t.data+n,bytes-n,&at,&samples) && at==t.index+expected)break;
            if(n==bytes)return -1;
        }
        if(n>maximum)return -1;
        t.cursor+=n;t.index+=expected;take=expected;
    }else{
        if(t.index>=t.count)return 0;
        U off;
        if(t.kind==ADTS){
            B b[7];
            off=t.offset[t.index];
            if(!readAt(f,off,b,7))return -1;
            U head=b[1]&1?7:9;
            n=((b[3]&3)<<11)+(b[4]<<3)+(b[5]>>5)-head;
            off+=head;
        }else{
            off=t.offset[2*t.index];n=t.offset[2*t.index+1];
        }
        if(!n || n>8191 || !readAt(f,off,t.data,n))return -1;
        take=t.total+t.trim-1024*t.index++;
        if(take>1024)take=1024;
    }
    if(!ff_send(1,t.data,n,0) || ff_audio(pcm,t.rate,t.channels)!=(int)expected)return -1;
    return (int)take;
}
