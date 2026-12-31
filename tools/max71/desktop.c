/* Temporary WinCE shell access. No boot markers, process termination or reboot.
 * The application remains visible underneath Explorer throughout the session.
 * The compiler and import builder use this table in declaration order. */
typedef unsigned U;
typedef unsigned short W;
typedef int I;
typedef void *P;
typedef const W *Text;
enum {
    MUTEX, LASTERROR, CLOSE, FIND, FOREGROUND, ACTIVATE, POSITION, VISIBLE,
    SHOW, MESSAGE, CREATE, SLEEP, MODULE, REGISTER, WINDOW, DESTROY,
    TIMER, KILLTIMER, GETMSG, TRANSLATE, DISPATCH, DEFAULTPROC,
    BEGIN, END, BRUSH, FILL, DELETE, COLOR, MODE, DRAW, UPDATE, COUNT
};
volatile U imports[COUNT];
#define API(n,args) ((U (*)args)imports[n])
#define find(cls) API(FIND,(Text,Text))(L##cls,0)
#define foreground() API(FOREGROUND,(void))()
#define show(h,n) API(SHOW,(U,U))(h,n)
#define visible(h) API(VISIBLE,(U))(h)
#define closeHandle(h) API(CLOSE,(U))(h)
#define message(s,flags) API(MESSAGE,(U,Text,Text,U))(0,s,L"Windows CE",0x40000|(flags))
#define position(h,after) API(POSITION,(U,I,I,I,I,I,U))(h,after,0,0,0,0,0x13)
#define activate(h) API(ACTIVATE,(U))(h)

static U app, desk, bar, button, back, barWasVisible;
static const W name[]=L"MaxMadeDesktopReturn";
static const W explorer[]=L"\\Windows\\explorer.exe";

static U startExplorer(void) {
    U pi[4];
    if (!API(CREATE,(Text,P,P,P,U,U,P,P,P,P))(explorer,0,0,0,0,0,0,0,0,pi))
        return 0;
    closeHandle(pi[0]);
    closeHandle(pi[1]);
    return 1;
}

static U proc(U h,U msg,U wp,U lp) {
    if (msg==0x202 || msg==0x10) { /* WM_LBUTTONUP or WM_CLOSE */
        back=1;
        return 0;
    }
    if (msg==0xf) {
        U ps[32];
        I rect[4]={0,0,176,52};
        U dc=API(BEGIN,(U,P))(h,ps);
        U brush=API(BRUSH,(U))(0x0048321c);
        if (brush) {
            API(FILL,(U,P,U))(dc,rect,brush);
            API(DELETE,(U))(brush);
        }
        API(COLOR,(U,U))(dc,0xffffff);
        API(MODE,(U,U))(dc,1);
        API(DRAW,(U,Text,I,P,U))(dc,L"Back to MediaNav",-1,rect,0x25);
        API(END,(U,P))(h,ps);
        return 0;
    }
    return API(DEFAULTPROC,(U,U,U,U))(h,msg,wp,lp);
}

static U makeButton(void) {
    U module=API(MODULE,(Text))(0);
    U wc[10]={0,(U)proc,0,0,module,0,0,0,0,(U)name};
    if (!API(REGISTER,(P))(wc)) return 0;
    button=API(WINDOW,(U,Text,Text,U,I,I,I,I,U,U,U,P))(
        8,name,L"Back to MediaNav",0x80000000,312,4,176,52,0,0,module,0);
    return button && API(TIMER,(U,U,U,P))(button,1,400,0);
}

static U restore(void) {
    if (find("AppMain")!=app) return 1; /* do not target a recycled HWND */
    position(app,0);
    activate(app);
    if (foreground()!=app) return 0;
    if (bar && !barWasVisible && find("HHTaskBar")==bar) show(bar,0);
    return 1;
}

static U session(void) {
    app=find("AppMain");
    if (!app || foreground()!=app || !visible(app)) return 0;
    if (message(L"Open the Windows CE desktop?\r\n\r\nUse only while parked. Changing system files can prevent startup.\r\n\r\nTap Back to MediaNav to return.",0x131)!=1)
        return 0;
    if (foreground()!=app) return 0;
    if (!makeButton()) return 1;

    desk=find("DesktopExplorerWindow");
    bar=find("HHTaskBar");
    barWasVisible=bar && visible(bar);
    if (!desk && !bar && !startExplorer()) return 1;
    /* Wait for both windows, including when Explorer was already starting. */
    for (U i=0;i<80;i++) {
        desk=find("DesktopExplorerWindow");
        bar=find("HHTaskBar");
        if (desk && bar && visible(desk)) break;
        API(SLEEP,(U))(100);
    }
    if (!desk || !bar || !visible(desk) || find("AppMain")!=app) return 1;
    U fg=foreground();
    if (fg!=app && fg!=desk && fg!=bar) return 0;

    show(button,5); /* SW_SHOW */
    if (!position(button,-1)) return 1;
    API(UPDATE,(U))(button);
    if (!visible(button)) return 1;
    show(bar,5);
    U failed=!position(app,1) || !activate(desk) || !visible(bar);
    if (failed) back=1;
    U msg[12];
    for (;;) {
        if (back || foreground()==app || find("DesktopExplorerWindow")!=desk ||
            find("HHTaskBar")!=bar || find("AppMain")!=app) {
            if (restore()) return failed;
            back=0; /* keep the control available for a second tap */
        }
        if ((I)API(GETMSG,(P,U,U,U))(msg,0,0,0)<=0) {
            restore();
            return 0;
        }
        API(TRANSLATE,(P))(msg);
        API(DISPATCH,(P))(msg);
    }
}

int entry(void) {
    U lock=API(MUTEX,(P,U,Text))(0,0,L"MAXmade_DesktopSession");
    if (!lock) return 1;
    U failed=0;
    if (API(LASTERROR,(void))()!=183) {
        failed=session();
        if (button) {
            API(KILLTIMER,(U,U))(button,1);
            API(DESTROY,(U))(button);
        }
        if (failed && app && find("AppMain")==app) {
            restore();
            message(L"Windows CE is unavailable. Please try again from System settings.",0x10);
            restore();
        }
    }
    closeHandle(lock);
    return failed;
}
