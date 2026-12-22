/* Tela escura: modelos A-D desenhados por cima da tela escura do MAX (CDarkDlg). */
typedef unsigned int u32; typedef int i32; typedef unsigned short u16; typedef void* HANDLE;
#define IAT(a) (*(void**)(a))
typedef void (*pDbg)(const u16*,...);
#define Dbg ((pDbg)IAT(0x185034))
#define ST ((u32*)0x300C40)                 /* [2] = modelo escolhido (0 = padrao MAX) */
#define E  ((u32*)0x300D20)                 /* [0]hwnd [1]ativo [2]dc [3]bits [4]fonte relogio [5]titulo [6]artista [7]ult.minuto [8]tela "suja" */
/* estado do desfoque da capa (blur2.c) */
#define SB ((u32*)0x300E00)
#define SB_MAGIC 0x4D58424D
/* wrappers do AppMain */
typedef HANDLE (*pGetDC)(u32); typedef void (*pRelDC)(u32,HANDLE);
#define GetDCw ((pGetDC)0x140008)
#define RelDCw ((pRelDC)0x13fff8)
typedef u32 (*pSetTimer)(u32,u32,u32,void*); typedef u32 (*pKill)(u32,u32);
#define SetTimerW ((pSetTimer)0x13ff08)
#define KillTimerW ((pKill)0x13fef8)
typedef void (*pLT)(u16*);
#define GetLocalTimeW ((pLT)0x13ff48)
typedef HANDLE (*pFont)(void*);
#define CreateFontW ((pFont)0x140d44)
typedef i32 (*pDT)(HANDLE,const u16*,i32,i32*,u32);
#define DrawTextW ((pDT)0x140098)
typedef u32 (*pTC)(HANDLE,u32);
#define SetTextColorW ((pTC)0x140d24)
#define SetBkModeW ((pTC)0x140c84)
typedef HANDLE (*pSel)(HANDLE,HANDLE);
#define SelectObjectW ((pSel)0x140018)
typedef HANDLE (*pCCDC)(HANDLE);
typedef i32 (*pBitBlt)(HANDLE,i32,i32,i32,i32,HANDLE,i32,i32,u32);
typedef i32 (*pStretch)(HANDLE,i32,i32,i32,i32,HANDLE,i32,i32,i32,i32,u32);
typedef HANDLE (*pDIB)(HANDLE,void*,u32,void**,HANDLE,u32);
#define CreateCompatibleDC ((pCCDC)IAT(0x1850e4))
#define SelectObject ((pSel)IAT(0x185068))
#define BitBlt ((pBitBlt)IAT(0x185248))
#define StretchBlt ((pStretch)IAT(0x185250))
#define CreateDIBSection ((pDIB)IAT(0x1850e8))
#define CW 200
#define TID 0x4D48
/* H4: estado da capa do MAX (0x300020): [3]=estado (1=ok) [5]=bitmap da capa [6],[7]=geracao */
#define MC ((u32*)0x300020)
typedef u32 (*pValid)(u32,u32,u32,u32);
#define CapaValida ((pValid)0x227800)
typedef HANDLE (*pCDC0)(u32);
#define CDC0 ((pCDC0)0x140178)
typedef void (*pDel)(HANDLE);
#define DelDC ((pDel)0x140198)
typedef u32 (*pGTC)(void);
#define GetTick ((pGTC)IAT(0x185000))
#define VT_BARRA 0x14DB18
/* H7: controles por toque e descanso de tela */
#define VT_DARK 0x14f6ec
typedef u32 (*pCmd3)(u32,u32,u32);
#define DarkCmdOrig ((pCmd3)0x21198)          /* OnCommand original da tela escura (id 0x3e8 = sair) */
typedef u32 (*pGet)(void);
#define DarkDlg ((pGet)0x1e1d4)               /* objeto da tela escura (cria se preciso) */
typedef void (*pShow)(u32,u32,u32);
#define ShowDlg ((pShow)0x136494)             /* mostra uma tela (igual ao botao da lua na Home) */
typedef void (*pMgr)(u32);
typedef void (*pSend)(u32,u32,u32,u32);
#define BtEnvia ((pSend)0x11b464)             /* envia comando ao Blue: (gerente+0xa4, 1, codigo, 0) */
#define CMD_PROX 0x1070301                    /* mesmo codigo do toque curto no botao >| do player */
#define CMD_ANT  0x1070401                    /* mesmo codigo do toque curto no botao |< do player */
typedef void (*pMgr2)(u32,u32);
#define BtPlayStatus ((pMgr2)0x1150ac)        /* 1 = play, 0 = pausa (manda ao celular) */
#define MGRBT (*(u32*)0x187be4)
#define SYS   (*(u32*)0x187b38)
#define TID_DESC 0x4D49
/* H5: a "entrega de capa" do MAX (thread + fila) so roda enquanto a janela do player BT existe.
   Com a tela escura aberta a janela do BT e destruida -> ligamos a entrega na janela da tela escura. */
