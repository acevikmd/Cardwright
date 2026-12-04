"""Command line: ``cw <command>`` (or ``python scripts/cw.py <command>``).

Commands
  extract   course file -> page-numbered Markdown (and chunk plan for big files)
  ids       give new notes a stable random GUID (never changes existing ones)
  lint      mechanical card-quality checks
  sources   check that every card's quote really is in the source file
  dupes     find near-duplicate cards (within the file and against other decks)
  check     lint + sources + dupes in one go
  questions questions only (answers hidden), for the blind check
  build     cards.json -> .apkg (needs genanki)
  export    cards.json -> TSV/CSV for Anki's text importer (no dependencies)
  inspect   existing .apkg/.colpkg -> cards.json (needs anki)
  simulate  test-import a package into a copy of a deck (needs anki)

Exit status: 0 = fine, 1 = errors found, 2 = could not run.
"""

from __future__ import annotations

import argparse
import json
import os
import sys

from . import __version__
from .cardsfile import CardsFileError, assign_guids, load, save


def _print_findings(items, as_json: bool, title: str) -> tuple[int, int]:
    errors = sum(1 for i in items if i.severity == "error")
    warnings = sum(1 for i in items if i.severity == "warning")
    if not as_json:
        shown = [i for i in items if i.severity != "ok"]
        print("== %s: %d error(s), %d warning(s)" % (title, errors, warnings))
        for i in shown:
            print("  " + str(i))
    return errors, warnings


def _profile(args, cards_path=None):
    from .profile import load_profile

    return load_profile(getattr(args, "profile", None), search_from=cards_path)


def cmd_extract(args) -> int:
    from .sources import extract, parse_pages, plan_chunks, to_markdown

    units = extract(args.file)
    if args.plan:
        total = sum(len(u.text) + len(u.notes) for u in units)
        empty = [u.number for u in units if not u.text.strip()]
        print("%s: %d units, %d characters" % (args.file, len(units), total))
        if empty:
            print("units without text (image-only? look at them): %s" % empty)
        for first, last, size in plan_chunks(units, args.max_chars):
            print("  chunk: --pages %d-%d  (%d chars)" % (first, last, size))
        return 0
    md = to_markdown(args.file, units, parse_pages(args.pages))
    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            fh.write(md)
        print("wrote %s" % args.out)
    else:
        sys.stdout.write(md)
    return 0


def cmd_ids(args) -> int:
    added = assign_guids(args.cards)
    print("%d new GUID(s) assigned" % added)
    return 0


def cmd_lint(args) -> int:
    from .lint import lint

    cards = load(args.cards)
    findings = lint(cards, _profile(args, args.cards))
    if args.json:
        print(json.dumps([f.as_dict() for f in findings], ensure_ascii=False, indent=2))
    errors, _ = _print_findings(findings, args.json, "lint")
    return 1 if errors else 0


def cmd_sources(args) -> int:
    from .sources import check_sources

    cards = load(args.cards)
    profile = _profile(args, args.cards)
    results = check_sources(cards, args.sources_dir)
    if not (args.require or profile.require_sources):
        results = [r for r in results if r.status != "no-source"]
    if args.json:
        print(json.dumps([r.as_dict() for r in results], ensure_ascii=False, indent=2))
    ok = sum(1 for r in results if r.status == "ok")
    errors, _ = _print_findings(results, args.json, "sources (%d verified)" % ok)
    return 1 if errors else 0


def _existing_entries(paths):
    from .dupes import Entry, entries_from_cards

    out = []
    for p in paths:
        if os.path.isdir(p):
            for root, _, files in os.walk(p):
                for f in files:
                    if f.endswith(".json"):
                        out += _existing_entries([os.path.join(root, f)])
            continue
        if p.lower().endswith((".apkg", ".colpkg")):
            from .ankilib import inspect

            data = inspect(p)
            tmp = data["notes"]
            for n in tmp:
                q = n.get("front") or n.get("text", "")
                a = n.get("back") or n.get("extra", "")
                out.append(Entry(os.path.basename(p), "guid " + n["guid"], q, a, n["guid"]))
            for n in data["foreign"]:
                out.append(Entry(os.path.basename(p), "guid " + n["guid"], n["front"], n["back"], n["guid"]))
            continue
        try:
            out += entries_from_cards(load(p), os.path.basename(p))
        except CardsFileError:
            continue  # not a cards file
    return out


