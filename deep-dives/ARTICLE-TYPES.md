# Article types in `strands-in-action`

Two kinds of article live in this repository. They are deliberately separate:
they answer different questions, use different skeletons, obey different gates,
and are numbered independently.

| | **usecase** | **deep-dive** |
|---|---|---|
| Directory | `usecases/NN-slug/` | `deep-dives/<slug>/` |
| Numbering | Sequential `NN` (UC01…UC14), owned by `PIPELINE_STATE.md` → `current_piece` | No number. Slug only. Not registered in `current_piece`. |
| Question it answers | "What did a real run show about this boundary?" | "What is this new thing, and what does its source actually do?" |
| Reader assumed | Has read earlier pieces in the series | Has never heard of the product |
| Order | Findings first → independent experiment runs → summary table → takeaways | What it is → working analogy → reading the source → verifying with real cases → what it means |
| Skeleton gate | `series_skeleton_report()` via `check_publish_gate.py --usecase` | `deep_dive_checks()` via `check_publish_gate.py --type deep-dive --piece-dir …`. UC skeleton rules do not apply, but the four-perspective review gate, clone blocks, indentation and length are all hard-checked. |
| Cadence | Bound by `strands-pipeline.md` §2 (`last_published_date`, every 2–3 days) | Not bound by the series cadence. Publish date is Pin's call. |
| Title | `# Orchestrating Agents: …` (hard-checked at `check_publish_gate.py:127`) | Free-form. Product name first. |
| State | Drives `PIPELINE_STATE.md` machine fields | Does not touch `current_piece`, `last_published_date`, `stage`, or `PLAN.md` version. A0 overview stays on the books. |
| Review delivery | `check_review_delivery.py --usecase …` | `check_review_delivery.py --readme <abs path>` |

## Hard rules that apply to BOTH types

1. The review preview is filed under the personal space's `Articles` folder
   (`parent_id=WSdrEHYYl12wXeBtcyWUSa`) and a clickable node link is pasted into
   the conversation. `publish/README.md` carries `review_link`,
   `review_parent_id`, `review_space`.
2. Every product artifact is archived to that library folder, not just the
   preview: English `article.md`, the Chinese outline / chapter logic, the
   evidence index, the review synthesis, and the figure manifest. "All the
   information" means the whole dossier.
3. Source quotes are verbatim code blocks whose first line is
   `# path:line -- version`, at zero indentation.
4. Measured numbers come from `evidence/`; official blog numbers that were not
   reproduced are named as such or left out.
5. `final_check.py` returns no high-priority findings. Code blocks are not
   shifted. Character count stays under the 40,000 hard ceiling.
6. Pin's explicit approval is required before any channel is published.
7. **Four-perspective review gate (hard, before any release).** A deep-dive is
   not exempt from the review discipline just because it is a separate type.
   After the final draft is on disk, dispatch the three reader agents in
   parallel (AI technical expert, AI technical learner, aesthetics / English
   style), then a fourth independent structural-alignment round against this
   piece's own outline and `ARTICLE-TYPES.md`, not the UC skeleton. Collect
   every finding, adjudicate each one (adopted / rejected with evidence), and
   write the verdict into `review/review-synthesis.md`. See
   `deep-dives/REVIEW-GATE.md` for the reusable dispatch checklist. If the
   draft changes after a PASS (Pin feedback, cover rename, new figures), the
   round is re-run on the latest revision; a PASS on an older revision does
   not count. `check_publish_gate.py --type deep-dive` refuses to pass without
   the four rounds, the disposition ledger and a final PASS on the current
   revision.

## Type marker

The private outline for a deep-dive carries `kind: deep-dive` in its header.
The absence of that marker means usecase.

## First of each type

- usecase: `usecases/01-*` … `14-six-addresses` (published 2026-11-04 → 12-07).
- deep-dive: `deep-dives/strands-stash-context-layer/` (Strands Stash 0.1,
  released 2026-12-01).

## Gate extension (2026-12-13, first deep-dive release)

`check_publish_gate.py` gained `--type deep-dive --piece-dir …`. The UC path is
byte-for-byte unchanged and is re-verified against UC14 on every change. The
deep-dive path runs its own strict chain: article / channel drafts / main-site
post clone blocks, indentation, length, Slack copy, covers, and the
four-perspective review gate above. This was a policy change made by Mia, not
left as a user to-do.

## Cover naming (2026-12-13, pipeline-wide)

The 16:9 Builder Center hero is `cover-bc.svg/png` for both types. The former
`cover-medium.*` name came from the retired Medium channel; the 14 published
usecases keep those files untouched as fallback assets. `check_publish_gate.py`,
`build_covers.py`, `make_review_html.py`, `verify_live_covers.py` and
`aws-builder-center-publish/scripts/publish.py` all resolve `cover-bc.*` first
and fall back to the legacy name. New pieces never create `cover-medium.*`.