typedef u32 (*pF2)(u32,u32);
typedef u32 (*pF0)(void);
#define CapaInicia ((pF2)0x238000)     /* (janela, dlg BT) -> 1 = ok */
#define CapaPega   ((pF0)0x233000)     /* tira a proxima capa da fila -> 1 = capa nova em MC[5] */
#define CapaPara   ((pF0)0x239000)
#define CapaLimpa  ((pF0)0x239800)
#define BTDLG (*(u32*)0x188270)
typedef u32 (*pWait)(HANDLE,u32);
#define WaitObj ((pWait)IAT(0x1850a0))                    /* barra de status (hora/sinal/bateria) */

static const u16 FACE[]=u"tahoma";
static const u16 F_LOG[]=u"[ESCURA] modelo %d desenhado (capa=%d titulo=%d) %02d:%02d\r\n";
static const u16 F_ERR[]=u"[ESCURA] erro %d\r\n";
static const u16 F_ROT[]=u"[ESCURA] filho %d vt=%08X x=%d y=%d %s\r\n", F_NADA[]=u"-";
static const u16 F_FIM[]=u"[ESCURA] fechou (barra de status bloqueada %d vezes)\r\n";
static const u16 F_MUD[]=u"[ESCURA] atualizou: musica=%d capa=%d (%s)\r\n";
static const u16 F_PIPE[]=u"[ESCURA] entrega de capa: %s (estado=%d)\r\n";
static const u16 F_PFIM[]=u"[ESCURA] entrega de capa parada (capas recebidas=%d, thread=%d)\r\n";
static const u16 S_OK[]=u"ligada";
static const u16 S_JA[]=u"ja estava ligada";
static const u16 S_NAO[]=u"FALHOU";
static const u16 S_SEM[]=u"sem player BT";
static const u16 S_REL[]=u"religada (o player BT tinha desligado)";
static const u16 F_SBI[]=u"[ESCURA] memoria da capa criada pela tela escura: %d\r\n";
static const u16 F_CMD[]=u"[ESCURA] toque x=%d y=%d mov=%d ev=%d -> %s\r\n";
static const u16 A_SAIR[]=u"sair", A_ANT[]=u"anterior", A_PROX[]=u"proxima", A_PLAY[]=u"play", A_PAUSA[]=u"pausa", A_NADA[]=u"ignorado (fonte nao e BT)", A_REP[]=u"ignorado (toque repetido em menos de 1,5 s)";
static const u16 F_DESC_AB[]=u"[DESCANSO] abriu a tela escura apos %d s sem toque (tela=%08X)\r\n";
static const u16 F_DESC_BL[]=u"[DESCANSO] nao abriu: %s (%08X)\r\n";
static const u16 B_TELA[]=u"tela atual nao permitida", B_NAV[]=u"navegacao ativa", B_SIS[]=u"sistema ocupado (ligacao/camera/etc)";
static const u16 F_DESF[]=u"[ESCURA] desfoque refeito (tema %d) %d ms\r\n";

static HANDLE fonte(i32 h,u32 peso){
  u32 lf[0x5c/4]; for(u32 i=0;i<0x5c/4;i++) lf[i]=0;
  lf[0]=(u32)(-h); lf[4]=peso;
  ((unsigned char*)lf)[0x1a]=4;   /* qualidade (igual ao MAX) */
  u16*fn=(u16*)((char*)lf+0x1c); for(u32 i=0;FACE[i];i++) fn[i]=FACE[i];
  return CreateFontW(lf);
}
/* texto de um rotulo (CLabel: vtable 0x17cba8, retangulo +8, texto +0x70) */
/* H6: a musica guardada pelo MAX (existe mesmo antes da tela do player BT abrir):
   ([0x187be4]+0xa0) + 0x1592ea = titulo, + 0x15934e = artista (50 letras cada) */