def cmd_dupes(args) -> int:
    from .dupes import entries_from_cards, find

    cards = load(args.cards)
    new = entries_from_cards(cards, os.path.basename(args.cards))
    against = [p for p in (args.against or []) if os.path.abspath(p) != os.path.abspath(args.cards)]
    existing = [e for e in _existing_entries(against)
                if not (e.origin == os.path.basename(args.cards))]
    pairs = find(new, existing, args.threshold)
    if args.json:
        print(json.dumps([p.as_dict() for p in pairs], ensure_ascii=False, indent=2))
    else:
        print("== dupes: %d possible duplicate pair(s)" % len(pairs))
        for p in pairs:
            print("  " + str(p).replace("\n", "\n  "))
    return 0


def cmd_check(args) -> int:
    from .dupes import entries_from_cards, find
    from .lint import lint
    from .sources import check_sources

    cards = load(args.cards)
    profile = _profile(args, args.cards)
    status = 0
    e, _ = _print_findings(lint(cards, profile), False, "lint")
    status |= bool(e)
    results = check_sources(cards, args.sources_dir)
    if not profile.require_sources:
        results = [r for r in results if r.status != "no-source"]
    ok = sum(1 for r in results if r.status == "ok")
    e, _ = _print_findings(results, False, "sources (%d verified)" % ok)
    status |= bool(e)
    existing = _existing_entries([p for p in (args.against or []) if os.path.abspath(p) != os.path.abspath(args.cards)])
    pairs = find(entries_from_cards(cards, os.path.basename(args.cards)), existing)
    print("== dupes: %d possible duplicate pair(s)" % len(pairs))
    for p in pairs:
        print("  " + str(p).replace("\n", "\n  "))
    return 1 if status else 0


def cmd_questions(args) -> int:
    """Write the questions without answers, so a blind reviewer cannot see them."""
    from .textutil import CLOZE_RE, strip_html

    cards = load(args.cards)
    lines = ["# Questions for the blind check", "",
             "Answer each question from the material only. For each one give: your answer, "
             "the page/slide it comes from, and whether the question alone gives the answer away.", ""]
    for n in cards.notes:
        if n.delete:
            continue
        if n.type == "basic":
            q = strip_html(n.front)
        else:
            q = strip_html(CLOZE_RE.sub("[...]", n.text))
        lines.append("%d. %s" % (n.index + 1, q))
    text = "\n".join(lines) + "\n"
    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            fh.write(text)
        print("wrote %s (answers are not in this file)" % args.out)
    else:
        print(text, end="")
    return 0


def cmd_build(args) -> int:
    from .apkg import build
    from .lint import lint

    cards = load(args.cards)
    profile = _profile(args, args.cards)
    errors = [f for f in lint(cards, profile) if f.severity == "error"]
    if errors and not args.force:
        for f in errors:
            print("  " + str(f))
        print("not built: fix the errors above (or pass --force)")
        return 1
    out = args.out or os.path.splitext(args.cards)[0] + ".apkg"
    stats = build(cards, out, profile)
    print("built %s: %d notes (%d marked for deletion), %d deck(s), %d media file(s)"
          % (out, stats["notes"], stats["deleted"], len(stats["decks"]), stats["media"]))
    for d in stats["decks"]:
        print("  deck: " + d)
    return 0


def cmd_export(args) -> int:
    from .export import export_text

    cards = load(args.cards)
    sep = {"tsv": "\t", "csv": ","}[args.format]
    out = args.out or os.path.splitext(args.cards)[0] + "." + args.format
    n = export_text(cards, out, sep, _profile(args, args.cards))
    print("wrote %s (%d notes)" % (out, n))
    return 0


def cmd_inspect(args) -> int:
    from .ankilib import inspect

    data = inspect(args.package)
    if args.out:
        save(args.out, data)
        print("wrote %s: %d Cardwright note(s), %d other note(s) listed under 'foreign'"
              % (args.out, len(data["notes"]), len(data["foreign"])))
    else:
        print(json.dumps(data, ensure_ascii=False, indent=2))
    return 0


