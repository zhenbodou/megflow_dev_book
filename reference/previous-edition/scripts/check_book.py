#!/usr/bin/env python3
"""Validate the book's navigation, files, chapters, and coverage matrix.

This script checks meaningful invariants, not prose quality:
- every SUMMARY link resolves to a real file;
- every chapter file is reachable from SUMMARY;
- chapters are non-trivial and contain an evidence/source marker;
- code fences are balanced;
- relative Markdown links resolve;
- no author-machine absolute paths appear in src/;
- coverage-matrix.json lists every required reference and existing chapters.
"""

from __future__ import annotations

import json
import re
import sys
from urllib.parse import unquote, urlsplit
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
SUMMARY = SRC / "SUMMARY.md"

LINK_RE = re.compile(r"\[[^\]]+\]\(([^)]+)\)")
SUMMARY_LINK_RE = re.compile(r"^\s*[-*]\s+\[[^\]]+\]\(([^)]+)\)\s*$", re.MULTILINE)
FORBIDDEN_PATHS = ("/data/", "/home/", "/Users/")
MIN_CHARS = 700


def fail(errors: list[str], message: str) -> None:
    errors.append(message)


def check_summary(errors: list[str]) -> set[Path]:
    if not SUMMARY.exists():
        fail(errors, "src/SUMMARY.md is missing")
        return set()
    text = SUMMARY.read_text(encoding="utf-8")
    links = SUMMARY_LINK_RE.findall(text)
    if not links:
        fail(errors, "SUMMARY.md contains no chapter links")
        return set()
    seen: set[Path] = set()
    for link in links:
        if link.startswith(("http://", "https://")):
            fail(errors, f"SUMMARY must not link externally: {link}")
            continue
        target = (SRC / link).resolve()
        if not target.exists():
            fail(errors, f"SUMMARY link does not exist: {link}")
            continue
        if target in seen:
            fail(errors, f"SUMMARY link is duplicated: {link}")
        seen.add(target)
    return seen


def check_chapters(errors: list[str], summary_targets: set[Path]) -> None:
    chapter_files = sorted((SRC / "chapters").rglob("*.md"))
    if not chapter_files:
        fail(errors, "no chapter files found")
    for path in chapter_files:
        rel = path.relative_to(SRC)
        if path.resolve() not in summary_targets:
            fail(errors, f"chapter is not reachable from SUMMARY: {rel}")
        text = path.read_text(encoding="utf-8")
        if len(text.strip()) < MIN_CHARS:
            fail(errors, f"chapter looks empty/too short: {rel} ({len(text)} chars)")
        if not re.search(r"源码|证据|文档记录|source-ref", text):
            fail(errors, f"chapter has no source/evidence marker: {rel}")
        if text.count("```") % 2 != 0:
            fail(errors, f"unbalanced code fences: {rel}")
        for forbidden in FORBIDDEN_PATHS:
            if forbidden in text:
                fail(errors, f"author-machine absolute path {forbidden!r} in {rel}")


def check_relative_links(errors: list[str]) -> None:
    for path in sorted(SRC.rglob("*.md")):
        text = path.read_text(encoding="utf-8")
        # Links in illustrative code are not document navigation.
        prose = re.sub(r"```[^\n]*\n.*?```", "", text, flags=re.S)
        for link in LINK_RE.findall(prose):
            url = urlsplit(link.strip("<>"))
            if url.scheme or url.netloc or not url.path:
                continue
            target = (path.parent / unquote(url.path)).resolve()
            if not target.exists():
                fail(errors, f"broken relative link in {path.relative_to(SRC)}: {link}")
        for included in re.findall(r"\{\{#include\s+([^}]+)\}\}", text):
            # This book uses whole-file includes, with no optional line ranges.
            if not (path.parent / included.strip()).is_file():
                fail(errors, f"missing include in {path.relative_to(SRC)}: {included}")



def check_assets(errors: list[str]) -> None:
    assets = list((SRC / "assets").rglob("*"))
    if not any(p.is_file() for p in assets):
        fail(errors, "src/assets contains no files")


