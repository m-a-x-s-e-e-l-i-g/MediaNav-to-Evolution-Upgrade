# MAX67 | MICOM TEST for first-generation MediaNav

Experimental build for the [2014 Duster report on MAX57](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/issues/3#issuecomment-8187878332) and [issue #53](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/issues/53). Use the [Portuguese test plan](TEST-PLAN.md). This package has only been tested offline.

## What changes

The original button opens a panel that queries eleven settings before returning from window creation. With no responses, MAX57 requests 33 waits totalling 4.5 seconds in this one operation. The [Logan log](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/issues/74#issuecomment-7244997994) shows a timeout. It does not identify which read failed or establish the reset cause.

MAX67 builds the controls first and uses the panel's window timer to refresh one field at a time. The first read covers the camera. Each refresh requests at most 300 ms of event waits, then yields to the window message loop. Lock contention and scheduling can take additional time. The native handler still controls USB activation, menu entry, writes and configuration readback.

Panel reads now require the expected reply length before copying. The native camera switch changes bit 2 of the second configuration byte. An incomplete read leaves **RVC ?** and prevents edits to this shared two-byte setting until a valid read. Reopen the panel to refresh it. The unit must supply a valid configuration to enable editing. The software never enables the camera automatically.

## Evidence and limits

The MIPS tests exercise parent button 5, panel creation, messages, the packet routines, timer cleanup, missing and malformed replies, and camera switch changes with simulated Windows CE and MCU responses. A real vehicle must still confirm screen stability, configuration retention after shutdown and video output. Do not rely on camera operation until checked.

This full update uses the stable MAX57 application set and the MAX63 installer path. It excludes the separate MAX64–66 audio experiments. The MCU image, kernel and DBoot are unchanged from MAX57. The [verification report](VERIFICATION.json) and [checksums](SHA256SUMS.txt) identify the tested package.

With Debugging enabled, module 4 events 430 through 440 follow the field order in [micom67.py](../../tools/installer_next/micom67.py). The high bit marks the start. The next two columns give the requested length and accepted length in bytes. Zero accepted bytes indicate an unavailable value. Event 430 covers the shared RVC setting. Event 403 records the existing RVC write. A returned value alone cannot establish persistence after shutdown. Keep raw logs private.
