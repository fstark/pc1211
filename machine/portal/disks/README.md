# Portal disk images

The disks the emulator takes (`sdl/`, `portal.py`): raw sector images,
no header, 256-byte sectors, 16 a track, single sided: track 0 sectors
1 to 16, then track 1, and so on. A disk formatted for 40 tracks gives
163840 bytes, one formatted for 35 gives 143360. Any file that is not a
whole number of sectors, or is over 40 tracks, is refused.

`0001.img` to `0025.img` come from the HxC dumps of the original Portal
disks, `disks/dumps/NNNN.afi` in the [portal repo](https://github.com/fstark/portal)
(its `disks/README.md` says what each disk is). HxC's `hxcfe` converts
them:

    hxcfe -finput:0022.afi -conv:RAW_LOADER -foutput:0022.img

`convert.sh` does it for every dump. It takes hxcfe built from
[HxCFloppyEmulator](https://github.com/jfdelnero/HxCFloppyEmulator)'s
sources (`cd build && make HxCFloppyEmulator_cmdline`), by default in
`~/Development/HxCFloppyEmulator/build` (`HXC` to change it), and the
portal repo next to this one (`PORTAL_REPO`).

[Portal.md](../Portal.md) section 3 says what the images lack, section
4 what each disk boots to.

`pc1211.img` is not kept here: `python3 machine/portal/mkdisk.py
machine/portal/disks/pc1211.img` makes it, and the SDL front end has
it built in.

## What is on them

Each disk has a page, NNNN.md: its label, the dump's state, its
volume, what it boots to, its files, what is left in its free space.
[software.md](software.md) says what the programs and files are, from
running them in the emulator.
[leftovers/](leftovers/README.md) holds the text recovered from their
free space and from the ends of their files, mostly R2E's sources.

| Disk | Volume | Boots to | Holds | Same as |
|---|---|---|---|---|
| [0001](0001.md) | SYST1.9 | Prologue 1.9 A, the Epson test | Epson test, 1.9 tools; 2 bad sectors | 0020 |
| [0002](0002.md) | TELE12FE | Prologue 1.5 B (telecom) | BSC transmission test, sending side | 0016 |
| [0003](0003.md) | RETOUR | nothing | transmission test data | 0004 0017 0018 |
| [0004](0004.md) | RETOUR | nothing | transmission test data | 0003 0017 0018 |
| [0005](0005.md) | VERIF | Prologue 1.9 C (CCMC), VERIF | the Portal's check, MODENS; 1 bad sector | 0019 |
| [0006](0006.md) | SYSTEM35 | Prologue 1.5 D | floppy endurance tests | 0012 |
| [0007](0007.md) | TESTFLOP | Prologue 1.5 D | floppy tests, IMPRIM; CP/M-86 leftovers | 0022 |
| [0008](0008.md) | SAV | Prologue 1.9 E | TSMG; a deleted TR 3.6-1 | 0009 |
| [0009](0009.md) | SAV | Prologue 1.9 E | TSMG | 0008 |
| [0010](0010.md) | SYST | Prologue 1.5 F | IMP and its source, Transpac tests | |
| [0011](0011.md) | SYSTDV | Prologue 1.9 G (telecom), IMP | 1.9 tools, a printer test | 0023 |
| [0012](0012.md) | SYSTEM35 | the memory test | 0006's files, MPORT over the system; 1 bad sector | 0006 |
| [0013](0013.md) | TEST | Prologue 1.5 F | MACZ80, EDL, PATCH; tracks 35-39 lost | |
| [0014](0014.md) | COURS | Prologue 1.9 E | TSMG and its read and write tests | |
| [0015](0015.md) | VERIF | Prologue 1.9 C (CCMC), VERIF | 0005's, partly blank; VERIF's source deleted | |
| [0016](0016.md) | TELE12FE | Prologue 1.5 B (telecom) | BSC transmission test, sending side | 0002 |
| [0017](0017.md) | RETOUR | nothing | transmission test data | 0003 0004 0018 |
| [0018](0018.md) | RETOUR | nothing | transmission test data | 0003 0004 0017 |
| [0019](0019.md) | VERIF | Prologue 1.9 C (CCMC), VERIF | the Portal's check, MODENS | 0005 |
| [0020](0020.md) | SYST1.9 | Prologue 1.9 A, the Epson test | Epson test, 1.9 tools | 0001 |
| [0021](0021.md) | SYST1.9 | Prologue 1.9 A, the Epson test | Epson tests | 0020, mostly |
| [0022](0022.md) | TESTFLOP | Prologue 1.5 D | floppy tests, IMPRIM | 0007 |
| [0023](0023.md) | SYSTDV | Prologue 1.9 G (telecom), IMP | 1.9 tools, a printer test | 0011 |
| [0024](0024.md) | PORTAL | the memory test | MPORT and its source | |
| [0025](0025.md) | TESTFLOP | Prologue 1.5 D | floppy tests, MODENS | |
