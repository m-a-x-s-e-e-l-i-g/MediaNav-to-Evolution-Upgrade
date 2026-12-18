# MAXmade 7.0.6.MAX42 startup settings test

Open **Settings → System → page 2**. Tap **Startup** to switch between **Last source** and **Main menu**. Tap **USB wait** to cycle through 6, 12, 18, and 30 seconds. The defaults are **Last source** and **18 s**.

Extract `upgrade.lgu` and install as usual on first-generation MediaNav. Keep power and the update stick connected until the normal screen returns and **Settings → System Version** shows `7.0.6.MAX42`. [Installation guide](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade#before-you-start)

1. Pick **Main menu** while listening to FM or USB. Shut down completely, start again, and check that the main menu opens and the setting still reads **Main menu**.
2. Pick **Last source** and **USB wait: 6 s**. Repeat with USB as the last source. On one boot leave the music stick connected. On another boot remove it and check that the unit falls back to Home.
3. Play a USB track other than the first one and note the position. Shut down normally. On a computer, add or delete a different track on the same stick, then reconnect it and restart. Check the original track and approximate position. Repeat after deleting the saved track to check that startup falls back cleanly.

The USB resume check compares the saved track path, file identity, and volume capacity. Adding or removing another file changes free space, which the resume check already ignores. Report both the screen that opens and the track that plays. [Issue #78](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/issues/78#issuecomment-7749329574)
