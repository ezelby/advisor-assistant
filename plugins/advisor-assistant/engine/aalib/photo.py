"""Clean a photo before it goes on a public page. Phone photos carry the exact place they were taken."""
import os, struct

from . import UserError

BIGGEST = 2_500_000
KINDS = {".jpg": "jpg", ".jpeg": "jpg", ".png": "png", ".webp": "webp"}


def orientation(exif):
    """Which way up the camera was. It has to survive, or the photo turns on its side."""
    try:
        e = "<" if exif[6:8] == b"II" else ">"
        at = 6 + struct.unpack(e + "I", exif[10:14])[0]
        for i in range(struct.unpack(e + "H", exif[at:at + 2])[0]):
            tag, _, _, v = struct.unpack(e + "HHIH", exif[at + 2 + 12 * i:at + 12 + 12 * i])
            if tag == 0x0112:
                return v if 1 <= v <= 8 else 1
    except struct.error:
        pass
    return 1


def jpg(b):
    out, i, turn = b[:2], 2, 1
    while i + 4 <= len(b) and b[i] == 0xFF and b[i + 1] != 0xDA:
        mark, n = b[i + 1], struct.unpack(">H", b[i + 2:i + 4])[0]
        part = b[i:i + 2 + n]
        if mark == 0xE1 and part[4:10] == b"Exif\0\0":
            turn = orientation(part[4:])
        # APP0 is the file header, APP2 the color profile, APP14 how colors are stored. The other notes are dropped.
        if not (0xE1 <= mark <= 0xEF or mark == 0xFE) or mark in (0xE2, 0xEE):
            out += part
        i += 2 + n
    if turn != 1:
        exif = b"Exif\0\0MM\0*\0\0\0\x08\0\x01\x01\x12\0\x03\0\0\0\x01\0" + bytes([turn]) + b"\0\0\0\0\0\0"
        out = out[:2] + b"\xff\xe1" + struct.pack(">H", len(exif) + 2) + exif + out[2:]
    return out + b[i:]


def png(b):
    out, i = b[:8], 8
    while i + 8 <= len(b):
        n, kind = struct.unpack(">I", b[i:i + 4])[0], b[i + 4:i + 8]
        if kind not in (b"eXIf", b"tEXt", b"iTXt", b"zTXt", b"tIME"):
            out += b[i:i + 12 + n]
        i += 12 + n
    return out


def webp(b):
    out, i = b"", 12
    while i + 8 <= len(b):
        kind, n = b[i:i + 4], struct.unpack("<I", b[i + 4:i + 8])[0]
        part = b[i:i + 8 + n + n % 2]
        if kind == b"VP8X":
            part = part[:8] + bytes([part[8] & ~0x0C]) + part[9:]   # "has EXIF" and "has XMP"
        if kind not in (b"EXIF", b"XMP "):
            out += part
        i += 8 + n + n % 2
    return b"RIFF" + struct.pack("<I", len(out) + 4) + b"WEBP" + out


def clean(path):
    """(bytes safe to publish, file ending)"""
    kind = KINDS.get(os.path.splitext(path)[1].lower())
    if not kind:
        raise UserError(f"{os.path.basename(path)} can't go on a web page. Export it as a JPEG first.")
    if not os.path.isfile(path):
        raise UserError(f"Can't find the photo {path}")
    with open(path, "rb") as f:
        b = f.read()
    real = "jpg" if b[:2] == b"\xff\xd8" else "png" if b[:8] == b"\x89PNG\r\n\x1a\n" else "webp" if b[:4] == b"RIFF" and b[8:12] == b"WEBP" else ""
    if not real:
        raise UserError(f"{os.path.basename(path)} isn't really a {kind.upper()} file. Export it as a JPEG and try again.")
    if len(b) > BIGGEST:
        raise UserError(f"{os.path.basename(path)} is {len(b) / 1e6:.1f} MB, which is slow on a phone. Export it about 2000 pixels wide, under {BIGGEST / 1e6:.1f} MB.")
    return {"jpg": jpg, "png": png, "webp": webp}[real](b), real
