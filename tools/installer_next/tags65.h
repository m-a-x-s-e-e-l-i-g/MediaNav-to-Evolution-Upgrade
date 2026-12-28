/* Fill the existing CID3 fields. Keep native ID3 handling for ADTS. */
static U little(File *f,U p){
    return __builtin_bswap32(word(f,p));
}
static void textBytes(B *obj,U field,const B *b,U n){
    W *dest=(W*)(obj+field*520);
    U at=0;
    for(U i=0;i<n && b[i] && at<259;){
        U c=b[i++];
        if(c>=128){
            U extra=c>=240?3:c>=224?2:1;
            if(c<194 || c>244 || n-i<extra)break;
            c&=63>>extra;
            for(U j=0;j<extra;j++){
                if((b[i]&192)!=128)return;
                c=(c<<6)|(b[i++]&63);
            }
            if(c>0x10ffff || (c>=0xd800 && c<=0xdfff) ||
               (extra==2 && c<2048) || (extra==3 && c<65536))break;
            if(c>65535){
                if(at==258)break;
                c-=65536;dest[at++]=0xd800+(c>>10);c=0xdc00+(c&1023);
            }
        }
        dest[at++]=c;
    }
    dest[at]=0;
    if(at){
        const U flags[]={4,2,1,16};
        *(U*)(obj+0xe40)|=flags[field];
        B *raw=obj+0x820+260*field;
        if(n>259)n=259;
        memcpy(raw,b,n);raw[n]=0;
    }
}
static void textTag(File *f,B *obj,U field,U start,U n){
    B b[1024];
    if(n>sizeof(b))n=sizeof(b);
    if(readAt(f,start,b,n))textBytes(obj,field,b,n);
}
#ifdef MAX_VORBIS
/* Decode METADATA_BLOCK_PICTURE in libogg's temporary packet. */
static void commentPicture(B *obj,B *data,U n){
    B *dst=*(B**)(obj+0xe44);
    if(!dst || *(U*)(obj+0xc34) || !n || n%4)return;
    U bits=0,value=0,bytes=0;
    for(U i=0;i<n;i++){
        U c=data[i],digit;
        if(c>='A' && c<='Z')digit=c-'A';
        else if(c>='a' && c<='z')digit=c-'a'+26;
        else if(c>='0' && c<='9')digit=c-'0'+52;
        else if(c=='+')digit=62;
        else if(c=='/')digit=63;
        else if(c=='=' && (i==n-1 || (i==n-2 && data[i+1]=='=')))break;
        else return;
        value=(value<<6)|digit;
        bits+=6;
        if(bits>=8){bits-=8;data[bytes++]=value>>bits;}
    }
    if(bytes<40 || be(data)!=3)return;
    U mime=be(data+4);
    if(mime>bytes-40)return;
    U description=be(data+8+mime);
    if(description>bytes-40-mime)return;
    U start=32+mime+description,size=bytes-start;
    U sig=be(data+start);
    if(size>8*1024*1024 || be(data+start-4)!=size ||
       ((sig>>8)!=0xffd8ff && sig!=0x89504e47))return;
    memcpy(dst,data+start,size);
    *(U*)(obj+0xc34)=size;
    *(U*)(obj+0xe40)|=8;
}
void usbComment(B *obj,B *b,U n){
    const char *names[]={"artist=","album=","title=","genre=","metadata_block_picture="};
    for(U k=0;k<5;k++){
        U i=0;
        while(i<n && names[k][i] && (b[i]|32)==((U)names[k][i]|32))i++;
        if(!names[k][i] && n>i){
            if(k==4)commentPicture(obj,b+i,n-i);
            else textBytes(obj,k,b+i,n-i);
            return;
        }
    }
}
#endif
static void artwork(File *f,B *obj,U p,U n){
    B *dst=*(B**)(obj+0xe44);
    if(!dst || n<8 || n>8*1024*1024 || *(U*)(obj+0xc34))return;
    U sig=word(f,p);
    if((sig>>8)!=0xffd8ff && sig!=0x89504e47)return;
    if(readAt(f,p,dst,n)){
        *(U*)(obj+0xc34)=n;
        *(U*)(obj+0xe40)|=8;
    }
}
static void vorbis(File *f,B *obj,U p,U end){
    if(end-p<8)return;
    U skip=little(f,p);
    if(skip>end-p-8)return;
    p+=4+skip;
    U count=little(f,p);p+=4;
    const char *names[]={"artist=","album=","title=","genre="};
    for(U i=0;i<count && i<1024 && end-p>=4;i++){
        U n=little(f,p);p+=4;
        if(n>end-p)return;
        B key[7];
        if(n>=7 && readAt(f,p,key,7)){
            for(U k=0;k<4;k++){
                U j=0;
                while(names[k][j] && (key[j]|32)==(U)names[k][j])j++;
                if(!names[k][j])textTag(f,obj,k,p+j,n-j);
            }
        }
        p+=n;
    }
}
static void flacTags(File *f,B *obj){
    U p=skipId3(f);
    if(word(f,p)!=0x664c6143)return;
    p+=4;
    for(U i=0;i<1024 && p<=f->size-4;i++){
        U h=word(f,p),n=h&0xffffff,kind=(h>>24)&127;
        p+=4;
        if(n>f->size-p)return;
        U end=p+n;
        if(kind==4)vorbis(f,obj,p,end);
        if(kind==6 && n>=32 && word(f,p)==3){
            U mime=word(f,p+4);
            if(mime>n-32)return;
            U comment=word(f,p+8+mime);
            if(comment>n-32-mime)return;
            U start=p+32+mime+comment;
            if(word(f,start-4)==end-start)artwork(f,obj,start,end-start);
        }
        if(h>>31)return;
        p=end;
    }
}
static void m4aTags(File *f,B *obj){
    Box moov=movie(f),meta=BOX(BOX(moov,"udta"),"meta");
    if(!meta.end)meta=BOX(moov,"meta");
    if(meta.end-meta.start<4)return;
    meta.start+=4;
    Box list=BOX(meta,"ilst");
    const U keys[]={0xa9415254,0xa9616c62,0xa96e616d,0xa967656e,0x636f7672};
    for(U i=0;i<5;i++){
        Box data=BOX(findBox(f,list,keys[i]),"data");
        if(data.end-data.start<=8)continue;
        U pos=data.start+8,n=data.end-pos;
        if(i==4)artwork(f,obj,pos,n);
        else if(word(f,data.start)==1)textTag(f,obj,i,pos,n);
    }
}
U readTags(B *obj,const W *path,U arg,U (*original)(B*,const W*,U)){
    U kind=format(path);
    if(kind!=FLAC && kind!=M4A && kind!=VORBIS)return original(obj,path,arg);
    File *f=malloc(sizeof(File));
    if(f && openFile(f,path)){
        if(kind==FLAC)flacTags(f,obj);
        else if(kind==M4A)m4aTags(f,obj);
#ifdef MAX_VORBIS
        else vorbisTags(f,f->size,obj);
#endif
        closeHandle(f->fd);
    }
    free(f);
    return 0;
}