#define TXA ((u16*)0x300A00)
#define TXB ((u16*)0x300A80)
static const u16* copia(u16*d,u32 off){
  u32 m=*(u32*)0x187be4; if(m<0x10000) return 0;
  u32 b=*(u32*)(m+0xa0); if(b<0x10000) return 0;
  const u16*s=(const u16*)(b+off); u32 i=0;
  for(;i<49 && s[i];i++) d[i]=s[i];
  d[i]=0; return i?d:0;
}
static void musica_max(const u16**tit,const u16**art){
  *tit=copia(TXA,0x1592ea); *art=copia(TXB,0x15934e);
}
static void musica(const u16**tit,const u16**art){
  *tit=0; *art=0;
  if(SB[0]!=SB_MAGIC || !SB[8]){ musica_max(tit,art); return; }
  char*dlg=(char*)SB[8]-4; u32*vec=*(u32**)(dlg+8), n=*(u32*)(dlg+0xc);
  if((u32)vec<0x10000 || n>96) return;
  i32 y1=9999,y2=9999; u32 l1=0,l2=0;
  for(u32 i=0;i<n;i++){ u32 c=vec[i]; if(c<0x10000||(c&3)) continue;
    if(*(u32*)c!=0x17cba8) continue;
    i32 x=*(i32*)(c+8), y=*(i32*)(c+0xc); u16*t=(u16*)(c+0x70);
    if(x<300 || y<50 || y>320 || !t[0]) continue;
    if(y<y1){ y2=y1; l2=l1; y1=y; l1=c; } else if(y<y2){ y2=y; l2=c; } }
  if(l1) *tit=(u16*)(l1+0x70); if(l2) *art=(u16*)(l2+0x70);
  if(!l1){ musica_max(tit,art); return; }               /* H6: player BT ainda sem rotulos */
  if(!E[10]){ E[10]=1;                                       /* 1 vez: lista os rotulos do player (diagnostico) */
    for(u32 i=0;i<n && i<40;i++){ u32 c=vec[i]; if(c<0x10000||(c&3)) continue;
      Dbg(F_ROT,i,*(u32*)c,*(i32*)(c+8),*(i32*)(c+0xc),*(u32*)c==0x17cba8?(u16*)(c+0x70):F_NADA); } }
}
static void texto(HANDLE dc,HANDLE f,const u16*s,i32 x0,i32 y0,i32 x1,i32 y1,u32 cor,u32 fmt){
  if(!s||!s[0]) return; i32 r[4]={x0,y0,x1,y1};
  HANDLE o=SelectObjectW(dc,f); SetTextColorW(dc,cor); DrawTextW(dc,s,-1,r,fmt|0x20|0x800|0x8000|4); SelectObjectW(dc,o);
}
static void escurece(u32*d,const u32*s,u32 n,u32 m){   /* m/256 */
  for(u32 i=0;i<n;i++){ u32 p=s[i]; d[i]=((((p>>16)&255)*m>>8)<<16)|((((p>>8)&255)*m>>8)<<8)|((p&255)*m>>8); }
}

/* H4: desfoque proprio da tela escura (igual ao rebuild do blur2.c, mas SEM a barra azul do Colorido) */
#define SW 800
#define SH 480
#define GW 40
#define GH 24
#define GY0 40
#define PX(p,w,h,x,y) ((p)[((h)-1-(y))*(w)+(x)])
static u32 skin(void){ u32 tb=*(u32*)0x186538; return tb ? *(u32*)(tb+0x6d8) : 1; }
static void desfoca(void){
  u32 *cov=(u32*)SB[2], *g=(u32*)SB[0x50/4], *blur=(u32*)SB[7], inv=SB[0x30/4];
  if(!cov||!g||!blur) return;
  u32 t0=GetTick();
  u32 *t=g+GW*GH*3; i32 x,y,i,j,c,pass;
  for(y=0;y<GH;y++) for(x=0;x<GW;x++){ u32 r=0,gg=0,b=0;
    for(j=0;j<5;j++) for(i=0;i<5;i++){ u32 p=PX(cov,CW,CW,x*5+i,GY0+y*5+j); r+=(p>>16)&255; gg+=(p>>8)&255; b+=p&255; }
    t[(y*GW+x)*3]=r/25; t[(y*GW+x)*3+1]=gg/25; t[(y*GW+x)*3+2]=b/25; }
  for(i=0;i<GW*GH*3;i++) g[i]=t[i];
  for(pass=0;pass<3;pass++){
    for(y=0;y<GH;y++) for(x=0;x<GW;x++) for(c=0;c<3;c++){ u32 s=0,n=0;
      for(j=-1;j<=1;j++) for(i=-1;i<=1;i++){ i32 xx=x+i,yy=y+j; if(xx<0||yy<0||xx>=GW||yy>=GH) continue; s+=g[(yy*GW+xx)*3+c]; n++; }
      t[(y*GW+x)*3+c]=s/n; }
    for(i=0;i<GW*GH*3;i++) g[i]=t[i]; }
  { u32 *xi=t+GW*GH*3, *wxs=xi+SW, *rc=wxs+SW, *lut=rc+GW*3;
    for(x=0;x<SW;x++){ i32 fx=x*256/20-128; if(fx<0) fx=0; xi[x]=fx>>8; wxs[x]=fx&255; if(xi[x]>=GW-1){ xi[x]=GW-2; wxs[x]=256; } }
    for(i=0;i<256;i++) lut[i]= inv ? 115+(i*120>>8) : (i*140)>>8;
    for(y=0;y<SH;y++){ i32 fy=y*256/20-128, y0,y1,wy; u32 *row=blur+(SH-1-y)*SW;
      if(fy<0) fy=0; y0=fy>>8; wy=fy&255; y1=y0+1; if(y1>=GH) y1=GH-1; if(y0>=GH) y0=GH-1;
      for(i=0;i<GW*3;i++){ i32 a=g[y0*GW*3+i], d=g[y1*GW*3+i]; rc[i]=(a*256+(d-a)*wy); }
      for(x=0;x<SW;x++){ u32 *p=rc+xi[x]*3; i32 w=wxs[x], r,gg,bb;
        r=(p[0]*(256-w)+p[3]*w)>>16; gg=(p[1]*(256-w)+p[4]*w)>>16; bb=(p[2]*(256-w)+p[5]*w)>>16;
        if(r>255)r=255; if(gg>255)gg=255; if(bb>255)bb=255;
        row[x]=(lut[r]<<16)|(lut[gg]<<8)|lut[bb]; } } }
  SB[3]=0;     /* o player BT refaz o fundo dele (com a barra azul) quando voltar a aparecer */
  Dbg(F_DESF,skin(),GetTick()-t0);
}
static u32 hashcov(void){ u32*c=(u32*)SB[2], h=0x811C9DC5; for(u32 i=0;i<CW*CW;i+=37){ h^=c[i]; h*=16777619; } return h; }
/* confere se o MAX ja recebeu uma capa nova; se sim copia e refaz o desfoque. 1 = mudou */
static u32 capa_confere(void){
  if(SB[0]!=SB_MAGIC || !SB[1] || !SB[2] || !SB[7] || !SB[0x50/4]) return 0;
  if(MC[3]!=1 || !MC[5]) return 0;
  if(!CapaValida(0x300000,MC[6],GetTick(),MC[7])) return 0;
  HANDLE dc=CDC0(0); if(!dc) return 0;
  HANDLE old=SelectObjectW(dc,(HANDLE)MC[5]); u32 r=0;
  if(old && old!=(HANDLE)0xffffffff){
    if(BitBlt((HANDLE)SB[1],0,0,CW,CW,dc,0,0,0x00CC0020)){ u32 h=hashcov(); if(h!=E[12]){ E[12]=h; r=1; } }
    SelectObjectW(dc,old); }
  DelDC(dc);
  if(r){ desfoca(); SB[0x2c/4]=1; }      /* H6: marca que ha capa (ex.: memoria criada pela tela escura) */
  return r;
}
/* H6: se o player BT ainda nao abriu nesta partida, a memoria da capa (0x300E00) nao existe.
   Cria igual ao blur2 faria, para a tela escura poder receber e desenhar a capa. */
