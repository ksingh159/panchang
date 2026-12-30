"""Inventory festival registry slugs and Markdown files without Django startup."""

import ast
import hashlib
import re
import sys
from collections import defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "core/utils/festival_calculations.py"
ARTICLES = ROOT / "core/content/festivals"


def slugify(name):
    return re.sub(r"[-\s]+", "-", re.sub(r"[^a-z0-9\s-]", "", name.lower())).strip("-")


def source_slugs():
    """Read the festival generator's slug-bearing registries and explicit events."""
    source = SOURCE.read_text(encoding="utf-8")
    tree = ast.parse(source)
    values = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            if node.targets[0].id in {"PILGRIMAGE_WINDOWS", "TITHI_FESTIVALS", "EKADASHI_NAMES", "ADHIK_EKADASHI", "SANKRANTI_NAMES"}:
                values[node.targets[0].id] = ast.literal_eval(node.value)
    slugs = {slugify(row[0].split("/")[0]) for row in values["TITHI_FESTIVALS"]}
    slugs.update(slugify(name) for name in values["EKADASHI_NAMES"].values())
    slugs.update(slugify(name) for name in values["ADHIK_EKADASHI"].values())
    slugs.update(slugify(name) for name in values["SANKRANTI_NAMES"].values())
    slugs.update(re.findall(r'_fest\("([a-z][a-z0-9-]+)"', source))
    for entries in values['PILGRIMAGE_WINDOWS'].values():
        slugs.update(slugify(row[0]) for row in entries)
    return slugs


def article_slugs():
    tree = ast.parse(SOURCE.read_text(encoding='utf8'))
    for node in tree.body:
        if isinstance(node, ast.Assign) and getattr(node.targets[0], 'id', '') == 'SUPPLEMENTARY_ARTICLES':
            return source_slugs() | set(ast.literal_eval(node.value))
    return source_slugs()


def main():
    pages = article_slugs()
    files = sorted(ARTICLES.glob("*.md"))
    english = [p for p in files if not p.stem.endswith(".hi")]
    hindi = [p for p in files if p.stem.endswith(".hi")]
    hashes = defaultdict(list)
    for path in files:
        hashes[hashlib.sha256(path.read_bytes()).hexdigest()].append(path.name)
    print(f"Registry slugs: {len(pages)}; English: {len(english)}; Hindi: {len(hindi)}")
    for path in english:
        print(f"{'MATCH' if path.stem in pages else 'NO PAGE'} {path.stem}")
    duplicates = [group for group in hashes.values() if len(group) > 1]
    for group in duplicates:
        print("DUPLICATE " + ", ".join(group))
    missing = sorted(pages - {p.stem for p in english})
    unmatched = sorted(p.stem for p in english if p.stem not in pages)
    if missing:
        print("MISSING", ", ".join(missing))
    if unmatched:
        print("NO PAGE", ", ".join(unmatched))
    if "--write-report" in sys.argv:
        from write_festival_reconciliation import write_report
        write_report()
    if missing or unmatched or duplicates:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
