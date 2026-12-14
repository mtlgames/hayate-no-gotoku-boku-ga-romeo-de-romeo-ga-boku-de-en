"""Display SPC literals and ARM9 strings by original id through the game's MesHit."""
import argparse
from pathlib import Path
import subprocess
import sys

from ndspy import rom

import nfp
import recon
import spc
from skill import SCRIPTS

ROOT = Path(__file__).resolve().parents[1]
ORIGINAL = ROOT / "rom/hayate.nds"


def scripts(cart):
    return {m.name[:-4]: spc.parse(m.unpack()) for m in nfp.members(cart.getFileByName("SPC.NFP"))
            if m.name.endswith(".SPC")}


def by_call(script):
    """The literals grouped by the call that follows them, [(pos, bytes)] per call, plus the trailing ones."""
    groups, cur = [], []
    for pos in sorted(script.calls | script.strings):
        if pos in script.strings:
            cur.append((pos, script.strings[pos]))
        else:
            groups.append(cur)
            cur = []
    return groups + [cur]


def catalog(path):
    source = rom.NintendoDSRom.fromFile(str(ORIGINAL))
    current = source if path.resolve() == ORIGINAL else rom.NintendoDSRom.fromFile(str(path))
    original = scripts(source)
    actual = original if current is source else scripts(current)
    for name, script in original.items():
        for olds, news in zip(by_call(script), by_call(actual[name]), strict=True):
            if len(news) == len(olds) + 1 == 2:     # the build gave a one-line box a second line: show both
                news = [news[0][0], news[0][1] + b"\n" + news[1][1]]
                yield f"{name}:{olds[0][0]:X}", news[1]
                continue
            for (pos, _), (_, data) in zip(olds, news, strict=True):
                yield f"{name}:{pos:X}", data
    for field, pos, _ in recon.arm_strings(bytes(source.arm9)):
        off = spc.u32(current.arm9, field) - 0x02000000
        if not 0 <= off < len(current.arm9):
            raise ValueError(f"ARM9 pointer at {field:X} out of range")
        yield f"ARM9:{pos:X}", bytes(current.arm9[off:current.arm9.index(0, off)])


def view(path, out, ids, hold):
    rows = {key: (number, data) for number, (key, data) in enumerate(catalog(path), 1)}
    out.mkdir(exist_ok=True, parents=True)
    queue = out / "queue.tsv"
    with queue.open("w", encoding="ascii") as f:
        for key in ids:
            if key not in rows:
                raise ValueError(f"Unknown id {key} (use --list)")
            number, data = rows[key]
            print(key, f"{number:X}", data.hex(), sep="\t", file=f)
    blank = out / "cold.dsv"
    blank.write_bytes(b"")
    subprocess.run([sys.executable, "-X", "utf8", str(Path(SCRIPTS) / "emu.py"), str(path),
                    "--sav", str(blank),
                    "--out", str(out), "--frames", str(600 + (hold+200)*len(ids)),
                    "--script", "tools/debug/view.lua", "--debugger", "--smoke",
                    "--var", f"HOLD={hold}"], check=True)
    lines = (out / "log.txt").read_text(encoding="utf8").splitlines()
    if [line.split()[1] for line in lines if line.startswith("VIEW ")] != ids:
        raise RuntimeError("Viewer did not finish every page")
    if [line for line in lines if line.startswith("TEXT ")] != [f"TEXT {rows[k][0]:X}" for k in ids]:
        raise RuntimeError("Game did not read every injected string")
    for i in range(1, len(ids)+1):
        if not (out / f"page{i:05}.png").is_file():
            raise RuntimeError(f"Missing viewer shot {i}")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("ids", nargs="*", help="e.g. DEMO:DA NAGI00082:49FB ARM9:8BD10")
    ap.add_argument("--rom", type=Path, default=ORIGINAL)
    ap.add_argument("--out", type=Path, default=ROOT / "work/qa/view")
    ap.add_argument("--hold", type=int, default=180)
    ap.add_argument("--list", action="store_true", help="list ids, coverage numbers and bytes")
    a = ap.parse_args()
    if a.list:
        for i, (key, data) in enumerate(catalog(a.rom), 1):
            print(key, f"{i:X}", data.hex(), sep="\t")
    elif not a.ids or a.hold < 1:
        ap.error("supply one or more ids and a positive hold")
    else:
        view(a.rom, a.out, [key.upper() for key in a.ids], a.hold)


if __name__ == "__main__":
    main()
