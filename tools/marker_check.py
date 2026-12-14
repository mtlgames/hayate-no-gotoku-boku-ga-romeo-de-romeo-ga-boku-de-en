"""Cold boots for the marker width gate."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import subprocess
import sys

import numpy as np
from PIL import Image
from latin import GLYPHS
import marker
from skill import SCRIPTS

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "work/qa/marker"
ROM = ROOT / "build/hayate_marker.nds"
TOUR = [
    "PROLOGUE:680", "AYUM0050:680", "history:800", "monologue:900",
    "choices:900:700 -;5 a;195 -", "retro:710", "dance_input:990",
    "bad:1600", "quiz:3650", "voice_entry:890", "locked:900",
    "costume_entry:890", "wardrobe:620", "dress:620", "outfit_price:710",
    "intermission:650", "ZDEBUG:720", "extras:620", "unlock:820", "unlock_voice:820",
    "paid:1300:735 -;5 a;400 -;5 down;80 -;5 a;70 -:50",
    "outfit_warn:1100:850 -;5 t130,125;140 -;5 t130,125;100 -:50",
    "smoke:1026", "ascii:2100",
]


def mask(path, light=False):
    with Image.open(path) as image:
        gray = np.asarray(image.convert("L"))
    return gray > 160 if light else gray < 135


def bitmap(text):
    parts = []
    for char in text:
        bits = np.frombuffer(GLYPHS[char], dtype=np.uint8)
        parts.append(np.unpackbits(bits[:, None], axis=1)[:, 3:])
        parts.append(np.zeros((9, 1), dtype=np.uint8))
    return np.hstack(parts)[:, :-1]


def expect(path, x, y, text, step=12, light=False):
    if path.stat().st_mtime_ns < ROM.stat().st_mtime_ns:
        raise ValueError(f"stale shot: {path}")
    screen = mask(path, light)
    for i in range(0, len(text), 2):
        left = x + i//2*step
        tile = bitmap(text[i:i+2])
        if not np.array_equal(screen[y:y+9, left:left+tile.shape[1]], tile):
            raise ValueError(f"{path}: {text!r} differs at {left},{y}")


# Top-left of the first Latin bitmap in each proof, measured in dual-screen pixels.
# Keys identify the text.tsv data row in hex, independent of relocated byte offsets.
PROOFS = {
    'dialogue': (0x6d84, 61, 335), 'narrator': (0x24f6, 33, 328),
    'monologue': (0x6d93, 13, 263), 'choice': (0x7d44, 28, 259),
    'retro': (0x7d4a, 58, 287), 'ending': (0x7d63, 18, 249),
    'voice': (0x7efb, 31, 280), 'costume': (0x7da5, 60, 261),
    'hint': (0x7df2, 60, 313), 'name': (0x7d70, 73, 361),
    'warning': (0x7d68, 58, 295), 'purchase': (0x7d73, 60, 313),
    'toll': (0x7d69, 126, 295), 'price': (0x7d75, 135, 235),
    'locked': (0x7d71, 97, 280), 'help': (0x7d72, 40, 91),
    'outfit': (0x7d74, 60, 235), 'bonus': (0x7d7e, 36, 231),
    'category': (0x7d77, 34, 261), 'unlock': (0x7d7f, 34, 271),
    'turn': (0x8077, 100, 263)
}


def verify():
    lines = (OUT/'text.tsv').read_text(encoding='utf8').splitlines()[1:]
    rows = [line.split('\t') for line in lines]
    boxes = {}
    for line in (ROOT/'docs/boxes.tsv').read_text(encoding='utf8').splitlines():
        if line and not line.startswith('#'):
            group, wrap, limit, shot, note = line.split('\t')
            boxes[group] = ROOT/shot
            assert int(limit) == marker.WIDTHS[group]
    assert len(rows) == 32888
    assert set(boxes) == {r[1] for r in rows} == set(PROOFS) | {'quiz'}
    for i, (key, group, jp, en) in enumerate(rows):
        assert f'[{i:04X}]' in en, key
        assert en.count(r'\n') == jp.count(r'\n'), key
    for group, (number, x, y) in PROOFS.items():
        key, actual, jp, en = rows[number]
        assert actual == group, key
        for i, line in enumerate(en.split(r'\n')):
            if line:
                expect(boxes[group], x, y+i*{'turn': 32, 'unlock': 20}.get(group, 16),
                       line.lstrip('９'), 14 if group == 'ending' else 12,
                       group in ('retro', 'ending'))
    # The quiz shuffles ten options. Read the five visible IDs from the game.
    quiz = mask(boxes['quiz'])
    pool = {en for key, group, _, en in rows if group == 'quiz' and key.startswith('TOEND:')}
    for y in range(269, 350, 20):
        hits = [s for s in pool if np.array_equal(quiz[y:y+9, 34:69], bitmap(s[:6]))]
        if len(hits) != 1:
            raise ValueError(f"missing quiz marker at y={y}")
        expect(boxes['quiz'], 34, y, hits[0])
        pool.remove(hits[0])
    for name, number, x, y in (
        ('AYUM0050', 0xc2e, 33, 335), ('history', 0x6d84, 61, 287),
        ('history', 0x6d85, 33, 351), ('costume_entry', 0x7da5, 55, 280),
        ('wardrobe', 0x7daf, 60, 261), ('unlock', 0x7d7e, 34, 281),
        ('unlock', 0x7d80, 34, 301),
    ):
        expect(OUT/name/'final.png', x, y, rows[number][3].split(r'\n')[-1])
    expect(boxes['narrator'], 33, 344, rows[0x24f7][3])
    for i in range(0, len(marker.TORTURE), 30):
        expect(OUT/f"page{i//30+1:05}.png", 33, 328, marker.TORTURE[i:i+30])
    print(f"Pixels verified for {len(boxes)} groups and printable ASCII.")


def run(*args):
    subprocess.run([sys.executable, "-X", "utf8", *args], cwd=ROOT, check=True)


def probe(spec):
    scene, frames, *steps = spec.split(':')
    folder = OUT/scene
    opts = ["--script", "tools/debug/warp.lua", "--var", f"SCENE='{scene}'"]
    if steps and steps[0]:
        opts += ["--route-str", steps[0]]
    if len(steps) > 1:
        opts += ["--shot-every", steps[1]]
    if scene == "smoke":
        opts = ["--route", "tools/routes/boot.txt", "--shots", "900"]
    if scene == "ascii":
        folder = OUT
        opts = ["--script", "tools/debug/view.lua", "--var", "HOLD=220", "--debugger"]
    for attempt in range(3):
        try:
            run(Path(SCRIPTS)/"emu.py", ROM, "--out", folder, "--sav", OUT/"cold.dsv",
                "--frames", frames, "--smoke", *opts)
            return
        except subprocess.CalledProcessError as exc:
            if exc.returncode not in (-1, 0xffffffff) or attempt == 2:
                raise


def tour(specs):
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT/"cold.dsv").write_bytes(b"")
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(probe, specs))


if __name__ == "__main__":
    if sys.argv[1:]:
        tour(sys.argv[1:])
    else:
        run("build.py", "--marker")
        tour(TOUR)
        verify()
        run(Path(SCRIPTS)/"boxes.py", OUT/"text.tsv", "docs/boxes.tsv")
