/* Menu de temas (5 temas) + copia dos temas 4.x do pendrive.
   Temas: 0 Colorido (skin0 M0) 1 Escuro (skin1 M1) 2 Claro (skin3 M1_INV) 3 Dourado (skin1 pasta DOURADO) 4 Brilhante (skin1 pasta BRILHANTE)
   A entrada 1 da tabela de skins (0x1858f0+4) aponta para PASTA (0x300C00), que guarda "M1"/"DOURADO"/"BRILHANTE". */
typedef unsigned int u32; typedef int i32; typedef unsigned short u16; typedef void* HANDLE;
#define IAT(a) (*(void**)(a))
typedef u32 (*pGFA)(const u16*);
typedef HANDLE (*pCF)(const u16*,u32,u32,void*,u32,u32,HANDLE);
typedef i32 (*pRW)(HANDLE,void*,u32,u32*,void*);
typedef i32 (*pCH)(HANDLE);
typedef i32 (*pCD)(const u16*,void*);
typedef void (*pDbg)(const u16*,...);
#define GetFileAttributesW ((pGFA)IAT(0x185070))
#define CreateFileW ((pCF)IAT(0x185084))
#define ReadFile ((pRW)IAT(0x185080))
#define WriteFile ((pRW)IAT(0x18510c))
#define CloseHandle ((pCH)IAT(0x185028))
#define CreateDirectoryW ((pCD)IAT(0x185104))
#define Dbg ((pDbg)IAT(0x185034))
typedef u32 (*pRegR)(u32,const u16*,const u16*,u32);
typedef void (*pRegW)(u32,const u16*,const u16*,u32);
#define RegRead ((pRegR)0x137a68)
#define RegWrite ((pRegW)0x137d84)
#define REGKEY ((const u16*)0x14d078)
typedef u32 (*pGIM)(void); typedef void (*pSet)(u32,u32);
#define GetImageManager ((pGIM)0x13da74)
#define SetSkin ((pSet)0x13dbbc)
#define PASTA ((u16*)0x300C00)          /* 32 u16 */
#define ST ((u32*)0x300C40)             /* [0]=tema atual [1]=iniciado */
#define INVALID ((HANDLE)-1)

static const u16 N_TEMA[] = u"MAXH_TEMA";
static const u16 N_ESC[] = u"MAXH_ESCURA";
static const u16 IMG[] = u"\\Storage Card\\System\\Img\\";
static const u16 MD[] = u"\\MD\\MAXH_TEMAS\\";
static const u16 S_M1[] = u"M1";
static const u16 S_DOU[] = u"DOURADO";
static const u16 S_BRI[] = u"BRILHANTE";
static const u16 S_OK[] = u"\\ok.txt";
static const u16 S_OK2[] = u"\\ok_v2.txt";
static const u16 S_V2[] = u"_v2";
static const u16 S_PAK[] = u".pak";
static const u16 F_LOG1[] = u"[TEMA] boot tema=%d skin=%d\r\n";
static const u16 F_LOG2[] = u"[TEMA] troca %d -> %d (skin %d)\r\n";
static const u16 F_LOG3[] = u"[TEMA] copia %s: %d arquivos, erro=%d\r\n";

static const u16 CFG[] = u"\\Storage Card\\System\\Img\\maxh_cfg.bin";
static u32 cfg_le(void){        /* devolve tema | escura<<8 | descanso<<16, ou 0xffff se nao existe */
  HANDLE h=CreateFileW(CFG,0x80000000,1,0,3,0x80,0); if(h==INVALID) return 0xffff;
  unsigned char b[3]={0xff,0xff,0}; u32 n=0; ReadFile(h,b,3,&n,0); CloseHandle(h);
  return n>=2 ? (b[0]|(b[1]<<8)|(n>=3?(b[2]<<16):0)) : 0xffff;
}
void cfg_grava(void){
  HANDLE h=CreateFileW(CFG,0x40000000,0,0,2,0x80,0); if(h==INVALID) return;
  unsigned char b[3]={(unsigned char)ST[0],(unsigned char)ST[2],(unsigned char)ST[11]}; u32 w; WriteFile(h,b,3,&w,0); CloseHandle(h);
}
static u32 wl(const u16*s){u32 n=0;while(s[n])n++;return n;}
static u16* wcat(u16*d,const u16*s){while(*d)d++;while(*s)*d++=*s++;*d=0;return d;}
static const u16* nome(u32 t){return t==3?S_DOU:t==4?S_BRI:S_M1;}
static u32 skin_de(u32 t){return t==0?0:t==2?3:1;}

