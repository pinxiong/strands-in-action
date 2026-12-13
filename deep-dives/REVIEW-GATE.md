# Deep-dive review gate

Applies to **every** `deep-dives/<slug>/` article. It is the same discipline as
`hands-on-series-pipeline/SKILL.md` §"三视角评审门", adapted to a piece with no
UC number and no `Orchestrating Agents:` skeleton. A deep-dive being a separate
article type does **not** make it exempt from the review discipline.

> Added 2026-12-13 at Pin's request: before publishing, ask whether the three
> readers (a senior technical expert, a technical novice, an aesthetics
> reviewer) apply here; add that capability, let it verify the piece, collect
> its feedback, and only then consider release.

## When

After the final draft is on disk — `article.md`, `publish/devto.md`, the Builder
Center draft, `content/posts/<slug>.md`, Slack copy, six figures and three
covers — and **before** `check_publish_gate.py --type deep-dive` is allowed to
pass. If the draft changes afterwards (Pin feedback, cover rename, new figures,
new channel drafts), re-run the round on the latest revision. A PASS on an older
revision does not count.

## Four rounds, dispatched in parallel

| # | Role | Reads | Judges |
|---|---|---|---|
| 1 | **AI technical expert** (senior) | `article.md`, `/tmp/stash-src`, `evidence/` | Source quotes are verbatim and line-exact; every mechanism claim traces to a `file:line`; measured numbers match `evidence/`; no invented capability; binary / clone / workspace versions stated separately; attribution (which code path produced the number) is correct. |
| 2 | **AI technical learner** (novice) | `article.md` | An engineer who has never heard of the product can follow it; the working analogy earns its place and its limits are stated; H1–H4 and D1–D3 have antecedents; figure captions match the SVG; no unexplained jump or unexplained number; the "what it is" section really introduces the new product. |
| 3 | **Aesthetics / English style** | `review/article-preview.html`, cover PNGs via `ViewImage`, `final_check.py` | Layout and typography; six figures and three covers actually look right and are in a sane order; no Oxford comma or comma splice; no vague or empty claims; connectors carry causality; reading length is justified for a source deep-dive. |
| 4 | **Structural alignment** (independent fourth defense line) | `ARTICLE-TYPES.md`, private outline, Chinese outline, `publish/README.md`, channel drafts | Five-chapter order (what it is → analogy first → source reading → real cases → what it means); analogy placed before the source and mapped back by each source block; independent-type markers (no UC number, no `Orchestrating Agents:` prefix, no `current_piece` drift); review synthesis archived; all dossier items in the library; four copies stay in sync. |

Round 4 aligns against the piece's **own** outline, not UC10/UC11. The UC
fourth defense line compares skeletons; a deep-dive has no UC skeleton, so the
equivalent is fidelity to the declared deep-dive structure and to type
separation.

## Output contract (each agent)

- `PASS` or `FAIL`.
- Findings sorted by severity: blocker / high / low.
- Each finding: what, where (`file:line` or figure name), why it matters, and a
  concrete fix.
- No guessing: cite the file you actually read. If a claim cannot be verified,
  say so instead of asserting it.
- Absolute paths are given in the dispatch prompt; do not invent repository
  paths.

## Adjudication

All findings go into `review/review-synthesis.md`:

1. A round table (R1, R2, …) with each perspective's verdict.
2. A disposition ledger: adopted / rejected counts and unresolved blockers.
3. A per-finding row: finding → adopted or rejected with evidence. A reviewer
   misread is rejected with the source line, never silently "fixed" to reach
   an all-PASS.
4. A final PASS/FAIL on the **latest** revision. Any FAIL blocks release.
5. `present_files` the synthesis and preview to Pin, archive the whole dossier
   to the personal space `Articles` folder
   (`parent_id=WSdrEHYYl12wXeBtcyWUSa`), and paste a clickable node link into
   the conversation.

## Gate

`check_publish_gate.py --type deep-dive --piece-dir deep-dives/<slug>` checks
that `review/review-synthesis.md` exists, contains all four perspectives, a
disposition ledger, per-finding adjudication, and a final PASS recorded for the
current revision. It also checks the English body, channel drafts, main-site
post, clone blocks, indentation, length, Slack copy and covers. The UC checks
are untouched and re-verified against UC14.

Note (2026-12-13): the cover checks in this gate resolve `cover-bc.*` first and
fall back to the legacy `cover-medium.*` for already-published pieces. A round
is re-run on the latest revision if any draft or asset changes after a PASS.
