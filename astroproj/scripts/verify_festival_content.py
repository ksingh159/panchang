"""Static checks for every festival article and its local illustrations."""

import hashlib
import json
import re
import sys
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path

from audit_festival_articles import ARTICLES, ROOT, article_slugs


TEXT_ONLY = ['adhik-maas',
    'annapurna-jayanti',
    'badrinath-dham-kapat',
    'bhishma-ashtami',
    'gangotri-dham-kapat',
    'kedarnath-dham-kapat',
    'kharmas',
    'padmini-ekadashi',
    'parama-ekadashi',
    'shri-amarnath-ji-yatra',
    'yamunotri-dham-kapat']
IMAGE = re.compile(r"!\[[^\]]*\]\((/static/images/festivals/[^)]+)\)")
LOCAL_LINK = re.compile(r"\]\((/festivals/(?:\d{4}/)?[a-z0-9-]+/?)\)")
YEAR = re.compile(r"\b20(?:2[4-9]|3\d)\b")


COMPETITOR = re.compile(
    r"https?://(?:[a-z0-9-]+\.)*(?:drikpanchang\.com|mypanchang\.com|hinducalendar\.today|"
    r"panchangusa\.com)(?=[:/?#)\s]|$)", re.I,
)


def verify():
    slugs = article_slugs()
    expected = {f"{slug}{suffix}.md" for slug in slugs for suffix in ("", ".hi")}
    actual = {path.name for path in ARTICLES.glob("*.md")}
    issues = [f"Missing article: {name}" for name in sorted(expected - actual)]
    issues += [f"Unregistered article: {name}" for name in sorted(actual - expected)]
    seen_hashes = defaultdict(list)
    image_paths = set()
    for name in sorted(expected & actual):
        path = ARTICLES / name
        text = path.read_text(encoding="utf-8-sig")
        seen_hashes[hashlib.sha256(text.encode()).hexdigest()].append(name)
        if len(text.split()) < 130:
            issues.append(f"Short article ({len(text.split())} words): {name}")
        if "## " not in text:
            issues.append(f"No sections: {name}")
        for link in COMPETITOR.findall(text):
            issues.append(f"Competitor link: {name}: {link}")
        prose = re.sub(r"\[[^\]]+\]\(https?://[^)]+\)", "", text)
        if YEAR.search(prose):
            issues.append(f"Hardcoded year in article: {name}")
        if not IMAGE.search(text) and name.split('.')[0] not in TEXT_ONLY:
            issues.append(f"No illustration: {name}")
        for url in IMAGE.findall(text):
            target = ROOT / url.removeprefix("/")
            image_paths.add(target)
            if not target.is_file():
                issues.append(f"Broken image: {name}: {url}")
        for url in LOCAL_LINK.findall(text):
            linked_slug = url.rstrip("/").split("/")[-1]
            if linked_slug not in slugs:
                issues.append(f"Broken festival link: {name}: {url}")
        if name.endswith(".hi.md") and len(re.findall(r"[\u0900-\u097f]", text)) < 250:
            issues.append(f"Little Hindi text: {name}")
    for names in seen_hashes.values():
        if len(names) > 1:
            issues.append(f"Duplicate article bodies: {', '.join(names)}")
    for slug in slugs:
        english_path = ARTICLES / f"{slug}.md"
        hindi_path = ARTICLES / f"{slug}.hi.md"
        if english_path.is_file() and hindi_path.is_file():
            english_images = set(IMAGE.findall(english_path.read_text(encoding="utf-8")))
            hindi_images = set(IMAGE.findall(hindi_path.read_text(encoding="utf-8")))
            if english_images != hindi_images:
                issues.append(f"Image mismatch between languages: {slug}")
    for image_path in image_paths:
        if image_path.suffix == ".svg":
            try:
                ET.parse(image_path)
            except ET.ParseError as exc:
                issues.append(f"Invalid SVG: {image_path}: {exc}")
        elif image_path.suffix == ".webp":
            if image_path.read_bytes()[:4] != b"RIFF":
                issues.append(f"Invalid WebP: {image_path}")
    if "--collected" in sys.argv:
        manifest = ROOT / "staticfiles" / "staticfiles.json"
        if not manifest.is_file():
            issues.append("No collected static manifest")
        else:
            paths = json.loads(manifest.read_text(encoding="utf-8"))["paths"]
            for image_path in image_paths:
                relative = image_path.relative_to(ROOT / "static").as_posix()
                if relative not in paths or not (ROOT / "staticfiles" / paths[relative]).is_file():
                    issues.append(f"Uncollected image: {relative}")
    print(f"Registry: {len(slugs)} slugs")
    print(f"Articles: {len(actual)} files ({len(actual) // 2} pairs)")
    print(f"Referenced images: {len(image_paths)}")
    print(f"Issues: {len(issues)}")
    for issue in issues:
        print("FAIL", issue)
    return not issues


if __name__ == "__main__":
    if "--sources" in sys.argv:
        for path in sorted(ARTICLES.glob("*.md")):
            n = len(re.findall(r"\]\(https?://", path.read_text(encoding="utf-8")))
            if n == 0:
                print("NO EXTERNAL SOURCE", path.name)
        raise SystemExit(0)
    if "--lengths" in sys.argv:
        rows = []
        for slug in sorted(article_slugs()):
            en = len((ARTICLES / f"{slug}.md").read_text(encoding="utf-8").split())
            hi = len((ARTICLES / f"{slug}.hi.md").read_text(encoding="utf-8").split())
            rows.append((slug, en, hi))
        for slug, en, hi in sorted(rows, key=lambda x: x[2])[:15]:
            print(slug, en, hi)
        raise SystemExit(0)
    if "--year-lines" in sys.argv:
        for path in sorted(ARTICLES.glob("*.md")):
            for line in path.read_text(encoding="utf-8").splitlines():
                if YEAR.search(line) and "http" not in line and not line.startswith("**"):
                    print(path.name, line)
        raise SystemExit(0)
    raise SystemExit(0 if verify() else 1)
