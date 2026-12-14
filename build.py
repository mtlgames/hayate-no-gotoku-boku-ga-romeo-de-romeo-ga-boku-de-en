"""Build the phase 5 marker ROM from the verified dump."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.append(str(ROOT / "tools"))
import check_rom  # noqa: E402
import marker  # noqa: E402

SRC = ROOT / "rom/hayate.nds"
OUT = ROOT / "build/hayate_en.nds"


def main():
    check_rom.check()
    OUT.parent.mkdir(exist_ok=True)
    marker.build(SRC, OUT, ROOT / "work/qa/marker")
    print(f"built {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
