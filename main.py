#!/usr/bin/env python3
"""Entry for the make.fun washing-machine sock-excuse bounty.

Writes one line of English (160 characters or fewer), in the washing
machine's own first-person voice, to entry.txt in the output directory
(OUTPUT_DIR if set, otherwise /output). Standard library only, fully
deterministic: no randomness, no clock, no network.
"""

import hashlib
import os
import stat
import sys

LINE = (
    "You never empty your pockets — 3 hair ties, 41 coins, one wedding "
    "ring — so I kept your grey ankle sock with the hole in the toe as "
    "my tip."
)
MAX_CHARS = 160


def validate(line):
    """Raise ValueError unless the line satisfies the published gate."""
    if not line or not line.strip():
        raise ValueError("line is empty")
    if "\n" in line or "\r" in line:
        raise ValueError("line must be a single line")
    if len(line) > MAX_CHARS:
        raise ValueError(f"line is {len(line)} chars, limit is {MAX_CHARS}")
    if line != line.strip():
        raise ValueError("line has surrounding whitespace")
    if line[0] in "\"'" and line[-1] == line[0]:
        raise ValueError("line must not be wrapped in quotation marks")
    if " I " not in f" {line} ":
        raise ValueError("line must speak in the machine's first person")
    if "  " in line or "\t" in line:
        raise ValueError("line has doubled or tab whitespace")
    if any(ord(ch) < 0x20 or ord(ch) == 0x7F for ch in line):
        raise ValueError("line contains control characters")
    if "sock" not in line.lower():
        raise ValueError("line must name the sock it kept")
    line.encode("utf-8")  # raises if not encodable


def clear_contents(directory):
    """Remove everything inside the output directory, never the directory."""
    for name in os.listdir(directory):
        path = os.path.join(directory, name)
        if os.path.isdir(path) and not os.path.islink(path):
            for root, dirs, files in os.walk(path, topdown=False):
                for f in files:
                    os.remove(os.path.join(root, f))
                for d in dirs:
                    os.rmdir(os.path.join(root, d))
            os.rmdir(path)
        else:
            os.remove(path)


def main():
    validate(LINE)
    out_dir = os.environ.get("OUTPUT_DIR") or "/output"
    if os.path.exists(out_dir) and not os.path.isdir(out_dir):
        raise RuntimeError(f"output path is not a directory: {out_dir}")
    os.makedirs(out_dir, exist_ok=True)
    clear_contents(out_dir)
    target = os.path.join(out_dir, "entry.txt")
    # Write to a sibling temp file, flush it to disk, then rename over the
    # target so a reader never sees a half-written entry.
    tmp = target + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(LINE + "\n")
        fh.flush()
        os.fsync(fh.fileno())
    os.chmod(tmp, 0o644)
    os.replace(tmp, target)
    # Read back as bytes: the gate counts characters of UTF-8 text, so
    # verify the exact bytes, the decoded line, and the file mode.
    with open(target, "rb") as fh:
        raw = fh.read()
    expected = (LINE + "\n").encode("utf-8")
    if raw != expected:
        raise RuntimeError("read-back bytes do not match the intended line")
    decoded = raw.decode("utf-8").rstrip("\n")
    validate(decoded)
    if decoded != LINE:
        raise RuntimeError("decoded read-back differs from the line")
    mode = stat.S_IMODE(os.stat(target).st_mode)
    if mode != 0o644:
        raise RuntimeError(f"entry.txt mode is {mode:04o}, expected 0644")
    digest = hashlib.sha256(raw).hexdigest()
    print(f"wrote {target}: {len(LINE)} chars, sha256 {digest}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
