"""Mochi slurps ramen in orbit.

One square picture: a cheerful corgi astronaut named Mochi floats
in zero gravity beside a porthole window overlooking Earth, chopsticks
in paw, while one escaped noodle strand loops around the bubble
helmet like Saturn's rings on its way to his mouth. This program
checks that the bundled JPEG really is the 1024x1024 picture the
gate expects, then places a byte-for-byte copy at /output/entry.png
(the gate accepts a whole PNG or JPEG there, at most 1 MiB).
"""

import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.path.join(HERE, "picture.jpg")
TARGET = "/output/entry.png"
WANT_W = 1024
WANT_H = 1024
MAX_BYTES = 1_048_576


def jpeg_dimensions(blob):
    """Walk JPEG markers until a start-of-frame segment gives the size."""
    if blob[:2] != b"\xff\xd8":
        raise ValueError("picture.jpg does not start with a JPEG SOI marker")
    pos = 2
    while pos + 4 <= len(blob):
        if blob[pos] != 0xFF:
            raise ValueError(f"expected a marker at byte {pos}")
        marker = blob[pos + 1]
        if marker in (0xD8, 0xD9) or 0xD0 <= marker <= 0xD7:
            pos += 2
            continue
        seg_len = struct.unpack(">H", blob[pos + 2 : pos + 4])[0]
        if marker in (0xC0, 0xC1, 0xC2):  # SOF0 / SOF1 / SOF2
            height, width = struct.unpack(">HH", blob[pos + 5 : pos + 9])
            return width, height
        if marker == 0xDA:  # start of scan: no frame header found
            break
        pos += 2 + seg_len
    raise ValueError("no start-of-frame segment found in picture.jpg")


def main():
    with open(SOURCE, "rb") as fh:
        blob = fh.read()
    if len(blob) > MAX_BYTES:
        sys.exit(f"picture.jpg is {len(blob)} bytes, over the 1 MiB gate cap")
    width, height = jpeg_dimensions(blob)
    if (width, height) != (WANT_W, WANT_H):
        sys.exit(f"picture.jpg is {width}x{height}, gate wants {WANT_W}x{WANT_H}")
    if blob[-2:] != b"\xff\xd9":
        sys.exit("picture.jpg is truncated: no JPEG EOI marker at the end")
    # Write straight to the destination (no tempfile: the grader may run
    # as a different user, and the file must end up world-readable).
    os.makedirs(os.path.dirname(TARGET), exist_ok=True)
    with open(TARGET, "wb") as fh:
        fh.write(blob)
    os.chmod(TARGET, 0o644)
    print(f"wrote {TARGET}: {width}x{height} JPEG, {len(blob)} bytes")


if __name__ == "__main__":
    main()
