/* Included before replace_dboot. Only the exact 7.0.5 MD image has been
 * reviewed for WM_CLOSE -> WM_DESTROY -> unhook and PostQuitMessage.
 * A posted message is never proof of exit. The caller takes a fresh process
 * snapshot on every retry before attempting any file replacement. */
static U known_md(const W *path){
    static const B md_hash[32]={
        0xa7,0xcd,0xdf,0xf8,0x9a,0xee,0xd7,0x97,0x0b,0x33,0x2b,0x2f,0xb7,0xf2,0xc5,0x79,
        0xe5,0xfc,0x68,0xce,0x8c,0x4d,0x03,0x87,0x5d,0x71,0x67,0xcd,0xdb,0x70,0x54,0x6c
    };
    return hash_file(path,40960,md_hash);
}
static U request_md_close(const W *path,U pid){
    if(!pid || pid==NONE || !known_md(path))return 1;
    H hwnd=FN(FINDWINDOW,H(*)(const W*,const W*))(L"dboot",L"dboot");
    U owner=0;
    if(!hwnd || !FN(WINDOWPID,U(*)(H,U*))(hwnd,&owner) || owner!=pid)return 1;
    U posted=FN(POSTMSG,U(*)(H,U,U,U))(hwnd,0x0010,0,0);
    return logline(posted?L"Requested MD DBoot close":L"MD DBoot close request failed",path);
}

/* A skip is local to this pending package. Publish the choice before advancing
 * the copy cursor. A reset can interrupt either operation independently. */
static const W md_choice[]=L"\\Storage Card3\\MAX57-keep-md.bin";
static const W md_choice_new[]=L"\\Storage Card3\\MAX57-keep-md.bin.new";
static const W md_path[]=L"\\Storage Card\\System\\dboot.exe";
static U keep_md;

static U md_receipt(U create){
    B data[36]={'K','E','E','P'},expected[32];
    memcpy(data+4,package_hash,32);
    digest(data,sizeof(data),expected);
    if(create){
        if(!delete_if_present(md_choice_new))return 0;
        H h=openfile(md_choice_new,WO,0,1);
        if(h==BAD){remember(md_choice_new,last());return 0;}
        U ok=exactwrite(h,data,sizeof(data))&&flush(h);
        if(!close(h))ok=0;
        if(!ok){remember(md_choice_new,23);return 0;}
        if(!hash_file(md_choice_new,sizeof(data),expected))return 0;
        if(!move(md_choice_new,md_choice)){remember(md_choice,last());return 0;}
    }
    return hash_file(md_choice,sizeof(data),expected);
}

static U load_md_choice(void){
    if(!had_receipt)return delete_if_present(md_choice)&&delete_if_present(md_choice_new);
    if(absent(md_choice))return 1;
    if(!md_receipt(0))return 0;
    keep_md=1;
    return 1;
}

static U offer_skip(const W *path){
    /* A timeout is not evidence that the file is a usable boot executable. */
    if(!known_md(path)){
        remember(path,32);
        return 0;
    }
    U answer=box(L"DBoot is still busy. Skip replacing it?\r\n\r\n"
                 L"YES: Keep the verified 7.0.5 MD DBoot and finish this update without the new DBoot features.\r\n"
                 L"NO: Pause and keep progress for recovery.\r\n\r\nKeep power and USB connected.",0x40134);
    if(answer!=6){remember(path,32);return 0;}
    if(!known_md(path)||!md_receipt(1))return 0;
    keep_md=1;
    return logline(L"User skipped DBoot replacement, keeping 7.0.5 MD",path);
}

static U advance_kept_md(const Item *r){
    if(!known_md(r->path))return 0;
    if(!cursor.pass){
        if(!join(temp,r->path,L".mxv57-new")||!delete_if_present(temp))return 0;
    }else if(!logline(L"Verified retained 7.0.5 MD DBoot",r->path))return 0;
    cursor.index++;
    cursor.block=0;
    return save_journal();
}
