/* Only reached on the final DBoot timeout. A normal CE restart does not
 * return. Return 1 to allow the existing timeout fallback, 0 to fail closed. */
static U restart_dboot(const W *path){
    if(!is_dboot(path)||keep_md||cursor.index!=ITEM_COUNT-1||
       (phase!=2&&phase!=3)||cursor.pass!=phase-2)return 0;
    /* A torn or unreadable token also consumes the one attempt. Only the
     * start of a new transaction, before creating pending, clears it. */
    if(!absent(restart_used))return 1;
    const Item *r=&items[cursor.index];
    Journal saved;
    if(!read_journal(cursor.seq&1,&saved)||saved.seq!=cursor.seq||
       saved.pass!=cursor.pass||saved.index!=cursor.index||saved.block!=cursor.block)return 0;
    if(!is_dboot(r->path)||!eq(source_root,stage)||!absent(desktopflag)||
       !absent(md_choice)||!hash_file(pending,PACKAGE_BYTES,package_hash)||
       !layout()||!had_receipt||completed_resume||!eq(source_root,stage)||!space_check())return 0;
    if(!join(src,stage,path)||!hash_file(src,r->bytes,r->hash))return 0;
    if(!cursor.pass){
        if(cursor.block!=r->count||!join(temp,path,L".mxv57-new")||
           !hash_file(temp,r->bytes,r->hash))return 0;
    }else{
        if(cursor.block>=r->count)return 0;
        if(cursor.block){cursor.block=0;if(!save_journal())return 0;}
    }
    H h=openfile(restart_used,WO,0,1);
    if(h==BAD)return 0;
    U ok=exactwrite(h,package_id,PACKAGE_BYTES)&&flush(h);
    if(!close(h))ok=0;
    if(!ok||!hash_file(restart_used,PACKAGE_BYTES,package_hash))return 0;
    progress(L"DBoot busy. Restarting to resume automatically.\r\nSaved: ",cursor.index);
    if(!logline(L"DBoot timeout, requesting one normal CE restart",path))return 0;
    U flag=attrs(bootflag);
    if(flag==NONE||(flag&DIR)||!absent(desktopflag)||!processes_clear(0)||
       (delegated_mode&&!parent_held))return 0;
    /* COREDLL #1582 SetSystemPowerState. Named Reboot, no force flag.
     * Stay inside the worker so the waiting parent cannot start recovery. */
    U error=FN(SETPOWER,U(*)(const W*,U,U))(L"reboot",0,0);
    if(!error)for(U i=0;i<40;i++){pump();FN(SLEEP,void(*)(U))(250);}
    return logline(error?L"CE restart refused":L"CE restart returned without reset",path);
}
