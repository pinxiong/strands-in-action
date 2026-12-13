# Review & release delivery · `deep-dives/strands-stash-context-layer`

Type: **deep-dive** (first of its kind). No UC number, no
`Orchestrating Agents:` prefix, no `--usecase` gate, no UC cadence.
See `../../ARTICLE-TYPES.md` and `../../REVIEW-GATE.md`.

review_space: personal
review_parent_id: WSdrEHYYl12wXeBtcyWUSa
review_link: https://www.workbuddy.cn/space/d/7d0s5M1HYTd2SCoZC8EBOd

Status: **R5 four-perspective release gate closed, final PASS on the current
revision.** All quality gates green, all publish materials prepared and
archived. **Nothing has been published to any channel.** `PIPELINE_STATE.md`
keeps `current_piece: UC14`, `last_published_date: 2026-12-07`,
`stage: published`. Pin's go-ahead is required before any channel is released.

## R5 review gate (added at Pin's 2026-12-13 request)

A deep-dive being a separate article type does not make it exempt from the
review discipline. `ARTICLE-TYPES.md` hard rule #7, `REVIEW-GATE.md`, and
`check_publish_gate.py --type deep-dive --piece-dir …` now make this a
mechanical gate:

- four perspectives re-run in parallel on the final draft — technical expert
  (PASS, 5 low), technical learner (PASS, 6 high + 5 low), aesthetics / English
  style (PASS, 5 low), independent structural alignment (FAIL -> fixed -> PASS,
  2 blocker + 2 high + 5 low);
- 30 findings ruled one by one: 26 adopted, 2 rejected with reasons, 2
  expected pre-release states, 0 blockers left (item 4);
- the gate fails when the synthesis lacks an R5 round, any of the four role
  markers, the disposal ledger, or a PASS aimed at the current revision. An
  older PASS no longer authorises a newer draft.

The two structural blockers matched the two mechanical FAILs of the first
deep-dive gate run: the final PASS still pointed at R3/R4, and the first-screen
repo URL had drifted to line 27 (now back at line 15).

## Cover naming

Covers are named by channel, not by a retired platform:

| File | Size | Role |
|---|---|---|
| `cover.svg` / `cover.png` | 1400x788 | site og:image |
| `cover-bc.svg` / `cover-bc.png` | 1400x788 | Builder Center hero |
| `cover-devto.svg` / `cover-devto.png` | 1200x504 | Dev.to |

`cover-medium.*` is a legacy filename from the retired Medium channel. It
survives on disk only as a gate-compatibility copy, because
`check_publish_gate.py:366/374` still checks those two paths. Pin ruled on
2026-11-18 that the historical name stays, so the gate script was not
changed and no gate was lowered. The legacy files are **not** in this
dossier, are not shown in the review preview, and are not listed below.
`make_review_html.py` now prefers `cover-bc.png` and falls back to
`cover-medium.png` for already-published pieces, with the label
`Builder Center` instead of `Medium / Builder Center`.

`cover-bc.svg/png` are byte-identical to `cover.svg/png`; Builder Center
keeps its own uploaded copy, so both assets are retained and archived.
In R5 the three cover SVGs were edited in lockstep to make the elision in
the stdout panel explicit (`11% of 122 KiB; …]`), then re-rendered and
eyeballed. The preview's cover panel is now a single full-width column,
open by default.

## Channel drafts (R5)

`article.md` is the master English body. `src/sync_channel_drafts.py`
rebuilds the three derived drafts from it while preserving each front matter
and Builder Center's `Originally published on` preamble; `--check` verifies
that no draft drifts. All four drafts share the same 8 H2 sections, the same
numbers and the same clone block.

| Draft | Path |
|---|---|
| Dev.to | `publish/devto.md` |
| Builder Center | `publish/strands-stash.md` |
| Main site (Hugo) | `content/posts/strands-stash.md` in `pinxiong.github.io` |
| Slack copy | `writing-lab/distribution/strands-stash-slack.md` |

## Library dossier (personal space → 我的资料 → Articles)

All items were uploaded with `parent_id=WSdrEHYYl12wXeBtcyWUSa`. R2/R3/R4
nodes from earlier hand-offs are kept as history; the R5 links below are
current for every item that changed. Unchanged items keep their earlier node.

