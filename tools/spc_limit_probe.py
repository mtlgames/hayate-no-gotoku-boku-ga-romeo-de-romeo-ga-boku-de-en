"""Probe how large AYUM0050.SPC may grow: build the English ROM with the script padded to SIZE bytes (zeros after
its TERM section) and warp to its opening. python -X utf8 tools/spc_limit_probe.py SIZE [SIZE ...]

Each size writes build/probe_<SIZE>.nds and work/qa/spc_probe/<SIZE>/final.png; read the shots: the scene's
first message box means the script loaded, the intermission menu means it did not (docs/re/marker.md).
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import insert  # noqa: E402
import spc  # noqa: E402
from skill import SKILL  # noqa: E402


def main(sizes):
    rewrite = spc.rewrite
    for size in sizes:
        def padded(data, changes, size=size):
            out = rewrite(data, changes)
            return out + bytes(size - len(out)) if len(out) > 94000 else out
        spc.rewrite = padded
        insert.SPC_LIMIT = 1 << 20
        out = ROOT / f"build/probe_{size}.nds"
        insert.build(ROOT / "rom/hayate.nds", out)
        shots = ROOT / f"work/qa/spc_probe/{size}"
        rc = subprocess.run([sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts/emu.py"), str(out), "--out",
                             str(shots), "--sav", "work/saves/cold.dsv", "--script", "tools/debug/warp.lua",
                             "--var", "SCENE='AYUM0050'", "--frames", "680"], cwd=ROOT,
                            capture_output=True, text=True).returncode
        print(size, "emu exit", rc, shots / "final.png")
        out.unlink()
    spc.rewrite = rewrite


if __name__ == "__main__":
    main([int(a) for a in sys.argv[1:]])
