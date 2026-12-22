# Night screen (dark screen) source - v3, tested in the car

Related issues: #102 (Previous/Next), #103 (cover with the screensaver), #104 (Paused + date), #105 (phone icons).

Reference source for the night screen features already ported to MAX47/MAX48, plus the fixes and
additions made after v2. This is the code running in my car (Renault Logan, first-generation MediaNav,
MAX35 base). Addresses are for the MAX35 AppMain (sha256 f42977f8..., identical to MAX33).
Comments are in Portuguese.

`escura.c` is the night screen, `menu.c` the Settings > Display rows and touch hook, `tema.c` the
theme/config file. `build_tema.py` shows every hook address. The full build (stage 1 + Blue.exe +
MicomManager) is in `maxh-medianav-mods-v2.zip` in discussion #97.

## Changes since v2 (all tested in the car on 22 Dec 2026)

**Fix - Previous / Next taps did not change track.** v2 called `0x114fd4` / `0x115044`. Those are the
player's *long-press release* handlers: they send `0x1070702` / `0x1070602` (stop rewind / stop fast
forward), so the phone never skipped. The player's *short tap* path (CBTMainDlg OnCommand, ids
0x3e9 / 0x3eb, event 2) sends `0x1070401` (previous) and `0x1070301` (next) through
`0x11b464([[0x187be4]+0xa4], 1, code, 0)` and ignores repeats within 1.5 s (GetTickCount minus
`dlg+0x2704`). v3 does the same: see `escura_cmd()`, `CMD_ANT` / `CMD_PROX`.

**Fix - cover stopped updating when the screensaver opened the night screen over the Bluetooth
player.** At OnShow the player window still exists, so its cover pipeline is running
(`[0x30002c] == 1`) and the night screen leaves it alone. A moment later the player window is
destroyed; its WM_DESTROY (`0x239000`) stops the pipeline and nobody restarts it. v3 checks on every
400 ms tick: if the pipeline is stopped and the night screen does not own it, it starts it on its own
window (`0x238000(hwnd, [0x188270])`). See `desenha()`. The first attempt can fail while the old
thread exits; the next tick succeeds.

**New - "Paused" label and date.** Play state is `[[0x187be4]+0xa8]+0x650` (1 = playing), only when
the active source is Bluetooth. Date from GetLocalTime (Portuguese abbreviations in `DSEM` / `MES`).

**New - phone status icons (top right).** Bluetooth rune when `[0x187b38]+0x10 == 1`, network signal
`[[0x187be4]+0xa8]+0x640` (0..5, invalid when `+0x188` is set or the value is 0xff) and phone battery
`+0x644` (0..3, already mapped by HF_Battery_Level_Receive). Drawn directly into the DIB; redrawn
when a value changes.

**Change - fewer full-screen copies.** The night screen now copies its DIB to the screen only when the
content changes, when the system asks (Present), or every ~3 s, instead of every 400 ms. The volume
popup is drawn by MicomManager, and the 400 ms repaint was hiding it.
