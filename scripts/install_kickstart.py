#!/usr/bin/env python3
"""Install your own Amiga Kickstart ROMs into the Papilio Retrocade's SPI flash for NanoMig.

NanoMig copies the Kickstart from the FPGA's SPI flash into SDRAM at power-up
(512 kbyte). The slots are the upstream NanoMig addresses for the Tang Nano 20K
(the Retrocade flash is 8 MB):

    0x400000  Kickstart 3.1   512 kbyte  (menu: Kickstart 3.1, the default)
    0x700000  Kickstart 1.3   512 kbyte  (menu: Kickstart 1.3; a 256 kbyte
                                           1.3 ROM is stored twice, which is
                                           0x700000 and 0x740000 as NanoMig expects)
    0x780000  Kickstart 3.2   512 kbyte  (only selectable in builds without DISABLE_KICK32)

The Kickstart ROMs are Cloanto/Commodore copyright and are not part of this
repository: use dumps of your own Amiga, or the decrypted ROMs from a licensed
Amiga Forever. The Board Recovery page (papilioworks.com/board-recovery) can
install them too: choose your BIOS folder and it finds the right files.

    python scripts/install_kickstart.py --check-only --ks31 kick31.rom --ks13 kick13.rom
    python scripts/install_kickstart.py <board-ip> --ks31 kick31.rom --ks13 kick13.rom --ks32 kick32.rom

Needs the board to run the Papilio ESP bootloader with the data flash
endpoints (port 3232). The write goes through POST /fpga-flash-write, which
erases the 4 kbyte sectors it covers, writes and verifies them by CRC. This
script checks every file first (size, not encrypted, Kickstart checksum) so a
bad dump is never written, and reads the flash back afterwards to compare.

    --check-only   only check the ROM files, don't touch the board
    --verify-only  only read the flash back and compare with the files

Nothing below 0x400000 is ever written, and nothing past the 8 MB flash end.
"""
import argparse
import hashlib
import http.client
import struct
import sys

FLASH_MIN_ADDR = 0x400000      # never write below this: below are the core, the Atari ST TOS and the C64 DOS ROMs
FLASH_END = 0x800000           # 8 MB flash
SLOT_KS31 = 0x400000
SLOT_KS13 = 0x700000
SLOT_KS32 = 0x780000
SLOT_SIZE = 0x80000            # 512 kbyte, what NanoMig copies


def kick_checksum_ok(data: bytes) -> bool:
    """Kickstart checksum: all 32 bit big endian words added with end-around
    carry give 0xFFFFFFFF (the checksum word is chosen to make it so)."""
    total = 0
    for (w,) in struct.iter_unpack(">I", data):
        total += w
        if total > 0xFFFFFFFF:
            total = (total & 0xFFFFFFFF) + 1
    return total == 0xFFFFFFFF


def check_rom(path: str, label: str) -> bytes:
    data = open(path, "rb").read()
    if data.startswith(b"AMIROMTYPE1"):
        raise SystemExit("%s: this is an encrypted Cloanto ROM (Amiga Forever). "
                         "It cannot be used; use a decrypted ROM or your own dump." % path)
    if len(data) not in (256 * 1024, 512 * 1024):
        raise SystemExit("%s: a Kickstart ROM is 256 or 512 kbyte, this file has %d bytes" % (path, len(data)))
    if len(data) == 256 * 1024 and label in ("3.1", "3.2"):
        raise SystemExit("%s: Kickstart %s is 512 kbyte, this file has 256 kbyte" % (path, label))
    if not kick_checksum_ok(data):
        raise SystemExit("%s: the Kickstart checksum is wrong, this is not a good dump" % path)
    # the ROM version is in the exec.library resident, but the file name and
    # size are enough here; print what to compare against known-good lists
    print("%s: %s, %d bytes, Kickstart checksum OK, sha256 %s" %
          (label, path, len(data), hashlib.sha256(data).hexdigest()))
    return data


def request(host, method, path, body=None, port=3232, timeout=120):
    conn = http.client.HTTPConnection(host, port, timeout=timeout)
    try:
        conn.request(method, path, body=body,
                     headers={"Content-Type": "application/octet-stream"} if body is not None else {})
        resp = conn.getresponse()
        return resp.status, resp.read()
    finally:
        conn.close()


def slot_image(data: bytes) -> bytes:
    """What goes into a 512 kbyte slot: a 256 kbyte ROM is stored twice."""
    return data * 2 if len(data) == 256 * 1024 else data


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("ip", nargs="?", help="board IP address (not needed with --check-only)")
    ap.add_argument("--ks31", metavar="ROM", help="Kickstart 3.1 file (512 kbyte), goes to 0x400000")
    ap.add_argument("--ks13", metavar="ROM", help="Kickstart 1.3 file (256 or 512 kbyte), goes to 0x700000 (a 256 kbyte ROM is stored twice)")
    ap.add_argument("--ks32", metavar="ROM", help="Kickstart 3.2 file (512 kbyte), goes to 0x780000")
    ap.add_argument("--check-only", action="store_true")
    ap.add_argument("--verify-only", action="store_true")
    ap.add_argument("--port", type=int, default=3232)
    a = ap.parse_args()

    if not (a.ks31 or a.ks13 or a.ks32):
        ap.error("give at least one of --ks31 / --ks13 / --ks32")

    jobs = []   # (addr, image, label)
    if a.ks31:
        jobs.append((SLOT_KS31, slot_image(check_rom(a.ks31, "3.1")), "Kickstart 3.1"))
    if a.ks13:
        jobs.append((SLOT_KS13, slot_image(check_rom(a.ks13, "1.3")), "Kickstart 1.3"))
    if a.ks32:
        jobs.append((SLOT_KS32, slot_image(check_rom(a.ks32, "3.2")), "Kickstart 3.2"))
    for addr, img, label in jobs:
        # belt and braces: the slots are fixed, but never trust arithmetic near an erase
        if addr < FLASH_MIN_ADDR or addr % 4096 or addr + len(img) > FLASH_END:
            raise SystemExit("internal error: %s slot 0x%X+%d is outside 0x%X..0x%X" %
                             (label, addr, len(img), FLASH_MIN_ADDR, FLASH_END))
    if a.check_only:
        return
    if not a.ip:
        raise SystemExit("board IP address needed")

    for addr, img, label in jobs:
        if not a.verify_only:
            print("writing %s: %d bytes to flash 0x%06X on %s ..." % (label, len(img), addr, a.ip))
            status, body = request(a.ip, "POST", "/fpga-flash-write?addr=0x%X" % addr, img, a.port)
            print("board says %d: %s" % (status, body.decode("utf-8", "replace").strip()))
            if status != 200:
                raise SystemExit("write failed")
        print("reading back %s ..." % label)
        status, back = request(a.ip, "GET", "/fpga-flash-read?addr=0x%X&len=%d" % (addr, len(img)), None, a.port)
        if status != 200 or back != img:
            raise SystemExit("read back differs from the file (status %d, %d bytes)" % (status, len(back)))
    print("flash matches the ROM files. Restart the FPGA core (power cycle) to use them.")


if __name__ == "__main__":
    main()
