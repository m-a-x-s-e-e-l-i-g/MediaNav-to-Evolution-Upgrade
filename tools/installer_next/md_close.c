/* Included before replace_dboot. Only the exact 7.0.5 MD image has been
 * reviewed for WM_CLOSE -> WM_DESTROY -> unhook and PostQuitMessage.
 * A posted message is never proof of exit. The caller takes a fresh process
 * snapshot on every retry before attempting any file replacement. */
static U request_md_close(const W *path,U pid){
    static const B md_hash[32]={
        0xa7,0xcd,0xdf,0xf8,0x9a,0xee,0xd7,0x97,0x0b,0x33,0x2b,0x2f,0xb7,0xf2,0xc5,0x79,
        0xe5,0xfc,0x68,0xce,0x8c,0x4d,0x03,0x87,0x5d,0x71,0x67,0xcd,0xdb,0x70,0x54,0x6c
    };
    if(!pid || pid==NONE || !hash_file(path,40960,md_hash))return 1;
    H hwnd=FN(FINDWINDOW,H(*)(const W*,const W*))(L"dboot",L"dboot");
    U owner=0;
    if(!hwnd || !FN(WINDOWPID,U(*)(H,U*))(hwnd,&owner) || owner!=pid)return 1;
    U posted=FN(POSTMSG,U(*)(H,U,U,U))(hwnd,0x0010,0,0);
    return logline(posted?L"Requested MD DBoot close":L"MD DBoot close request failed",path);
}
