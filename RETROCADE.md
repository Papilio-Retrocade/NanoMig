# NanoMig on the Papilio Retrocade

Port of NanoMig (Minimig Amiga core, upstream v0.22 / `645a907`, Dec 11 2026) to the Papilio Retrocade
(Tang Primer 20K core board GW2A-18C, external 16-bit SDRAM, ESP32-S3 FPGA Companion).
It is the stock Nano 20K A500 configuration (fx68k 68000, ECS, HDMI) with the 16-bit SDRAM settings of the Primer 25K.
**Status: builds, fits, meets timing, and boots on the board** (Dec 19 2026): Kickstart 3.1 (40.063) from flash 0x400000 and Kickstart 1.3 (34.5) from 0x700000 (the upstream addresses since Dec 21 2026; the first boot test used 0x300000/0x380000), picture on HDMI, OSD working. Only a short boot test so far (see "Not verified").

## Build results (Gowin Education V1.9.11.03)

| | Stock Nano 20K (`gw_sh scripts/build.tcl nano20k`) | Retrocade (`gw_sh build_retrocade.tcl`) |
|---|---|---|
| Logic | 16373/20736 (79%) | 15809/20736 (77%) |
| Registers | 7574/15915 (48%) | 7452/16173 (47%) |
| CLS | 9208/10368 (89%) | 9200/10368 (89%) |
| BSRAM | 25/46 | 25/46 |
| DSP | 7.25/24 | 7.25/24 |
| clk85 (needs 85.6 MHz) | 103 MHz | 134 MHz |
| clk28 (needs 28.5 MHz) | 38.6 MHz | 38.0 MHz |
| clk_hdmi_pixel (needs 28.6 MHz) | 92 MHz | 84 MHz |
| Negative slack (setup/hold) | none | none |
| Build time | about 4 minutes | about 4 minutes |

The chip is not full (77% logic) but CLS is at 89%, so there is little room for added features.
Both builds log a few "Can't calculate clocks' relationship" warnings between unrelated clock domains.
The Retrocade bitstream is `src/impl/pnr/nanomig_papilio_retrocade.fs`.

## What differs from the Nano 20K version

| Area | Change |
|---|---|
| Target | `scripts/build.tcl retrocade` (wrapper `src/build_retrocade.tcl`): device GW2A-18C, SSPI and MSPI pins as GPIO (as in the Retrocade C64 port) |
| Pins | `src/tang/retrocade/nanomig.cst`, from the C64 port. SDRAM chip select on **L14**, no CKE pin. The Retrocade v1.5 schematic and hardware README say T9/B14; that is wrong, the working ports use L14 |
| Clocks | `src/tang/retrocade/amigaclks.v`: same PLL setup as the Nano 20K, device string GW2A-18C |
| SDRAM | upstream `misc/sdram.sv` with the Primer 25K parameters: 16 bit, 13 row bits, 9 column bits, `SDRAM_SYNC_DELAY 2`, no `SDRAM_CKE`. The W9825G chip is 32 MB; the core uses the first 8 MB |
| Top | upstream `top.sv` with three new options: `NO_BUTTONS`, `NO_LEDS`, `NO_FLASH_HOLD_WP` (the Retrocade has no buttons or LEDs and the flash hold/wp pins are not wired). The ESP32-S3 Companion uses the existing `companion_*` ports |
| Kickstart | read from flash at the upstream addresses: **0x400000** (3.1, default), **0x700000** (1.3, a 256 KB ROM also at 0x740000), 0x780000 (3.2, not in the menu). The Retrocade flash is 8 MB |
| Menu | Kickstart 3.2 entry removed (no room), via `DISABLE_KICK32` and `<!--NOT NO_KICK32 -->` in `amiga.xml` |
| Not present | DB9 joysticks, MIDI, drive-sound buzzer, LCD. Joysticks and mouse would have to come through the ESP32 Companion (USB); untested |