def check_coverage(errors: list[str]) -> None:
    path = ROOT / "meta" / "coverage-matrix.json"
    if not path.exists():
        fail(errors, "meta/coverage-matrix.json is missing")
        return
    data = json.loads(path.read_text(encoding="utf-8"))
    refs = data.get("references", [])
    required_files = {
        "algorithm-warehouse-maintenance.md",
        "ax650n-nchw-postprocess.md",
        "bw10-platform-adaptation.md",
        "custom-atlas-warehouse.md",
        "glider-monitor-image-testing.md",
        "inference-artifact-dumping.md",
        "mc-embedded-model-lifecycle.md",
        "model-outputs-thresholds-and-video-sizing.md",
        "project-map.md",
        "runtime-debugging.md",
        "warehouse-delivery.md",
        "architecture.md",
        "pipeline-graph.md",
        "nodes-and-filters.md",
        "model-and-events.md",
        "build-and-run.md",
        "embedded-and-performance.md",
    }
    identities = [(r.get("source"), r.get("file")) for r in refs]
    if len(set(identities)) != len(identities):
        fail(errors, "duplicate coverage identity (source, file)")
    if ("claude-skill", "runtime-debugging.md") not in identities:
        fail(errors, "missing distinct claude runtime-debugging.md source entry")
    listed = {Path(r["file"]).name for r in refs}
    missing = required_files - listed
    if missing:
        fail(errors, "coverage matrix misses references: " + ", ".join(sorted(missing)))
    for ref in refs:
        if ref.get("status") not in {"covered", "gap"}:
            fail(errors, f"coverage entry has invalid status: {ref}")
        if not ref.get("chapters"):
            fail(errors, f"reference has no chapter mapping: {ref.get('file')}")
        if ref.get("status") == "gap" and not ref.get("gap_reason"):
            fail(errors, f"gap has no reason: {ref.get('file')}")
        for chapter in ref.get("chapters", []):
            target = (SRC / chapter).resolve()
            if not target.exists():
                fail(errors, f"coverage entry points to missing chapter: {chapter}")
    topics = data.get("required_topics", [])
    if not topics:
        fail(errors, "coverage matrix has no required_topics")
    for topic in topics:
        for chapter in topic.get("chapters", []):
            if not (SRC / chapter).resolve().exists():
                fail(errors, f"required topic points to missing chapter: {chapter}")


def check_answers(errors):
    data_path = ROOT / "meta" / "exercise-solutions.json"
    if not data_path.exists():
        fail(errors, "missing exercise-solutions.json"); return
    solutions = json.loads(data_path.read_text(encoding="utf-8"))
    for path in sorted((SRC / "chapters").rglob("*.md")):
        text = path.read_text(encoding="utf-8")
        if "## 练习" not in text: continue
        chapter = re.match(r"(\d+)", path.name).group(1).lstrip("0")
        section = text.split("## 练习", 1)[1].split("\n## ", 1)[0]
        for number in re.findall(r"^(\d+)\. ", section, re.M):
            key = f"{chapter}.{number}"
            if len(solutions.get(key, {}).get("answer", "")) < 25:
                fail(errors, f"missing substantive answer {key}")
    appendix = (SRC / "appendix" / "exercise-solutions.md").read_text(encoding="utf-8")
    for key, entry in solutions.items():
        if entry["answer"] not in appendix:
            fail(errors, f"answer source/rendered prose drift: {key}")


def main() -> int:
    errors: list[str] = []
    summary_targets = check_summary(errors)
    check_chapters(errors, summary_targets)
    check_relative_links(errors)
    check_assets(errors)
    check_coverage(errors)
    check_answers(errors)

    if errors:
        print("BOOK CHECK FAILED")
        for error in errors:
            print(" -", error)
        return 1
    chapters = len(list((SRC / "chapters").rglob("*.md")))
    print(f"BOOK CHECK OK: {chapters} chapters, {len(summary_targets)} SUMMARY targets, coverage matrix valid")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
