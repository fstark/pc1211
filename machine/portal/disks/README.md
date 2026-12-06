# Portal disk images

The disks the emulator takes (`sdl/`, `portal.py`): raw sector images,
no header. Each holds a single-sided disk of 40 tracks of 16 sectors of
256 bytes, so 163840 bytes, in order track 0 sectors 1 to 16, then
track 1, and so on. Any other file is refused.

`0001.img` to `0025.img` come from the HxC dumps of the original Portal
disks, `../portal/disks/dumps/NNNN.afi` (the [portal repo](https://github.com/fstark/portal);
its `disks/README.md` says what each disk is). They were made with:

    python3 machine/portal/afi.py --all machine/portal/disks

A sector that could not be read is filled with E5. Most disks lose
tracks 35 to 39 that way; [Portal.md](../Portal.md) section 3 has the
details and section 4 says which disks boot.

HxC's own tool makes the same kind of image:

    hxcfe -finput:0022.afi -conv:RAW_LOADER -foutput:0022.img

`pc1211.img` is not kept here: `python3 machine/portal/mkdisk.py
machine/portal/disks/pc1211.img` makes it, and the SDL front end has
it built in.