| # | Item | Node |
|---|---|---|
| 1 | Review preview (self-contained HTML, 6 figures + 3 covers inlined, 9 sections) | https://www.workbuddy.cn/space/d/7d0s5M1HYTd2SCoZC8EBOd |
| 2 | English body `article.md` | https://www.workbuddy.cn/space/d/Uw3zg3c8mYdtTK929uUMGe |
| 3 | Chinese framework and chapter logic | https://www.workbuddy.cn/space/d/RS92D6EquBEpJY4wlkcwh4 |
| 4 | Four-perspective review synthesis, R5 final ruling | https://www.workbuddy.cn/space/d/NgulhkhvwuUitJe7SuqB53 |
| 5 | Evidence index (25 files + number reconciliation, unchanged) | https://www.workbuddy.cn/space/d/9pJXr1SbB6lp2IFkYGeZh0 |
| 6 | Figure manifest (F1-F6 + three covers, SVG/PNG paths, eyeball results) | https://www.workbuddy.cn/space/d/DAwYj2WI3xxaiY6Lt1PgwH |
| 7 | `ARTICLE-TYPES.md` (usecase vs deep-dive, hard rule #7) | https://www.workbuddy.cn/space/d/PXwvvICOaHOdW04AoUWNuM |
| 8 | `REVIEW-GATE.md` (reusable deep-dive four-perspective dispatch list) | https://www.workbuddy.cn/space/d/jT6WvegG1AQ43YSGgAg9gP |
| 9 | Private outline `kind: deep-dive` | https://www.workbuddy.cn/space/d/2ylJMI8kACfqZpDf7f86H1 |
| 10 | Cover 1400x788, site og:image (PNG) | https://www.workbuddy.cn/space/d/ItXerSaM3tlQ0aGNkTfP8p |
| 11 | Cover SVG source, site | https://www.workbuddy.cn/space/d/EOpq2xCSn3HpXFyCUA5M9I |
| 12 | Cover 1400x788, Builder Center (PNG) | https://www.workbuddy.cn/space/d/vIbRr9Ji8xHEzRZGBsCAuz |
| 13 | Cover SVG source, Builder Center | https://www.workbuddy.cn/space/d/O8TCkeyv0YR94U1g3sHYdi |
| 14 | Cover Dev.to 1200x504 (PNG) | https://www.workbuddy.cn/space/d/VSgKiWRGRefNZaz74d782W |
| 15 | Cover Dev.to SVG source | https://www.workbuddy.cn/space/d/DGw7pCmgLSe0JasCuN51Hq |
| 16 | Dev.to channel draft | https://www.workbuddy.cn/space/d/TInqnozV2i6SuzfCIpm24J |
| 17 | Builder Center channel draft | https://www.workbuddy.cn/space/d/AaYxRHvF3C6A3U1Tmb5pGS |
| 18 | Main-site Hugo post | https://www.workbuddy.cn/space/d/5z7GgrOZfdLbp8rgeYE0cX |
| 19 | Slack copy (placeholder links, to be back-filled after release) | https://www.workbuddy.cn/space/d/n0dfbpqc7pcbrRbhljAoAT |
| 20 | This delivery index | https://www.workbuddy.cn/space/d/I8X9zxnJ057lhFJ67P9bPf |

The six figures are inlined in item 1; their SVG/PNG source paths are recorded
in item 6. Raw evidence and scripts live in the repository at
`deep-dives/strands-stash-context-layer/evidence/` and `src/`.

## Quality gates at hand-off (R5)

- `final_check.py`: 0 findings on the master and all three derived drafts.
- `shifted_code_blocks()`: `[]`; `sync_channel_drafts.py --check`: 3 OK;
  `build_devto.py --check`: in sync, 0 rewrites; `build_covers.py --check`:
  ALL PASS.
- 6 figures: 2880×1440, `all assets sharp`, individually eyeballed.
- 3 covers: 1400×788 / 1400×788 / 1200×504, individually eyeballed after the
  R5 SVG edit; `cover-bc.svg` viewBox is `0 0 1400 788`.
- Review preview: 2,381 KB, 9 sections, 2,817 words / 12 min, 9 inlined
  images; cover panel single column, open by default, labelled
  `Blog / og:image`, `Dev.to`, `Builder Center`, no `Medium` label.
  Historical-piece fallback to `cover-medium.png` was verified.
- `hugo -D`: exit 0; rendered post has 6 figures, 8 H2 and og:image
  `cover.png`.
- **Deep-dive gate 26/26 PASS** (`check_publish_gate.py strands-stash
  --type deep-dive --piece-dir deep-dives/strands-stash-context-layer`);
  **UC14 regression 21/21 PASS** (unchanged `--usecase 14-six-addresses`
  command); `check_review_delivery.py --readme`: 3 PASS.
- Body length 25,099 chars / 3,665 words, far below the 40,000 cap.
- No gate was lowered, no stage changed, and no UC-series state field moved.

## Release (not executed)

Still to do after Pin's go-ahead: main-site push -> Dev.to POST/PUT +
publish -> Builder Center run/publish -> per-channel HTTP 200 / title /
og:image / 6-figure verification -> back-fill the Slack copy, this index and
the release ledger. No edits to the body within 30 minutes of release.

Today is Sunday 2026-12-13; `strands-publishing-policy.md` says no weekend
release unless there is a timeliness event. Monday 2026-12-14 10:00 is an
allowed slot: the policy lists Monday under "can publish", the 10:15/10:30
early slot was specified by Pin for UC13/UC14, and deep-dives are not bound
by the usecase cadence.

## Open question for Pin

Whether to do a pipeline-wide rename: teach `check_publish_gate.py` to prefer
`cover-bc.*` with a legacy fallback, change `build_covers.py` output names,
and have all future pieces ship `cover-bc.*` while leaving the 14 published
pieces' files untouched. In R4 only this deep-dive was renamed; apart from
the preview label and CSS, shared pipeline scripts were left alone.
