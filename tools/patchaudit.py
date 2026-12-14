"""The skill's patchaudit.py, not counting the cartridge's blank 0xFF padding as carried data.

Same command line. The .nds is 64 MiB with about 27 MB of 0xFF after the last file; xdelta writes that as a run
rather than a copy, so the skill's "decode against zeros" count reported 27 MB of "carried" bytes that hold nothing.
Only 512-byte blocks of the build that are entirely 0xFF are dropped from the count; the verbatim-original test and
the size limit are otherwise the skill's own.
"""
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent))
from skill import SCRIPTS  # noqa: E402

sys.path.insert(0, SCRIPTS)
import importlib.util  # noqa: E402

spec = importlib.util.spec_from_file_location("skill_patchaudit", Path(SCRIPTS) / "patchaudit.py")
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)

_carried_xdelta = audit.carried_xdelta


def without_padding(per, built, bs):
    """per (carried bytes per block of the build) with the blocks that are all 0xFF set to 0."""
    blank = b"\xff" * bs
    with open(built, "rb") as f:
        return [0 if f.read(bs) == blank else n for n in per]


def carried_xdelta(exe, orig, patch, built, tmp):
    per, out = _carried_xdelta(exe, orig, patch, built, tmp)
    return without_padding(per, built, audit.block_size(built)[0]), out


audit.carried_xdelta = carried_xdelta

if __name__ == "__main__":
    sys.exit(audit.main())
