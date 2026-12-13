#!/usr/bin/env python3
"""Re-sync the three channel drafts from `article.md` after a revision.

A deep-dive's English body has four copies: `article.md` (master),
`publish/devto.md`, `publish/<slug>.md` (Builder Center) and the main-site
Hugo post. Editing only the master silently drifts the other three, which is
exactly what the structural-alignment review checks. Run this after EVERY
body edit, then re-run `build_devto.py --check` and regenerate the preview.

Usage:
    python3 src/sync_channel_drafts.py            # rewrite all three in place
    python3 src/sync_channel_drafts.py --check   # report drift, exit 1 if any
"""
from __future__ import annotations

import argparse
import importlib.util
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SITE = Path("/Users/pinxiong/Documents/Important/pinxiong.github.io")
SLUG = "strands-stash"
TOOLS = Path("/Users/pinxiong/.workbuddy/skills/hands-on-series-pipeline/assets/tools")

spec = importlib.util.spec_from_file_location("bd", TOOLS / "build_devto.py")
bd = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bd)

# Builder Center is a reprint, so it carries one extra provenance line that
# the master does not have. Preserve it when regenerating the body.
BC_PREAMBLE = (
    "> Originally published on [xiongpin.dev]"
    "(https://xiongpin.dev/posts/strands-stash/).\n\n"
)

# (label, path, devto-style absolute image URLs?, channel-specific preamble)
TARGETS = (
    ("devto", REPO / "publish" / "devto.md", True, ""),
    ("bc", REPO / "publish" / f"{SLUG}.md", False, BC_PREAMBLE),
    ("site", SITE / "content" / "posts" / f"{SLUG}.md", False, ""),
)


def split_fm(text: str) -> str:
    """Keep each draft's own front matter; only the body is regenerated."""
    if not text.startswith("---\n"):
        raise ValueError("draft has no front matter")
    _, fm, _ = text.split("---\n", 2)
    return fm


def master_body() -> str:
    art = (REPO / "article.md").read_text(encoding="utf-8")
    return bd.unwrap(bd._drop_h1(art)).lstrip("\n")


def expected(fm: str, body: str, absolute: bool, preamble: str = "") -> str:
    out = "---\n" + fm + "---\n\n" + preamble + body
    if absolute:
        out = bd.absolutize_image_urls(out)
    return out.rstrip("\n") + "\n"


def h2s(text: str) -> list[str]:
    return sorted(l for l in text.splitlines() if l.startswith("## "))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="report drift only")
    args = ap.parse_args()

    body = master_body()
    master_h2 = h2s((REPO / "article.md").read_text(encoding="utf-8"))
    drift: list[str] = []

    for name, path, absolute, preamble in TARGETS:
        got = path.read_text(encoding="utf-8")
        want = expected(split_fm(got), body, absolute, preamble)
        if got == want:
            print(f"  [OK]    {name:5s} {path.name}")
        elif args.check:
            drift.append(name)
            print(f"  [DRIFT] {name:5s} {path.name}")
        else:
            print(f"  [DRIFT] {name:5s} {path.name}")
            path.write_text(want, encoding="utf-8")
            if path.read_text(encoding="utf-8") == want:
                print("          -> rewritten from article.md, now in sync")
            else:
                drift.append(name)
                print("          -> rewrite did not converge")
        if h2s(path.read_text(encoding="utf-8")) != master_h2:
            drift.append(f"{name}:h2")
            print(f"  [FAIL]  {name}: H2 sections differ from master")

    if drift:
        print(f"\n{len(drift)} drift item(s): {', '.join(drift)}")
        return 1
    print("\nAll channel drafts in sync with article.md.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
