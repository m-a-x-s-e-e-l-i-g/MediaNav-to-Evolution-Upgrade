/* Linhas "Tema" e "Tela escura" na tela Configuracao tela + logs de toque + foto da tela */
typedef unsigned int u32; typedef int i32; typedef unsigned short u16; typedef void* HANDLE;
#define IAT(a) (*(void**)(a))
typedef void (*pDbg)(const u16*,...);
#define Dbg ((pDbg)IAT(0x185034))
typedef void* (*pMalloc)(u32);
#define Malloc ((pMalloc)IAT(0x1851d0))
typedef void (*pCtor)(void*);
#define LabelCtor ((pCtor)0x139458)
#define BtnCtor ((pCtor)0x13ea5c)
#define BulCtor ((pCtor)0x1386e8)
typedef void (*pAdd)(void*,void*,u32);
#define AddChild ((pAdd)0x138e90)
typedef void (*pFont)(void*,u32,u32);
#define SetFont ((pFont)0x139528)
typedef void (*pText)(void*,const u16*,u32);
#define SetText ((pText)0x139668)
typedef void (*pBtn)(u32,void*,u32,i32*,u32,u32,const u16*,u32,void*,u32,u32,u32,u32);
#define MkBtn ((pBtn)0x13d488)
typedef void (*pImg)(u32,void*,u32,i32*,u32,u32,u32,u32);
#define MkImg ((pImg)0x13d2ec)
typedef u32 (*pLangMgr)(void); typedef const u16* (*pStr)(u32,u32);
#define LangMgr ((pLangMgr)0x1f8e0)
#define LangStr ((pStr)0x1fa44)
typedef void (*pRedraw)(u32);
#define Redraw ((pRedraw)0x134e80)
typedef void (*pRegW)(u32,const u16*,const u16*,u32);
#define RegWrite ((pRegW)0x137d84)
#define REGKEY ((const u16*)0x14d078)
#define ST ((u32*)0x300C40)      /* [0]tema [1]ok [2]escura [3]dlg [4]rotulo novo [5]btn< [6]btn> [7]n fotos */
#define TXT1 ((u16*)0x300C80)    /* 40 u16: "Tema: X" */
#define TXT2 ((u16*)0x300CD0)    /* 40 u16: "Tela escura: X" */
/* GDI */
typedef HANDLE (*pGetDC)(u32); typedef void (*pRelDC)(u32,HANDLE);
#define GetDCw ((pGetDC)0x140008)
#define RelDCw ((pRelDC)0x13fff8)
typedef HANDLE (*pCCDC)(HANDLE); typedef HANDLE (*pSel)(HANDLE,HANDLE);
typedef i32 (*pBitBlt)(HANDLE,i32,i32,i32,i32,HANDLE,i32,i32,u32);
typedef HANDLE (*pDIB)(HANDLE,void*,u32,void**,HANDLE,u32);
#define CreateCompatibleDC ((pCCDC)IAT(0x1850e4))
#define SelectObject ((pSel)IAT(0x185068))
#define BitBlt ((pBitBlt)IAT(0x185248))
#define CreateDIBSection ((pDIB)IAT(0x1850e8))
typedef HANDLE (*pCF)(const u16*,u32,u32,void*,u32,u32,HANDLE);
typedef i32 (*pRW)(HANDLE,const void*,u32,u32*,void*);
typedef i32 (*pCH)(HANDLE); typedef i32 (*pCD)(const u16*,void*);
#define CreateFileW ((pCF)IAT(0x185084))
#define WriteFile ((pRW)IAT(0x18510c))
#define CloseHandle ((pCH)IAT(0x185028))
#define CreateDirectoryW ((pCD)IAT(0x185104))

static const u16 *const TEMAS[5]={u"Colorido",u"Escuro",u"Claro",u"Dourado",u"Brilhante"};
static const u16 *const ESCS[5]={u"Padrão MAX",u"Modelo A",u"Modelo B",u"Modelo C",u"Modelo D"};
static const u16 P_TEMA[]=u"Tema: ", P_ESC[]=u"Tela escura: ", N_ESC[]=u"MAXH_ESCURA";
static const u16 *const ESCC[5]={u"Padrão",u"A",u"B",u"C",u"D"};
static const u16 *const DESC[4]={u"",u" · 1 min",u" · 3 min",u" · 5 min"};
static const u16 F_DESC[]=u"[MENU] descanso de tela: %d (0=desligado 1=1min 2=3min 3=5min)\r\n";
static const u16 F_CRIA[]=u"[MENU] linha nova: %s (dlg=%08X plano_y=%d cam=%d)\r\n";
static const u16 S_OK[]=u"criada", S_NAO[]=u"sem espaco";
static const u16 F_ESC[]=u"[MENU] tela escura -> %d (%s)\r\n";
static const u16 F_TOQ[]=u"[TOQUE] x=%d y=%d jan=%08X classe=%08X\r\n";
static const u16 F_FOTO[]=u"[TELA] foto %s erro=%d\r\n";
static const u16 D_FOTO[]=u"\\MD\\MAXH_TELAS";

