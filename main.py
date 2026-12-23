"""Deliver Mochi's zero-gravity ramen portrait to the judging gate.

The artwork shipped beside this script shows a corgi astronaut inside
a space station: bubble helmet on, chopsticks raised, and a single
runaway noodle curling through the cabin air toward his grin while
Earth fills the round window behind him. Before handing anything
over, the script proves the bundled file really is a complete square
JPEG of the required size, then copies it unchanged into place.
"""

import os
import sys

SCRIPT_FOLDER = os.path.dirname(os.path.abspath(__file__))
ARTWORK_PATH = os.path.join(SCRIPT_FOLDER, "picture.jpg")
DELIVERY_PATH = "/output/entry.png"
REQUIRED_EDGE = 1024
BYTE_CEILING = 1024 * 1024
OPENING_BYTES = b"\xff\xd8"
CLOSING_BYTES = b"\xff\xd9"
FRAME_MARKERS = frozenset((0xC0, 0xC1, 0xC2))
SCAN_MARKER = 0xDA


def load_artwork():
    """Return every byte of the picture that sits next to this file."""
    with open(ARTWORK_PATH, "rb") as handle:
        return handle.read()


def big_endian_pair(data, index):
    """Decode one unsigned 16-bit big-endian integer starting at index."""
    return (data[index] << 8) | data[index + 1]


def measure_frame(data):
    """Find the JPEG start-of-frame segment and report (width, height).

    Segments are skipped by their declared lengths; only the frame
    header carries the canvas dimensions, so the scan stops there.
    """
    if data[:2] != OPENING_BYTES:
        raise ValueError("artwork lacks the JPEG start-of-image marker")
    cursor = 2
    while cursor + 4 <= len(data):
        if data[cursor] != 0xFF:
            raise ValueError(f"marker prefix missing at offset {cursor}")
        code = data[cursor + 1]
        if code in (0xD8, 0xD9) or 0xD0 <= code <= 0xD7:
            cursor += 2
            continue
        declared = big_endian_pair(data, cursor + 2)
        if code in FRAME_MARKERS:
            rows = big_endian_pair(data, cursor + 5)
            columns = big_endian_pair(data, cursor + 7)
            return columns, rows
        if code == SCAN_MARKER:
            break
        cursor += declared + 2
    raise ValueError("no frame header appears before the image scan data")


def check_gate_rules(data, columns, rows):
    """Refuse anything oversized, non-square, or missing its ending."""
    if len(data) > BYTE_CEILING:
        sys.exit(f"artwork weighs {len(data)} bytes; ceiling is {BYTE_CEILING}")
    if columns != REQUIRED_EDGE or rows != REQUIRED_EDGE:
        sys.exit(
            f"artwork measures {columns}x{rows}; "
            f"the gate requires {REQUIRED_EDGE}x{REQUIRED_EDGE}"
        )
    if data[-2:] != CLOSING_BYTES:
        sys.exit("artwork ends early: closing JPEG marker is absent")


def deliver(data):
    """Write the verified bytes directly to the gate's output path.

    The write goes straight to the final filename (never through a
    temporary file) and permissions are relaxed afterwards so the
    grader account can read the result regardless of who ran this.
    """
    os.makedirs(os.path.dirname(DELIVERY_PATH), exist_ok=True)
    with open(DELIVERY_PATH, "wb") as sink:
        sink.write(data)
    os.chmod(DELIVERY_PATH, 0o644)


def run():
    # Order matters here: measure first, judge the measurements
    # second, and only touch the output folder once every rule has
    # passed, so a rejected picture never leaves a stale delivery
    # behind for the grader to pick up by mistake.
    payload = load_artwork()
    columns, rows = measure_frame(payload)
    check_gate_rules(payload, columns, rows)
    print(f"validation passed for Mochi's portrait ({columns}x{rows})")
    deliver(payload)
    print(
        f"delivered {DELIVERY_PATH}: {columns}x{rows} JPEG, "
        f"{len(payload)} bytes, copied without re-encoding"
    )


if __name__ == "__main__":
    run()