static HANDLE mkdib2(HANDLE ref,i32 w,i32 h,u32**bits){
  u32 b[13]={40,(u32)w,(u32)h,(32<<16)|1,3,0,0,0,0,0,0xFF0000,0xFF00,0xFF};
  *bits=0; HANDLE bm=CreateDIBSection(ref,b,0,(void**)bits,0,0); return *bits?bm:0;
}
static void sb_init(u32 hw){
  if(SB[0]==SB_MAGIC || SB[4]) return;
  HANDLE scr=GetDCw(hw); if(!scr) return;
  for(u32 i=1;i<0x74/4;i++) SB[i]=0;
  SB[0x70/4]=99;
  HANDLE dc=CreateCompatibleDC(scr); u32*b=0; HANDLE bm=mkdib2(scr,CW,CW,&b);
  if(dc && bm){ SelectObject(dc,bm); SB[1]=(u32)dc; SB[2]=(u32)b;
    HANDLE bb=mkdib2(scr,800,480,&b);
    if(bb){ u32*sc=0; SB[7]=(u32)b; SB[0x28/4]=(u32)bb;
      if(mkdib2(scr,128,64,&sc)) SB[0x50/4]=(u32)sc;
      SB[0x30/4]= skin()==3; SB[0]=SB_MAGIC; } }
  Dbg(F_SBI,SB[0]==SB_MAGIC);
  RelDCw(hw,scr);
}
static u32 hstr(const u16*s,u32 h){ if(s) while(*s){ h^=*s++; h*=16777619; } return h; }
/* H7: icone de confirmacao (anterior/play/pausa/proxima) desenhado direto no DIB (de baixo para cima) */
static void px_mix(u32*b,i32 x,i32 y,u32 c,u32 a){
  if(x<0||y<0||x>=800||y>=480) return; u32*p=b+(479-y)*800+x, d=*p;
  u32 r=(((d>>16)&255)*(256-a)+((c>>16)&255)*a)>>8, g=(((d>>8)&255)*(256-a)+((c>>8)&255)*a)>>8, bl=((d&255)*(256-a)+(c&255)*a)>>8;
  *p=(r<<16)|(g<<8)|bl;
}
static void tri(u32*b,i32 cx,i32 cy,i32 h,i32 dir){      /* triangulo apontando para dir (+1 direita, -1 esquerda) */
  for(i32 dy=-h;dy<=h;dy++){ i32 w=(h-(dy<0?-dy:dy))*13/10;
    for(i32 dx=0;dx<=w;dx++) px_mix(b,cx+(dir>0?dx-(h*13/20):(h*13/20)-dx),cy+dy,0xFFFFFF,235); }
}
static void retang(u32*b,i32 x0,i32 y0,i32 x1,i32 y1){ for(i32 y=y0;y<=y1;y++) for(i32 x=x0;x<=x1;x++) px_mix(b,x,y,0xFFFFFF,235); }
static void icone(u32*b,u32 ic){
  i32 cx= ic==1?133 : ic==4?667 : 400, cy= ic==1||ic==4 ? 240 : 425, R=52;   /* no lado tocado; play/pausa embaixo */
  for(i32 y=-R;y<=R;y++) for(i32 x=-R;x<=R;x++) if(x*x+y*y<=R*R) px_mix(b,cx+x,cy+y,0x000000,150);
  if(ic==1){ retang(b,cx-24,cy-18,cx-19,cy+18); tri(b,cx+2,cy,18,-1); }           /* anterior |< */
  else if(ic==4){ retang(b,cx+19,cy-18,cx+24,cy+18); tri(b,cx-2,cy,18,1); }       /* proxima >| */
  else if(ic==2){ tri(b,cx+4,cy,22,1); }                                          /* play */
  else if(ic==3){ retang(b,cx-15,cy-20,cx-5,cy+20); retang(b,cx+5,cy-20,cx+15,cy+20); }   /* pausa */
}
static u32 fonte_bt(void){                         /* fonte de audio ativa = Bluetooth (4)? */
  u32 s=SYS; if(s<0x10000) return 0;
  i32 n=*(i32*)(s+0x84+0x28); if(n<=0 || n>16) return 0;
  return *(u32*)(s+0x84+4*n)==4;
}
/* H8: estado play/pausa do Bluetooth: 1 = tocando */
static u32 pausado(void){
  u32 m=MGRBT; if(m<0x10000 || !fonte_bt()) return 0;
  u32 b=*(u32*)(m+0xa8); if(b<0x10000) return 0;
  return *(u32*)(b+0x650)!=1;
}
static const u16 *const DSEM[7]={u"dom",u"seg",u"ter",u"qua",u"qui",u"sex",u"sáb"};
static const u16 *const MES[12]={u"jan",u"fev",u"mar",u"abr",u"mai",u"jun",u"jul",u"ago",u"set",u"out",u"nov",u"dez"};
static const u16 T_PAUSA[]=u"Pausado";
static void data_txt(u16*d){        /* "seg, 21 dez" */
  u16 st[8]; GetLocalTimeW(st); u32 i=0; const u16*p=DSEM[st[2]%7];
  while(*p) d[i++]=*p++; d[i++]=','; d[i++]=' ';
  if(st[3]>=10) d[i++]=(u16)('0'+st[3]/10); d[i++]=(u16)('0'+st[3]%10); d[i++]=' ';
  p=MES[(st[1]+11)%12]; while(*p) d[i++]=*p++; d[i]=0;
}
/* H9: Bluetooth / sinal / bateria do celular no canto de cima (dados que a central ja recebe do celular)
   B=[[0x187be4]+0xa8]: +0x640 sinal 0..5 (0xff = sem), +0x188 = 1 se sem sinal, +0x644 bateria 0..3
   BT conectado: [0x187b38]+0x10 == 1 (mesmo teste do MAX41) */
