# Review & release delivery · `deep-dives/strands-stash-context-layer`

Type: **deep-dive** (first of its kind). No UC number, no
`Orchestrating Agents:` prefix, no `--usecase` gate, no UC cadence.
See `../../ARTICLE-TYPES.md` and `../../REVIEW-GATE.md`.

review_space: personal
review_parent_id: WSdrEHYYl12wXeBtcyWUSa
review_link: https://www.workbuddy.cn/space/d/7d0s5M1HYTd2SCoZC8EBOd

Status: **R5 four-perspective release gate closed, final PASS on the current
revision; released 2026-12-13 to the main site, Dev.to and Builder Center.**
All quality gates green, all publish materials archived, all live links
verified. `PIPELINE_STATE.md` keeps `current_piece: UC14`,
`last_published_date: 2026-12-07`, `stage: published` — a deep-dive does not
move any UC-series state field.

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

**Pipeline-wide rename completed 2026-12-13 (Pin's go-ahead).** The 16:9 BC
hero was once called `cover-medium.*` after the retired Medium channel.
`check_publish_gate.py` now resolves `cover-bc.*` first with a legacy
`cover-medium.*` fallback for the 14 already-published pieces;
`build_covers.py` generates and checks `cover-bc.*`, `make_review_html.py`
prefers `cover-bc.png`, `verify_live_covers.py` reports the new BC hero source,
and `aws-builder-center-publish/scripts/publish.py` probes `cover-bc.png`
before the legacy name. No gate was lowered and no historical asset was
deleted or renamed. This deep-dive's own `cover-medium.*` compatibility
copy was removed once the gate no longer depended on it.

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

## Release (executed 2026-12-13)

Pin chose to publish immediately under the timeliness-event exception (a
first source-level reading of a brand-new AWS product), overriding the usual
"no weekend" rule. Order: main-site push -> Dev.to POST -> Builder Center
run/publish -> per-channel verification -> back-fill. No edits to the body
within 30 minutes of release.

| Channel | Live URL | Verification |
|---|---|---|
| Main site (canonical) | https://xiongpin.dev/posts/strands-stash/ | HTTP 200, title correct, og:image `cover.png`, 6 figures |
| Dev.to | https://dev.to/pinxiongcn/inside-strands-stash-a-source-level-reading-of-awss-newest-context-layer-3b8e | POST 201 / id `5251512`, `me/published` count 1, HTTP 200, canonical back to main site, og:image `cover-devto.png?v=1`, 6 body images HTTP 200 |
| Builder Center | https://builder.aws.com/content/3NOrQYIAIkcNTfSHIJGpgthiLZt/inside-strands-stash-a-source-level-reading-of-awss-newest-context-layer | HTTP 200, title correct, og:image hero `3NOs4Flau7coCPGY7OeePjKR4Jj/cove.webp`, 6 body images + cover in Preview |

`verify_live_covers.py` -> **ALL AUTOMATED CHANNELS PASS** (SITE 1400×788 /
DEVTO 1200×504 / BC 1400×788, all dark-blue gradient). Medium is `MANUAL` and
ignored under the 2026-11-18 permanent policy.

### D+0 ledger (deep-dive, does not touch the UC-series PIPELINE_STATE)

- Title: `Inside Strands Stash: A Source-Level Reading of AWS's Newest Context Layer`
- Channels: Dev.to + Builder Center (main site is canonical, not a distribution channel)
- Release time: 2026-12-13 10:40 GMT+8 = 02:40 UTC (main site push 10:25, Dev.to POST 10:27, BC publish 10:40; live verification 10:41)
- Body: 25,099 chars / 3,665 words; 15 fenced blocks (14 quoted source/evidence blocks + 1 clone block); 6 figures; 25 evidence files
- Gate: `check_publish_gate.py --type deep-dive` 26/26 PASS; UC14 regression 21/21 PASS; `check_review_delivery.py --readme` 3 PASS; `final_check.py` ×4 0 findings; `hugo -D` exit 0
- Back-fill: Slack A/B/C (3 + 3 links), this index, BC `state.json`, Chinese framework, private outline, review synthesis

### Two platform realities encountered during release (recorded, not defects)

- Builder Center's tag vocabulary has no `strands` or `context`; only `ai`
  and `agents` were applied. This matches UC14's BC draft, which deliberately
  ships `tags: ["ai", "agents"]`.
- `publish.py run` stopped at the known `cover` false-failure (§11/§16:
  async asset save, assetId unchanged). Per the troubleshooting playbook we
  reopened the editor, read `COVER_SAVED_JS` (`saved: true`, deep-blue
  1400×788 `cove.webp`), then rewrote body + preview + publish in one session
  (§15). `step_publish` did not print "You're live" (§19), so success was
  established by the live URL HTTP 200 + title + og:image + cover check.

## Pipeline-wide rename (closed 2026-12-13)

Pin approved the pipeline-wide rename. `check_publish_gate.py` now prefers
`cover-bc.*` with a legacy fallback; `build_covers.py` generates and checks
the new names; `make_review_html.py`, `verify_live_covers.py` and
`aws-builder-center-publish/scripts/publish.py` resolve the same order.
Future pieces ship `cover-bc.*`; the 14 published pieces keep their
`cover-medium.*` files untouched as fallback assets. Regression after the
change: `build_covers.py --check` ALL PASS (10 slugs, legacy fallback marked),
deep-dive gate 26/26, UC14 gate 21/21, `verify_live_covers.py` ALL AUTOMATED
CHANNELS PASS. This deep-dive's `cover-medium.*` compatibility copy was
deleted (the gate no longer needs it) and the deletion committed.