static void wset(u16*d,const u16*a,const u16*b){ while(*a)*d++=*a++; while(*b)*d++=*b++; *d=0; }

void cfg_grava(void);
void linhas_texto(u32 dlg){
  u32 t=ST[1]?ST[0]:1, e=ST[2]; if(t>4)t=1; if(e>4)e=0;
  wset(TXT1,P_TEMA,TEMAS[t]);
  { u32 d=ST[11]; if(d>3)d=0;
    if(d){ wset(TXT2,P_ESC,ESCC[e]); u16*p=TXT2; while(*p)p++; const u16*q=DESC[d]; while(*q)*p++=*q++; *p=0; }
    else wset(TXT2,P_ESC,ESCS[e]); }
  SetText((void*)(dlg+0xc1c),TXT1,1);
  if(ST[3]==dlg && ST[4]){
    u32 l=ST[4];
    *(u32*)(l+0x60)=*(u32*)(dlg+0xc1c+0x60); *(u32*)(l+0x64)=*(u32*)(dlg+0xc1c+0x64);
    for(u32 k=5;k<=6;k++){ u32 b=ST[k]; if(!b) continue;
      for(u32 o=0x54c;o<=0x558;o+=4) *(u32*)(b+o)=*(u32*)(dlg+0x3214+o); }
    SetText((void*)l,TXT2,1);
  }
}
/* fim da criacao da tela (0xbc658): dlg=s3, pai=s4, frame=sp do original */
void linha_cria(u32 dlg,u32 pai,u32 frame){
  i32 py=*(i32*)(dlg+0xc1c+0xc), y=py+72; u32 cam=*(u32*)(dlg+0x7644);
  if(py<100 || y+67>419 || cam){ Dbg(F_CRIA,S_NAO,dlg,py,cam); return; }
  if(ST[3]==dlg && ST[4]) { linhas_texto(dlg); return; }
  void *l=Malloc(0x400), *b1=Malloc(0x600), *b2=Malloc(0x600), *bu=Malloc(0x80); u32 *col=Malloc(0x20);
  if(!l||!b1||!b2||!bu||!col) return;
  for(u32 i=0;i<0x100;i++)((u32*)l)[i]=0; for(u32 i=0;i<0x180;i++){((u32*)b1)[i]=0;((u32*)b2)[i]=0;}
  for(u32 i=0;i<0x20;i++)((u32*)bu)[i]=0;
  for(u32 i=0;i<4;i++) col[i]=*(u32*)(frame+0x38+4*i);
  /* marcador (bolinha) */
  BulCtor(bu); { i32 r[4]={51,y+28,6,6}; MkImg(pai,bu,0x12e,r,1,0,0,0); }
  /* rotulo */
  LabelCtor(l); AddChild((void*)(pai+4),l,1);
  { i32 r[4]={72,y,280,67}; u32 vt=*(u32*)l; ((void(*)(void*,i32,i32*,u32))*(u32*)(vt+0x18))(l,-1,r,pai); }
  { u32 m=*(u32*)0x186538; u32 f=0; if(m && *(u32*)(m+4)) f=*(u32*)(m+0x2c); SetFont(l,f,9); }
  *(u32*)((u32)l+0x60)=0xffffff; *(u32*)((u32)l+0x64)=0x824;
  /* botoes < > (mesmas imagens/textos da linha de cima) */
  u32 lm=LangMgr();
  BtnCtor(b1); { i32 r[4]={364,y,102,67}; MkBtn(pai,b1,0x13b,r,0x3fb,9,LangStr(lm,0x3ef),0,col,0x825,0,1,0); }
  lm=LangMgr();
  BtnCtor(b2); { i32 r[4]={465,y,102,67}; MkBtn(pai,b2,0x13d,r,0x3fc,9,LangStr(lm,0x615),0,col,0x825,0,1,0); }
  ST[3]=dlg; ST[4]=(u32)l; ST[5]=(u32)b1; ST[6]=(u32)b2;
  Dbg(F_CRIA,S_OK,dlg,py,cam);
  linhas_texto(dlg);
}
/* cliques nos botoes novos (0x3fb = anterior, 0x3fc = proximo) */
void esc_cmd(u32 dlg,u32 id){
  u32 e=ST[2]; if(e>4)e=0;
  e = id==0x3fb ? (e+4)%5 : (e+1)%5;
  ST[2]=e; RegWrite(0x80000002,REGKEY,N_ESC,e); cfg_grava();
  Dbg(F_ESC,e,ESCS[e]);
  if(ST[5]) *(u32*)(ST[5]+0x34)=0; if(ST[6]) *(u32*)(ST[6]+0x34)=0;
  linhas_texto(dlg); Redraw(dlg);
}
/* foto da tela -> \MD\MAXH_TELAS\tela_NNN.bmp */
static i32 foto(void){
  static const u16 nm0[]=u"\\MD\\MAXH_TELAS\\tela_000.bmp";
  u16 nm[32]; u32 i=0; while(nm0[i]){nm[i]=nm0[i];i++;} nm[i]=0;
  u32 n=ST[7]++; nm[20]='0'+(n/100)%10; nm[21]='0'+(n/10)%10; nm[22]='0'+n%10;
  CreateDirectoryW(D_FOTO,0);
  u32 bi[10]={40,800,480,(24<<16)|1,0,800*480*3,0,0,0,0};
  HANDLE scr=GetDCw(0); if(!scr) return -1;
  if(!ST[8]){ void*b=0; ST[8]=(u32)CreateDIBSection(scr,bi,0,&b,0,0); ST[10]=(u32)b; ST[9]=(u32)CreateCompatibleDC(scr); }
  HANDLE bm=(HANDLE)ST[8], dc=(HANDLE)ST[9]; void*bits=(void*)ST[10];
  i32 err=0;
  if(!bm||!dc||!bits){ err=-2; }
  else { HANDLE old=SelectObject(dc,bm); BitBlt(dc,0,0,800,480,scr,0,0,0x00CC0020); SelectObject(dc,old);
    HANDLE f=CreateFileW(nm,0x40000000,0,0,2,0x80,0);
    if(f==(HANDLE)-1) err=-3;
    else { unsigned char h[14]={'B','M'}; u32 tot=54+800*480*3, w;
      h[2]=tot; h[3]=tot>>8; h[4]=tot>>16; h[5]=tot>>24; h[10]=54;
      WriteFile(f,h,14,&w,0); WriteFile(f,bi,40,&w,0); if(!WriteFile(f,bits,800*480*3,&w,0)) err=-4; CloseHandle(f); } }
  RelDCw(0,scr);
  Dbg(F_FOTO,nm,err);
  return err;
}
/* WM_LBUTTONDOWN no framework (0x13531c): jan=s0, lp=s4 */
void escura_toque(u32 jan,i32 x,i32 y);
void toque(u32 jan,u32 lp){
  i32 x=(short)(lp&0xffff), y=(short)(lp>>16);
  if(jan){ i32*r=(i32*)(jan+0x30); if(r[2]>0 && r[2]<=800 && r[3]>0 && r[3]<=480){ x+=r[0]; y+=r[1]; } }
  Dbg(F_TOQ,x,y,jan,jan?*(u32*)jan:0);
  if(x>=690 && y<=46 && ST[7]<200) foto();      /* toque no relogio = foto da tela */
  escura_toque(jan,x,y);                         /* H7: ponto do toque p/ os controles da tela escura e o descanso */
  /* H7: toque no texto da linha "Tela escura" troca o tempo do descanso */
  if(jan && *(u32*)jan==0x155c64 && ST[3]==jan && ST[4]){
    i32 ly=*(i32*)(ST[4]+0xc);
    if(x>=40 && x<356 && y>=ly && y<ly+67){
      ST[11]=(ST[11]+1)%4; cfg_grava(); Dbg(F_DESC,ST[11]);
      linhas_texto(jan); Redraw(jan); } }
}
void *memset(void *d, int c, unsigned n){ unsigned char *p=d; while(n--) *p++=(unsigned char)c; return d; }
void *memcpy(void *d, const void *s, unsigned n){ unsigned char *p=d; const unsigned char *q=s; while(n--) *p++=*q++; return d; }
static const u16 F_ESCA[]=u"[ESCURA] abriu dlg=%08X jan=%08X modelo=%d\r\n";
void escura_abre(u32 dlg);
void escura_log(u32 dlg){ Dbg(F_ESCA,dlg,dlg?*(u32*)(dlg+0x50):0,ST[2]); escura_abre(dlg); }
