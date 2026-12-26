"""Look for private work details in everything that git would publish.

    python3 -I scripts/check_no_private_details.py          hide what was matched
    python3 -I scripts/check_no_private_details.py --show   print what was matched

The private names are not in this script. They live in .private-patterns at the
repo root, one regular expression per line, and git ignores that file. Without
it there is nothing to look for, so the script stops with exit code 2.

It reads text files, file names, the parts inside .xlsx, .pbix and .zip files,
and the metadata of images. It also checks the email that git would put on a new
commit, and the names on commits already made.

It CANNOT read words inside a picture. Look at every screenshot yourself.

Exit codes: 0 nothing found, 1 something found or unreadable, 2 cannot run.
"""

import io
import re
import struct
import subprocess
import sys
import zipfile
import zlib
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
PATTERN_FILE = REPO / ".private-patterns"
PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
# Compressed in ways this script cannot open, so it must not call them clean.
UNREADABLE_PARTS = {"DataModel", "DataMashup", "SecurityBindings"}


def git(*args):
    done = subprocess.run(["git", "-C", str(REPO), *args], capture_output=True)
    return done.stdout if done.returncode == 0 else b""


def load_patterns():
    if not PATTERN_FILE.exists():
        print(f"Cannot run: {PATTERN_FILE.name} is missing. Add one pattern per line.")
        raise SystemExit(2)
    lines = PATTERN_FILE.read_text(encoding="utf-8").splitlines()
    patterns = [
        (number, re.compile(line.strip(), re.IGNORECASE))
        for number, line in enumerate(lines, 1)
        if line.strip() and not line.strip().startswith("#")
    ]
    if not patterns:
        print(f"Cannot run: {PATTERN_FILE.name} has no patterns in it.")
        raise SystemExit(2)
    return patterns


def files_to_publish():
    """Every file git tracks or would add. Ignored files are left out."""
    if not git("rev-parse", "--git-dir"):
        print("Cannot run: this folder is not a git repo.")
        raise SystemExit(2)
    listed = git("ls-files", "-z", "--cached", "--others", "--exclude-standard")
    names = sorted({n for n in listed.decode("utf-8").split("\0") if n})
    return [n for n in names if (REPO / n).is_file()]


def png_text(data):
    """Everything in a PNG except the pixels, with packed text unpacked."""
    kept, at = [], len(PNG_MAGIC)
    while at + 8 <= len(data):
        size, kind = struct.unpack(">I4s", data[at : at + 8])
        body = data[at + 8 : at + 8 + size]
        at += size + 12
        if kind == b"IEND":
            kept.append(data[at:])  # anything hidden after the end of the image
            break
        if kind in (b"IDAT", b"fdAT"):
            continue
        kept.append(body)
        if kind in (b"zTXt", b"iTXt", b"iCCP"):
            for start in range(len(body)):
                if body[start : start + 1] == b"\x78":
                    try:
                        kept.append(zlib.decompressobj().decompress(body[start:]))
                        break
                    except zlib.error:
                        continue
    return b"\n".join(kept)


def views(data):
    """The same bytes read in the ways a name could be stored."""
    text = data.decode("utf-8", errors="replace")
    yield text
    if b"\0" in data:  # UTF-16, used inside .pbix files
        yield data.replace(b"\0", b"").decode("utf-8", errors="replace")
    if "<" in text:  # a word split over several XML tags
        cells = re.sub(r"</(?:si|is|c|v|p|row)>", "\n", text)  # keep cells apart
        yield re.sub(r"<[^>]*>", "", cells)


def pieces(name, data):
    """Yield (place, bytes to search, problem) for a file and everything in it."""
    if data.startswith(PNG_MAGIC):
        yield name, png_text(data), None
    elif data.startswith(b"PK") and zipfile.is_zipfile(io.BytesIO(data)):
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            yield f"{name} (zip comment)", z.comment, None
            for item in z.infolist():
                place = f"{name} > {item.filename}"
                yield f"{place} (name)", item.filename.encode() + b"\n" + item.comment, None
                if item.is_dir():
                    continue
                if item.filename in UNREADABLE_PARTS:
                    yield place, b"", "packed in a way this script cannot read"
                    continue
                try:
                    yield from pieces(place, z.read(item))
                except (RuntimeError, NotImplementedError, zipfile.BadZipFile) as error:
                    yield place, b"", f"could not be opened ({error})"
    else:
        yield name, data, None


def main():
    show = "--show" in sys.argv[1:]
    patterns = load_patterns()
    names = files_to_publish()
    found, places, pictures = [], 0, 0

    def search(place, data):
        seen = set()
        for text in views(data):
            for number, pattern in patterns:
                for match in pattern.finditer(text):
                    key = (number, match.group().lower())
                    if key in seen:
                        continue
                    seen.add(key)
                    what = f": {match.group()}" if show else ""
                    found.append(f"{place}  [pattern on line {number}]{what}")

    for name in names:
        search(f"{name} (file name)", name.encode())
        data = (REPO / name).read_bytes()
        pictures += name.lower().endswith((".png", ".jpg", ".jpeg", ".gif", ".webp"))
        for place, piece, problem in pieces(name, data):
            places += 1
            if problem:
                found.append(f"{place}  [{problem}]")
            else:
                search(place, piece)

    search("git author for the next commit", git("var", "GIT_AUTHOR_IDENT"))
    search("git committer for the next commit", git("var", "GIT_COMMITTER_IDENT"))
    if git("rev-parse", "--verify", "-q", "HEAD"):
        search("git history", git("log", "--all", "--format=%an %ae %cn %ce %B"))

    for line in found:
        print("FOUND  " + line)
    print(f"Checked {len(names)} files ({places} parts) against {len(patterns)} patterns.")
    if pictures:
        print(f"{pictures} pictures: only metadata was checked. Look at each one yourself.")
    print(f"FAIL: {len(found)} to fix." if found else "PASS: nothing found.")
    return 1 if found else 0


if __name__ == "__main__":
    raise SystemExit(main())