static u32 fone_estado(void){
  u32 s=SYS, m=MGRBT; if(s<0x10000 || m<0x10000) return 0;
  if(*(u32*)(s+0x10)!=1) return 0;
  u32 b=*(u32*)(m+0xa8); if(b<0x10000) return 1;
  u32 sg=*(u32*)(b+0x640), bt=*(u32*)(b+0x644);
  if(sg>5 || *(u32*)(b+0x188)) sg=0xf; if(bt>3) bt=0xf;
  return 1 | (sg<<4) | (bt<<8);
}
static void linha(u32*b,i32 x0,i32 y0,i32 x1,i32 y1,u32 c){
  i32 dx=x1-x0, dy=y1-y0, n=(dx<0?-dx:dx)>(dy<0?-dy:dy)?(dx<0?-dx:dx):(dy<0?-dy:dy); if(!n) n=1;
  for(i32 i=0;i<=n;i++){ i32 x=x0+dx*i/n, y=y0+dy*i/n;
    px_mix(b,x,y,c,255); px_mix(b,x+1,y,c,255); px_mix(b,x,y+1,c,160); px_mix(b,x-1,y,c,110); }
}
static void caixa(u32*b,i32 x0,i32 y0,i32 x1,i32 y1,u32 c){ for(i32 y=y0;y<=y1;y++) for(i32 x=x0;x<=x1;x++) px_mix(b,x,y,c,255); }
static void fone_icones(u32*b,u32 est,u32 c){
  if(!(est&1)) return;
  i32 X=638, Y=12;                                   /* canto superior direito */
  i32 cx=X+8;                                        /* runa do Bluetooth */
  linha(b,cx-7,Y+8,cx+7,Y+20,c); linha(b,cx+7,Y+20,cx,Y+27,c); linha(b,cx,Y+27,cx,Y+2,c);
  linha(b,cx,Y+2,cx+7,Y+9,c); linha(b,cx+7,Y+9,cx-7,Y+22,c);
  u32 sg=(est>>4)&0xf;
  if(sg!=0xf){ i32 bx=X+28; u32 dim=(c>>1)&0x7f7f7f;     /* barras apagadas: metade do brilho */
    for(i32 i=0;i<5;i++){ i32 h=5+i*4; caixa(b,bx+i*7,Y+27-h,bx+i*7+4,Y+27,(u32)i<sg?c:dim); } }
  u32 bt=(est>>8)&0xf;
  if(bt!=0xf){ i32 tx=X+72;
    caixa(b,tx,Y+8,tx+34,Y+9,c); caixa(b,tx,Y+25,tx+34,Y+26,c); caixa(b,tx,Y+8,tx+1,Y+26,c); caixa(b,tx+33,Y+8,tx+34,Y+26,c);
    caixa(b,tx+35,Y+13,tx+38,Y+21,c);
    for(u32 i=0;i<bt;i++) caixa(b,tx+4+i*10,Y+12,tx+11+i*10,Y+22,c); }
}
static void compoe(u32 mod,u16*hora){
  HANDLE dc=(HANDLE)E[2]; u32*b=(u32*)E[3];
  u32 capa = SB[0]==SB_MAGIC && SB[0x2c/4] && SB[0x1c/4];
  for(u32 i=0;i<800*480;i++) b[i]=0;
  if((mod==2||mod==3) && capa) escurece(b,(u32*)SB[0x1c/4],800*480, mod==2?165:115);   /* o desfoque ja vem escurecido (x0,55) */
  if(mod==3 && capa) StretchBlt(dc,60,120,240,240,(HANDLE)SB[1],0,0,CW,CW,0x00CC0020);
  const u16*tit,*art; musica(&tit,&art);
  SetBkModeW(dc,1);
  HANDLE fr=(HANDLE)E[4], ft=(HANDLE)E[5], fa=(HANDLE)E[6];
  if(mod==1){ texto(dc,fr,hora,0,100,800,300,0xE0E0E0,1); texto(dc,ft,tit,40,310,760,350,0xBEBEBE,1); texto(dc,fa,art,40,350,760,385,0x787878,1); }
  else if(mod==2){ texto(dc,fr,hora,0,90,800,280,0xF0F0F0,1); texto(dc,ft,tit,40,285,760,325,0xE6E6E6,1); texto(dc,fa,art,40,325,760,360,0xAAAAAA,1); }
  else if(mod==3){ texto(dc,fr,hora,340,110,780,260,0xF0F0F0,0); texto(dc,ft,tit,345,262,780,300,0xE1E1E1,0); texto(dc,fa,art,345,300,780,335,0xA0A0A0,0); }
  else { texto(dc,fr,hora,0,150,800,320,0x737373,1); texto(dc,fa,tit,40,320,760,352,0x5A5A5A,1); }
  { u16 dt[20]; data_txt(dt);                                    /* H8: data */
    if(mod==1) texto(dc,fa,dt,0,62,800,96,0x9A9A9A,1);
    else if(mod==2) texto(dc,fa,dt,0,52,800,86,0xC8C8C8,1);
    else if(mod==3) texto(dc,fa,dt,345,78,780,110,0xB4B4B4,0);
    else texto(dc,fa,dt,0,118,800,150,0x505050,1); }
  if(tit && pausado()){                                           /* H8: aviso de pausa (ambar) */
    if(mod==1) texto(dc,fa,T_PAUSA,40,392,760,424,0x3CBEFF,1);
    else if(mod==2) texto(dc,fa,T_PAUSA,40,366,760,398,0x3CBEFF,1);
    else if(mod==3) texto(dc,fa,T_PAUSA,345,342,780,374,0x3CBEFF,0);
    else texto(dc,fa,T_PAUSA,40,356,760,388,0x2A80B0,1); }
  fone_icones(b,E[31], mod==4?0x6E6E6E : mod==1?0xAAAAAA : 0xE1E1E1);   /* H9 */
  if(E[21]) icone((u32*)E[3],E[21]);
  E[8]=(u32)capa | ((tit?1:0)<<1);
}
static void desenha(u32 forca){          /* forca: 1 = redesenha tudo, 2 = so copia para a tela (pedido do sistema) */
  u32 hw=E[0], mod=ST[2]; if(!hw||!E[1]||mod<1||mod>4) return;
  HANDLE scr=GetDCw(hw); if(!scr){ Dbg(F_ERR,1); return; }
  if(!E[2]){ u32 bi[10]={40,800,480,(32<<16)|1,0,0,0,0,0,0}; void*bits=0;
    HANDLE bm=CreateDIBSection(scr,bi,0,&bits,0,0), dc=CreateCompatibleDC(scr);
    if(!bm||!dc||!bits){ Dbg(F_ERR,2); RelDCw(hw,scr); E[1]=0; return; }
    SelectObject(dc,bm); E[2]=(u32)dc; E[3]=(u32)bits;
    E[4]=(u32)fonte(mod==3?130:170,400); E[5]=(u32)fonte(30,700); E[6]=(u32)fonte(24,400); }
  u16 st[8]; GetLocalTimeW(st);
  u32 min=st[4]*60+st[5];
  const u16 *tit,*art; musica(&tit,&art);
  u32 sig=hstr(art,hstr(tit,0x811C9DC5)), mm=0, mc=0;
  if(forca!=1 && E[11]!=sig) mm=1;
  if(!E[15] && MC[3]!=1 && BTDLG){                      /* H8: o player BT fechou e levou a entrega junto: religa */
    if(CapaInicia(hw,BTDLG)==1){ E[15]=1; E[16]=0; KillTimerW(hw,0x4D42); Dbg(F_PIPE,S_REL,MC[3]); }
    else if(!E[28]){ E[28]=1; Dbg(F_PIPE,S_NAO,MC[3]); } }
  if(E[15] && CapaPega()) E[16]++;                      /* H5: consome a fila de capas */
  if(forca!=1 && (++E[13]%3)==0) mc=capa_confere();      /* a cada ~1,2 s */
  E[11]=sig;
  if(mm||mc) Dbg(F_MUD,mm,mc,tit?tit:F_NADA);
  u32 ie=0; if(E[21] && (i32)(GetTick()-E[22])>=0){ E[21]=0; ie=1; }   /* H7: some o icone */
  u32 pz=pausado(), mp=0; if(pz!=E[29]){ E[29]=pz; mp=1; }               /* H8: mudou play/pausa */
  { u32 fe=fone_estado(); if(fe!=E[31]){ E[31]=fe; mp=1; } }              /* H9: sinal/bateria mudou */
  u32 novo=0;
  if(forca==1 || min!=E[7] || mm || mc || ie || mp){ novo=1;
    u16 hora[6]={(u16)('0'+st[4]/10),(u16)('0'+st[4]%10),':',(u16)('0'+st[5]/10),(u16)('0'+st[5]%10),0};
    compoe(mod,hora); E[7]=min; Dbg(F_LOG,mod,E[8]&1,(E[8]>>1)&1,st[4],st[5]); }
  /* H8: so copia para a tela quando mudou, quando o sistema pede (Present) ou a cada ~3 s.
     Assim a barra de volume (desenhada pelo MicomManager por cima) nao some em 0,4 s. */
  if(novo || forca==2 || (++E[30]%8)==0)
    BitBlt(scr,0,0,800,480,(HANDLE)E[2],0,0,0x00CC0020);
  RelDCw(hw,scr);
}
static void tique(u32 hw,u32 msg,u32 id,u32 t){ (void)msg;(void)t; if(id==TID && hw==E[0]) desenha(0); }
/* chamados pelos ganchos da vtable do CDarkDlg */
static void capa_para(void){
  if(!E[15]) return;
  E[15]=0; CapaPara();
  if(MC[2]){ WaitObj((HANDLE)MC[2],500); CapaLimpa(); }     /* espera a thread sair e limpa, p/ o player BT poder religar */
  Dbg(F_PFIM,E[16],MC[2]?1:0);
}
void escura_abre(u32 dlg){
  u32 hw = dlg ? *(u32*)(dlg+0x50) : 0;
  if(!hw || ST[2]<1 || ST[2]>4) return;
  if(E[1] && E[0]!=hw) KillTimerW(E[0],TID);
  if(E[2] && E[9]!=ST[2]){ E[4]=(u32)fonte(ST[2]==3?130:170,400); }   /* tamanho do relogio por modelo */
  E[9]=ST[2]; E[0]=hw; E[1]=1; E[7]=0xffffffff; E[13]=0; E[14]=0; E[28]=0; E[29]=pausado();
  sb_init(hw);
  if(!(E[15] && MC[0]==hw && MC[3]==1)){          /* se ja ligamos nesta janela, nao mexe */
    capa_para();
    E[16]=0;
    if(MC[3]==1) Dbg(F_PIPE,S_JA,MC[3]);
    else if(!BTDLG) Dbg(F_PIPE,S_SEM,MC[3]);
    else { if(CapaInicia(hw,BTDLG)==1){ E[15]=1; KillTimerW(hw,0x4D42); } Dbg(F_PIPE,E[15]?S_OK:S_NAO,MC[3]); } }
  E[12]=SB[0]==SB_MAGIC ? SB[3] : 0;                                 /* capa que ja esta no desfoque */
  if(SB[0]==SB_MAGIC && SB[0x2c/4] && skin()==0 && (ST[2]==2||ST[2]==3)) desfoca();   /* tira a barra azul */
  desenha(1);
  SetTimerW(hw,TID,400,(void*)tique);
}
void escura_fecha(u32 dlg){
  (void)dlg;
  if(E[1]){ KillTimerW(E[0],TID); E[1]=0; Dbg(F_FIM,E[14]); }
  capa_para();
}
/* Present (0x13d220) da tela escura: com modelo ativo, mostra o nosso desenho no lugar da pintura do MAX (sem piscar).
   devolve 1 = ja tratou; 0 = segue o original */
