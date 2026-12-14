"""build.py: build/hayate_en.nds from rom/hayate.nds.

Phase 0 stub: checks the dump and copies it unchanged. Phase 3 replaces the copy with unpack + repack (ndsrom.py),
later phases insert the script and graphics."""
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.append(str(ROOT / "tools"))
import check_rom  # noqa: E402

SRC = ROOT / "rom/hayate.nds"
OUT = ROOT / "build/hayate_en.nds"


def main():
    check_rom.check()
    OUT.parent.mkdir(exist_ok=True)
    shutil.copyfile(SRC, OUT)
    print(f"built {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
