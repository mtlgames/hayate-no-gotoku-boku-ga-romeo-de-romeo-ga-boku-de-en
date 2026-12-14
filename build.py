"""Build the English ROM from the verified dump: python -X utf8 build.py [--marker]

Default: text/en and gfx/out into build/hayate_en.nds (tools/insert.py), with build/writes.txt (every write, for
romdiff.py --writes) and build/text_map.tsv. --marker: the phase 5 marker build (tools/marker.py) instead.
"""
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
    if "--marker" in sys.argv[1:]:
        import marker
        marker.build(SRC, OUT, ROOT / "work/qa/marker")
    else:
        import insert
        r = insert.build(SRC, OUT, OUT.parent / "writes.txt", OUT.parent / "text_map.tsv")
        print(f"{r['strings']} strings, {r['pairs']} pairs, {r['scripts']} scripts (largest {r['largest'][0]} "
              f"{r['largest'][1]} bytes), {r['images']} images in {len(r['archives'])} archives")
    print(f"built {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