static void descanso_liga(void);
u32 escura_present(u32 cont){
  descanso_liga();
  if(!E[1] || !E[2] || cont<0x10000) return 0;
  u32 vt=*(u32*)(cont-4);
  if(vt==VT_BARRA){ E[14]++; return 1; }      /* H4: barra de status nao aparece por cima da tela escura */
  if(vt!=0x14f6ec) return 0;
  desenha(2); return 1;
}

/* ===================== H7: controles por toque ===================== */
/* chamado em todo WM_LBUTTONDOWN (menu.c toque): guarda o ponto e zera o tempo do descanso */
void escura_toque(u32 jan,i32 x,i32 y){
  E[24]=GetTick();
  if(jan && *(u32*)jan==VT_DARK){ E[17]=(u32)x; E[18]=(u32)y; E[20]=0; E[19]=1; }
}
/* WM_MOUSEMOVE no framework (0x13533c): maior distancia desde o toque */
void escura_move(u32 jan,u32 lp){
  if(!jan || *(u32*)jan!=VT_DARK || !E[19]) return;
  i32 x=(short)(lp&0xffff), y=(short)(lp>>16);
  i32 *r=(i32*)(jan+0x30); if(r[2]>0 && r[2]<=800 && r[3]>0 && r[3]<=480){ x+=r[0]; y+=r[1]; }
  i32 dx=x-(i32)E[17], dy=y-(i32)E[18]; if(dx<0)dx=-dx; if(dy<0)dy=-dy;
  u32 d=(u32)(dx>dy?dx:dy); if(d>E[20]) E[20]=d;
}
/* OnCommand da tela escura (vtable 0x14f730): id 0x3e8 = botao invisivel que cobre a tela */
u32 escura_cmd(u32 dlg,u32 id,u32 ev){
  if(id!=0x3e8 || !E[1] || ST[2]<1 || ST[2]>4) return DarkCmdOrig(dlg,id,ev);   /* modelo padrao MAX: como antes */
  i32 x=(i32)E[17], y=(i32)E[18]; u32 mov=E[20];
  /* o botao invisivel so chama aqui quando o dedo SOLTA (ev 2 ou 5, depende do estado da janela) */
  E[19]=0;
  if(mov>50 || y<120){ Dbg(F_CMD,x,y,mov,ev,A_SAIR); return DarkCmdOrig(dlg,id,ev); }
  u32 m=MGRBT;
  if(!m || !fonte_bt()){ Dbg(F_CMD,x,y,mov,ev,A_NADA); return 0; }
  const u16*a; u32 ic;
  if(x<267 || x>=533){
    u32 t=GetTick(); if(E[27] && t-E[27]<1500){ Dbg(F_CMD,x,y,mov,ev,A_REP); return 0; }   /* toque duplo: ignora */
    E[27]=t; BtEnvia(*(u32*)(m+0xa4),1,x<267?CMD_ANT:CMD_PROX,0);
    if(x<267){ a=A_ANT; ic=1; } else { a=A_PROX; ic=4; } }
  else { u32 st=0, b=*(u32*)(m+0xa8); if(b>=0x10000) st=*(u32*)(b+0x650);
    BtPlayStatus(m, st==1?0:1); if(st==1){ a=A_PAUSA; ic=3; } else { a=A_PLAY; ic=2; } }
  Dbg(F_CMD,x,y,mov,ev,a);
  E[21]=ic; E[22]=GetTick()+700; desenha(1);
  return 0;
}