Memory: fast RAM options stop at 4 MB (as the Primer 25K build); `ENABLE_FASTMEM_8MB` is not set.

## Installing the Kickstart ROMs

Kickstart is copyrighted (Cloanto/Commodore) and is not included. Use dumps of your own Amiga, or *decrypted* ROMs
from a licensed Amiga Forever (encrypted `AMIROMTYPE1` files cannot be used and are refused by the script).

    python scripts/install_kickstart.py --check-only --ks31 kick31.rom --ks13 kick13.rom
    python scripts/install_kickstart.py <board-ip> --ks31 kick31.rom --ks13 kick13.rom [--ks32 kick32.rom]

| Flash address | Content |
|---|---|
| 0x400000 | Kickstart 3.1, 512 kbyte |
| 0x700000 | Kickstart 1.3, 512 kbyte (a 256 kbyte ROM is written twice, 0x700000 and 0x740000, as NanoMig expects) |
| 0x780000 | Kickstart 3.2, 512 kbyte (only selectable in a build without `DISABLE_KICK32`) |

These are the upstream NanoMig addresses; the other Retrocade cores use the rest of the 8 MB flash (see `retrocade-hardware/flash-memory-map.md` in papilio-works). **Never write below 0x400000 with this script.** The script checks size, encryption and the Kickstart
checksum before it writes, refuses anything outside 0x400000-0x7FFFFF, then reads the flash back and compares.
It uses the Papilio ESP bootloader's `/fpga-flash-write` and `/fpga-flash-read` endpoints (port 3232);
this has not been confirmed on the board with these ROM sizes. The `--check-only` mode was tested with generated
(non-copyrighted) images only.

## Companion menu

The FPGA-Companion fork (Papilio-Retrocade, v2.2.9) parses only `menu`, `fileselector`, `list` and `button`.
NanoMig's `amiga.xml` also uses three elements it does not know:

| Element | Where | In the Retrocade build? |
|---|---|---|
| `cfgselector` (Config: pick an `.ini`) | top level of the menu | **yes** |
| `image` (Kickstart file loader) | only with `ENABLE_ROM_LOADER` | no |
| `range` (LCD V-Pos) | only on LCD builds | no |

So the one that matters on the Retrocade is `cfgselector`: the Companion logs "Unexpected menu element" and the
entry will not appear (the rest of the menu is unaffected). Adding these to the fork is left as a follow-up.
HDF (hard disk image): the IDE option and `dh0.hdf`/`dh1.hdf` entries are in the menu (Storage submenu). Note that `/rom-load` always inserts into DF0 and is capped at 1 MB; pick an HDF with the Harddisk DH0 file selector (copy big images to the SD card yourself).

## Tested on the board

