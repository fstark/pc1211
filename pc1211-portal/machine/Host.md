# The host interface in 8085

pc1211's machine/Machine.md section 1 says what the machine layer needs
from its host; this is how the 8085 version (machine.asm) asks for it.
The same machine binary runs on every 8085 host: the tests
(machine8085.py), pc1211's SDL front end (until the C version) and the
Portal (portal/pc1211.asm, portal/Portal.md section 2). A host provides these
routines, and a 2 KB buffer TBUF, where a file is loaded before it is
copied (a failed load changes nothing):

| Routine | Does |
|---|---|
| HKEY | the next key pressed, A = its code, or 0 if none; never waits |
| HHELD | CY set if the key last returned by HKEY is still held down (hosts that cannot tell say released) |
| HSHOW | show the display: 24 cells at HL (PC-1211 codes), the annunciators in D, the cursor column in E (FFH none) and its kind in C (0 underscore, 1 block, 2 insertion frame); the host blinks it |
| HTIME | HL = a free-running count of milliseconds |
| HBEEP | one beep |
| HLOAD | the file whose header is at HL (a kind, then 7 name codes, 0-padded) into DE, BC bytes at most: CY clear, BC = its length; CY set, A = 1 no such file (nothing written), 2 failed, FFH no files kept |
| HSAVE | BC bytes at DE as the file with header HL, replacing one with that header: CY set, A = 2 failed (full, the disk), FFH |
| HDEL | the file with header HL gone (none: done): CY set, A = 2 failed, FFH |

BASIC's BEEP calls BEEPN (HL = the count), which sounds HBEEP that many
times.

The test hosts (machine8085.py, the SDL front end) build
machine/test_main.asm, whose routines are I/O ports they answer: HKEY
E0H, HHELD E1H, HSHOW E2H, HTIME E3H and E4H (the count's low byte
latches the high one), HBEEP E5H, HLOAD HSAVE HDEL E6H (out: 1, 2 or
3; in: the result). The Portal's are in portal/pc1211.asm.
