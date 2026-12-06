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
