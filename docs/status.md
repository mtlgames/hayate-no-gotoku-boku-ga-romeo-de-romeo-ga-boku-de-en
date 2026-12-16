# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 9. Release: passed (2026-12-15). All phases passed. `python -X utf8 tools/release.py --version 1.0 --force`
  builds, gates and writes `release/hayate_EN_v1.0.zip` (xdelta 2.2 MB + README; `--force` because it overwrites its
  own earlier output). Build: `build/hayate_en.nds`, SHA-1 `e2afa0ef4af44a46aa4f7815daed95e1d29acdb3`. Published
  (2026-12-17): GitHub release `v1.0` on the private repo, asset `hayate_EN_v1.0.zip` (SHA-1
  `a5ab1f1bed74c40609b6c15c84fb4a84364facf1`).
- **Open bugs:** none.

## Waiting on the user

- Not blocking: the patch is tested in DeSmuME only, never on real hardware. The agent playtests ran on the candidate at
  commit 0c15ed9; later changes (playtest fixes, the bamboo card, a few lines, archive packing) were checked by
  cold-boot states, tours and text coverage, not by another full playthrough.
- Repo visibility: the repo stays private by the owner's ruling (D13); make it public only if the owner asks.

## QA on the released build

- Text coverage 32,888/32,888 strings drawn, 0 failing; no Japanese in the drawn-string log.
- 184/184 cold-boot states; 109 EN|JP sheets and 32 story parts with current ok/fixed verdicts (codex).
- Full QA after a build change: `tools/qa_cover.py`, `tools/debug_check.py --rom build/hayate_en.nds`,
  `tools/qa_sheets.py`, `tools/qa_tour.py --only stress`, `--only paired`, then `qa_gate.py init ... --glob "*.png"`.
  Run `qa_cover.py`/`qa_export.py` first: `release.py` reads their logs.
- The two quiz intro cards are random (`rand() & 1`); `tools/force_card.py` forces the bamboo one. Its sheets
  (`work/qa/tour/tour_quiz_card_[bc].png`) are made by hand from a MARI0041 warp plus the maria playtest route.

## How the pieces fit

- `tools/annotate.py` tags every script entry (group, max letters, lines, two-line box `dup`, speaker from the portrait
  code) and exports/imports the tracked English in `text/en/*.tsv` (script/*.json is gitignored). It only fills empty
  lines on import: change existing English with `tools/batches.py fix FILE` (id<TAB>English rows), then
  `annotate.py export`. `{lf}` = second line, `[blank]` = empty line of a two-line box. The font has no em dash.
- `script/keep_jp.txt`: rows deliberately shown in the original text (full-width numbers, garbled sound effects).
- **Kana `data` strings:** ARM9 8A914, 8BA5C, 8B238, 8B254, 8BCD0, 8BCF0, 8BD28 are centring copies (`marker.METRICS`):
  insert.py regenerates them from their translated parent line. Left native: 92F6C–92F7C 下右左上 (comparison data, never
  drawn), dev-only BUTLER:A25 工程終了, WATEREFF:B6 OBJロード.
- **Archive packing (D12):** `tools/nfp.py` keeps unchanged members at their original offsets; `tools/patchaudit.py`
  is the release's audit. A redraw that outgrows its member moves whatever follows: check `release.py`'s carried size.
- Re-rendering graphics: `gfx/title_alt` needs `tools/gfx_title.py --alt` after `gfx.py render`; `gfx/tiger.tsv` is
  rendered by `tools/gfx_tiger.py`. Some committed captions predate the hinted renderer, so a re-render changes them.
- Phase 6 check: `python -X utf8 tools/phase6_check.py` (batches check + story gate + graphics coverage).