- Core loaded into FPGA SRAM; `install_kickstart.py` wrote Kickstart 3.1 (A600 40.063, 512 KB) and 1.3 (A500 34.5, 256 KB, stored twice) and read both back identical.
- Kickstart 3.1 boots to the insert-disk screen on HDMI with the NanoMig OSD; switching the menu to Kickstart 1.3 resets and boots 1.3 from 0x700000.
- ADF: `Pinball I.Q..adf` (an educational 1987 MicroEd disk) sent with the Companion's `/rom-load`, hot-inserted into DF0, read from the SD card, booted under Kickstart 1.3 to its title screen; a space bar sent through the network keyboard advanced it, so ADF reading and keyboard input work.
- A second disk, `9 Lives` (a cracked copy with a trainer menu), booted under Kickstart 3.1: cracktro with colour-gradient text, then the trainer menu after two keyboard space presses. The next step needs a left mouse click, which could not be sent. A 900 KB `/rom-load` takes about one minute over WiFi (a 60 s curl timeout failed once; use a longer one).
- USB host (BOOT button toggle on the ESP32) with a keyboard, mouse and gamepad attached: Jack reported space bar and left mouse button working in `9 Lives`, and its title music playing (Paula audio works). Playing with the gamepad: see the Hybris entry (`Swap Joyst`). Bluetooth LE keyboards and mice are unreliable in the Companion (see tasks.md).
- NanoMig is also written to the FPGA's SPI flash (Papilio Loader, `fpga_target=flash`) and boots from it; the Kickstart ROMs at 0x400000+ are not touched by that.
- Hybris (`Hybris.adf`) boots to its title screen. Controls: keyboard and mouse on the USB port, Xbox Wireless Controller paired over Bluetooth LE (it paired without a code). **`Swap Joyst` must be On** (the upstream default): with it Off the gamepad lands in port 1, the mouse port, and the Amiga reads it as a mouse. With it On, Hybris and Pac-Mania play with the gamepad. A game's trainer/title menu may need the mouse or keyboard to start (Hybris cannot be started with the gamepad alone). The slow disk access seen earlier was the Companion logging every SD sector, read and write over the WiFi log, not the core; those log lines are silenced in the Companion fork (branch `retrocade-amiga-fixes`). USB host takes only two devices reliably (the ESP32-S3 runs out of host channels with keyboard + mouse + gamepad). The freeze seen with `9 Lives` (solid dark red picture) is not diagnosed; it may be that cracked disk on Kickstart 3.1.
- Power cycle: the board boots NanoMig from the SPI flash on its own (tested).
- Pac-Mania (`Pac-Mania.adf`) is playable with the gamepad (`Swap Joyst` On). `9 Lives` and Hybris also work: with `Swap Joyst` Off the pad is in port 1 and moves the pointer, which starts games whose menus need a mouse.
- HDF: `dh0.hdf` (Mean Machine, 256 KB) selected in Harddisk DH0 mounts as drive 4 (IDE Enabled), but nothing boots from it: it and the other HDFs on hand (`WHDLoad.hdf`, 318 game volumes) are bare `DOS` volumes without a partition table (RDB), which the Kickstart 3.1 IDE driver does not mount. A bootable RDB image (Workbench install) is needed for a real test.
- The flash on this board reports 8 MB (8192 KB), so there would be room for 3.2 at an address above 0x400000; not done.

## Known limitation: saved Kickstart 3.2

The Retrocade menu has no Kickstart 3.2 entry (no 3.2 ROM is installed). If a saved `amiga.ini` on the SD card holds `var K=2` (for example copied from another NanoMig board), the core selects the 3.2 flash slot (0x780000), where nothing is installed, and the machine does not boot. Delete the `K` line from `amiga.ini` or pick Kickstart 1.3/3.1 in the OSD to recover. A guard in `top.sv` that maps K=2 to 3.1 was tried, but any change to the netlist moved the placement and the SDRAM interface then failed on the board (see the SDRAM note below); it is left out until the SDRAM timing is made robust.

## SDRAM timing note

The SDRAM clock phase (`PSDA_SEL` 1100 = 270 degrees, from the Nano 20K) is untuned for this board and the interface is placement-sensitive: the first Retrocade bitstream and the one built from the same netlist run Pac-Mania, while a bitstream with one extra `top.sv` branch (different placement) crashed it at 270, 247 and 292 degrees. Treat bitstreams as verified only after a game has run on the board.

## Not verified

- Only a handful of single-disk ADFs were tried (Pinball I.Q., 9 Lives, Hybris, Pac-Mania): multi-disk games, long-run stability (a 15+ minute session).
- Kickstart 1.3 in flash was verified after the write, not re-read after the core went into flash (it boots).
- SDRAM at 85 MHz on the Retrocade's external module. The SDRAM clock phase
  (270 degrees, from the Nano 20K PLL setup) is untuned for this board.
- Reading Kickstart from flash at 85 MHz while the ESP32 shares the chip.
- PAL 50 Hz over HDMI: the core outputs the Amiga's native timing (28.4 MHz pixel clock). Some monitors and
  capture devices may not lock on 50 Hz.
- Booting from an HDF hard disk (needs an RDB image), the `cfgselector` menu entry.