static u32 tem_tema(u32 t){            /* pasta do tema 4.x instalada e completa? */
  if(t<3) return 1;
  u16 p[96]; p[0]=0; wcat(p,IMG); wcat(p,nome(t)); wcat(p,S_OK);
  return GetFileAttributesW(p)!=0xffffffff;
}
static void mkdirs(u16*p){              /* cria cada pasta do caminho (ate a ultima barra) */
  for(u32 i=1;p[i];i++) if(p[i]=='\\'){ p[i]=0; CreateDirectoryW(p,0); p[i]='\\'; }
}
static i32 rd_all(HANDLE h,void*p,u32 n){ u32 got; unsigned char*q=p; while(n){ if(!ReadFile(h,q,n,&got,0)||!got) return -1; q+=got; n-=got; } return 0; }
static u32 tem_arq(u32 t,const u16*a){ u16 p[96]; p[0]=0; wcat(p,IMG); wcat(p,nome(t)); wcat(p,a); return GetFileAttributesW(p)!=0xffffffff; }
static i32 instala(u32 t){             /* \MD\MAXH_TEMAS\<NOME>.pak = [u16 tam][nome ASCII][u32 bytes][dados]..., fim tam=0 */
  u32 parcial=tem_arq(t,S_OK); u16 p[96]; p[0]=0; wcat(p,MD); wcat(p,nome(t)); if(parcial) wcat(p,S_V2); wcat(p,S_PAK);
  HANDLE h=CreateFileW(p,0x80000000,1,0,3,0x80,0); if(h==INVALID) return -1;
  u32 cont=0; i32 err=0; unsigned char sbuf[2048], *buf=((unsigned char*(*)(u32))IAT(0x1851d0))(32768); u32 BS=32768; if(!buf){buf=sbuf;BS=2048;}
  for(;;){
    u16 nl=0; if(rd_all(h,&nl,2)||!nl||nl>120) { if(nl) err++; break; }
    char lin[124]; u32 sz;
    if(rd_all(h,lin,nl)||rd_all(h,&sz,4)){ err++; break; }
    u16 d[160]; d[0]=0; wcat(d,IMG); wcat(d,nome(t)); u16*pd=d+wl(d); *pd++='\\';
    for(u32 i=0;i<nl;i++){ u16 ch=(u16)(unsigned char)lin[i]; if(ch=='/')ch='\\'; *pd++=ch; } *pd=0;
    mkdirs(d);
    HANDLE o=CreateFileW(d,0x40000000,0,0,2,0x80,0);
    if(o==INVALID){ err++; break; }
    while(sz){ u32 n=sz>BS?BS:sz, w; if(rd_all(h,buf,n)||!WriteFile(o,buf,n,&w,0)||w!=n){ err++; sz=0xffffffff; break; } sz-=n; }
    CloseHandle(o); if(sz) break; cont++;
  }
  CloseHandle(h);
  if(!err&&cont){ for(u32 k=0;k<2;k++){ p[0]=0; wcat(p,IMG); wcat(p,nome(t)); wcat(p,k?S_OK2:S_OK);
    HANDLE m=CreateFileW(p,0x40000000,0,0,2,0x80,0); if(m!=INVALID){u32 w; WriteFile(m,"ok",2,&w,0); CloseHandle(m);} } }
  Dbg(F_LOG3,nome(t),cont,err);
  return err||!cont ? -2 : 0;
}
static void poe_pasta(u32 t){ const u16*s=nome(t); u32 i=0; while(s[i]){PASTA[i]=s[i];i++;} PASTA[i]=0; }

/* chamado no construtor do gerenciador de imagens (0x1fd3c); s3 = skin calculada pelo original */
u32 tema_boot(u32 s3){
  u32 c=cfg_le(), t=c&0xff;
  if(t>4) t=RegRead(0x80000002,REGKEY,N_TEMA,0xff);
  if(t>4) t = s3==0?0 : s3==3?2 : 1;
  if(!tem_tema(t)) t=1;
  ST[0]=t; ST[1]=1; poe_pasta(t);
  { u32 e=(c>>8)&0xff; if(e>4) e=RegRead(0x80000002,REGKEY,N_ESC,0); ST[2]= e>4?0:e; }
  { u32 d=c==0xffff?0:(c>>16)&0xff; ST[11]= d>3?0:d; }     /* H7: descanso de tela (0 desligado, 1/2/3 = 1/3/5 min) */
  Dbg(F_LOG1,t,skin_de(t));
  return skin_de(t);
}
/* chamado no clique dos botoes do "Plano de fundo" (0xbcf60): 0x3f2 = anterior, outro = proximo.
   devolve o valor de UI_INVERSE do tema escolhido (o resto do codigo original usa). */
void linhas_texto(u32 dlg);
u32 tema_cmd(u32 id, u32 dlg){
  u32 de=ST[1]?ST[0]:1, t=de;
  i32 dir = id==0x3f2 ? 4 : 1;          /* +4 = -1 mod 5 */
  for(u32 k=0;k<5;k++){
    t=(t+dir)%5;
    if(t>=3 && !tem_arq(t,S_OK2) && instala(t)==0) break;   /* 1a vez ou atualizacao: copia do pendrive */
    if(tem_tema(t)) break;
  }
  if(t!=de){
    u32 tb=GetImageManager(), sk=skin_de(t);
    poe_pasta(t);
    if(*(u32*)(tb+0x6d8)==sk) *(u32*)(tb+0x6d8)=0xff;   /* forca recarregar (mesma skin, outra pasta) */
    SetSkin(tb,sk);
    ST[0]=t; ST[1]=1;
    RegWrite(0x80000002,REGKEY,N_TEMA,t); cfg_grava();
    Dbg(F_LOG2,de,t,sk);
    ((void(*)(u32))0xbdd80)(dlg);       /* cores da tela conforme a skin nova */
  }
  *(u32*)(dlg+0x3248)=0; *(u32*)(dlg+0x37b8)=0;   /* botoes < > sem destaque */
  linhas_texto(dlg);
  return t==2;
}