/* ===================== H7: descanso de tela ===================== */
static u32 tela_topo(void){
  u32 arr=*(u32*)0x1860fc; i32 n=*(i32*)0x186100;
  if(arr<0x10000 || n<=0 || n>64) return 0;
  return *(u32*)(arr+4*(n-1));
}
static u32 tela_ok(u32 t){
  if(t<0x10000) return 0;
  u32 vt=*(u32*)t;
  return vt==0x14f8bc || vt==0x150c20 || vt==0x154be4 || vt==0x154108 || vt==0x15183c || vt==0x150638 || vt==0x151160;   /* Home, BT, FM, AM, USB, AUX, iPod */
}
static void bloq(const u16*m,u32 v){ if(E[26]!=(u32)m){ E[26]=(u32)m; Dbg(F_DESC_BL,m,v); } }
static void descanso_tique(u32 hw,u32 msg,u32 id,u32 t){
  (void)hw;(void)msg;(void)t; if(id!=TID_DESC) return;
  u32 d=ST[11]; if(d<1 || d>3) return;
  u32 agora=GetTick(), top=tela_topo();
  if(top!=E[25]){ E[25]=top; E[24]=agora; return; }           /* mudou de tela: conta de novo */
  if(E[1] || (top && *(u32*)top==VT_DARK)) { E[24]=agora; return; }   /* tela escura ja aberta */
  u32 lim = d==1?60000 : d==2?180000 : 300000;
  if(agora-E[24] < lim) return;
  E[24]=agora;
  if(!tela_ok(top)){ bloq(B_TELA,top?*(u32*)top:0); return; }
  u32 s=SYS;
  if(s>=0x10000 && *(u32*)(s+0xec)){ bloq(B_NAV,*(u32*)(s+0xec)); return; }
  if(s>=0x10000 && (*(u32*)(s+0xe4)||*(u32*)(s+0x22e0)||*(u32*)(s+0x23bc)||*(u32*)(s+0x23c0)||*(u32*)(s+0x23e8))){ bloq(B_SIS,s); return; }
  u32 dk=DarkDlg(); if(!dk) return;
  E[26]=0; Dbg(F_DESC_AB,lim/1000,*(u32*)top);
  ShowDlg(dk,0,0);
}
/* liga o relogio do descanso (1 vez), chamado a cada Present */
static void descanso_liga(void){
  if(E[23]) return;
  u32 w=*(u32*)0x186ce8; if(w<0x10000) return;
  u32 hw=*(u32*)(w+4); if(!hw) return;
  if(SetTimerW(hw,TID_DESC,2000,(void*)descanso_tique)){ E[23]=1; E[24]=GetTick(); }
}
