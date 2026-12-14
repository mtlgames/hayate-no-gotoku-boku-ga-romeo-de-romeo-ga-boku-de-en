"""Original 5x9 Latin bitmaps. Each hex byte is a row, low bit at right."""
import struct

ROWS = """
00000000000000 04040404040004 0a0a0a00000000 0a0a1f0a1f0a0a
040f140e051e04 19190204081313 0c12140815120d 04040400000000
02040808080402 08040202020408 0004150e150400 0004041f040400
0000000000060408 0000001f000000 00000000000606 01010204081010
0e11131519110e 040c040404040e 0e11010204081f 1e01010e01011e
02060a121f0202 1f10101e01011e 0608101e11110e 1f010204080808
0e11110e11110e 0e11110f01020c 00060600000606 0006060000060408
01020408040201 00001f001f0000 10080402040810 0e110102040004
0e11171517100e 0e11111f111111 1e11111e11111e 0e11101010110e
1e11111111111e 1f10101e10101f 1f10101e101010 0e11101711110f
1111111f111111 0e04040404040e 0702020202120c 11121418141211
1010101010101f 111b1515111111 11191915131311 0e11111111110e
1e11111e101010 0e11111115120d 1e11111e141211 0f10100e01011e
1f040404040404 1111111111110e 111111110a0a04 1111111515150a
11110a040a1111 11110a04040404 1f01020408101f 0e08080808080e
10100804020101 0e02020202020e 040a1100000000 0000000000001f
08040000000000 00000e010f110f 10101e1111111e 00000f1010100f
01010f1111110f 00000e111f100e 0609081c080808 00000f11110f010e
10101e11111111 04000c0404040e 02000602020202120c 10101214181412
0c04040404040e 00001a15151515 00001e11111111 00000e1111110e
00001e1111111e1010 00000f1111110f0101 00001619101010 00000f100e011e
08081c08080906 0000111111110f 00001111110a04 0000111115150a
0000110a040a11 00001111110f010e 00001f0204081f 02040408040402
04040404040404 08040402040408 00000815020000
"""
GLYPHS = {chr(i): bytes.fromhex(rows).ljust(9, b'\0')
          for i, rows in enumerate(ROWS.split(), 32)}
GLYPHS['…'] = bytes.fromhex('00000000001515').ljust(9, b'\0')  # one letter: three 1x2 dots at columns 0, 2, 4


def tile(pair):
    # NFTR PLGC, 11x11 MSB first. One blank column between the two halves.
    left, right = map(GLYPHS.__getitem__, pair)
    bits = 0
    for a, b in zip(left, right, strict=True):
        if a >= 32 or b >= 32:
            raise ValueError("more than 5 pixels of ink")
        bits = (bits << 11) | a << 6 | b
    return (bits << 18).to_bytes(16, "big")


def slots(font):
    """Only repurpose contiguous CMAP ranges. Keep kana, symbols and input codes."""
    pos = font.index(b'PAMC')
    while pos:
        lo, hi, kind, _, nxt, index = struct.unpack_from("<4HIH", font, pos+8)
        if kind == 0 and lo >= 0x889f:
            for code in range(lo, hi+1):
                yield code.to_bytes(2, 'big'), index + code-lo
        pos = nxt-8 if nxt else 0


class Pairs:
    def __init__(self, font, reserved):
        self.font = bytearray(font)
        self.free = ((code, i) for code, i in slots(font) if code not in reserved)
        self.table = {}

    def pair(self, key):
        if key not in self.table:
            try:
                code, index = next(self.free)
            except StopIteration:
                raise ValueError("NFTR pair capacity exhausted") from None
            at = 0x3c + index*16
            self.font[at:at+16] = tile(key)
            # left bearing, ink width and advance
            width = self.font.index(b'HDWC') + 16 + 3*index
            self.font[width:width+3] = bytes((0, 11, 11))
            self.table[key] = code
        return self.table[key]

    def encode(self, text):
        if len(text) % 2:
            text += " "
        return b"".join(self.pair(text[i:i+2]) for i in range(0, len(text), 2))