def cmd_simulate(args) -> int:
    from .ankilib import simulate

    report = simulate(args.package, args.base)
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print("== simulate: import %s into %s" % (args.package, args.base or "an empty collection"))
        for key in ("notes_before", "notes_after", "new", "updated", "duplicate", "conflicting",
                    "first_field_match", "not_updated", "revlog_before", "revlog_after", "scheduling_changed", "empty_cards"):
            print("  %-18s %s" % (key, report[key]))
        print("  result: " + ("OK" if report["ok"] else "PROBLEMS: " + "; ".join(report["problems"])))
    return 0 if report["ok"] else 1


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="cw", description="Cardwright tools for source-faithful Anki cards.")
    p.add_argument("--version", action="version", version="cardwright " + __version__)
    sub = p.add_subparsers(dest="command", required=True)

    def cards_cmd(name, func, help_):
        sp = sub.add_parser(name, help=help_)
        sp.add_argument("cards", help="path to cards.json")
        sp.add_argument("--profile", help="profile file (default: cardwright.profile.md next to cards.json)")
        sp.set_defaults(func=func)
        return sp

    sp = sub.add_parser("extract", help="course file -> page-numbered Markdown")
    sp.add_argument("file")
    sp.add_argument("--out", help="write to this file instead of stdout")
    sp.add_argument("--pages", help="only these units, e.g. 1-10,14")
    sp.add_argument("--plan", action="store_true", help="show size per chunk instead of the text")
    sp.add_argument("--max-chars", type=int, default=40000, help="chunk size for --plan")
    sp.set_defaults(func=cmd_extract)

    cards_cmd("ids", cmd_ids, "assign GUIDs to new notes")
    sp = cards_cmd("lint", cmd_lint, "mechanical quality checks")
    sp.add_argument("--json", action="store_true")
    sp = cards_cmd("sources", cmd_sources, "verify source quotes")
    sp.add_argument("--sources-dir", help="folder with the source files (default: next to cards.json)")
    sp.add_argument("--require", action="store_true", help="report notes without a source")
    sp.add_argument("--json", action="store_true")
    sp = cards_cmd("dupes", cmd_dupes, "find near-duplicate cards")
    sp.add_argument("--against", nargs="*", help="other cards.json files, folders, or .apkg packages")
    sp.add_argument("--threshold", type=float, default=0.85)
    sp.add_argument("--json", action="store_true")
    sp = cards_cmd("check", cmd_check, "lint + sources + dupes")
    sp.add_argument("--sources-dir")
    sp.add_argument("--against", nargs="*")
    sp = cards_cmd("questions", cmd_questions, "questions without answers, for the blind check")
    sp.add_argument("--out")
    sp = cards_cmd("build", cmd_build, "build an .apkg")
    sp.add_argument("--out")
    sp.add_argument("--force", action="store_true", help="build even if lint finds errors")
    sp = cards_cmd("export", cmd_export, "write TSV/CSV")
    sp.add_argument("--format", choices=("tsv", "csv"), default="tsv")
    sp.add_argument("--out")

    sp = sub.add_parser("inspect", help="existing package -> cards.json")
    sp.add_argument("package")
    sp.add_argument("--out")
    sp.set_defaults(func=cmd_inspect)
    sp = sub.add_parser("simulate", help="test-import a package")
    sp.add_argument("package", help="the new .apkg")
    sp.add_argument("--base", help="copy of the user's current deck (.apkg/.colpkg)")
    sp.add_argument("--json", action="store_true")
    sp.set_defaults(func=cmd_simulate)

    args = p.parse_args(argv)
    try:
        return args.func(args)
    except CardsFileError as exc:
        print("cards.json problem: %s" % exc, file=sys.stderr)
        return 2
    except Exception as exc:  # noqa: BLE001 - one clear line instead of a traceback
        if os.environ.get("CARDWRIGHT_DEBUG"):
            raise
        print("%s: %s" % (type(exc).__name__, exc), file=sys.stderr)
        return 2


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
