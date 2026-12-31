"""Reconcile the supplied bilingual festival archives with existing page slugs."""

import re
import sys
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from audit_festival_articles import ARTICLES, ROOT, article_slugs


ARCHIVES = [
    "ahoi-ashtami-varanasipanchang.zip",
    "varanasipanchang-festivals-jan-mar-2027.zip",
    "varanasipanchang-festivals-apr-jun-2027.zip",
    "varanasipanchang-festivals-jul-sep-2027.zip",
    "varanasipanchang-festivals-oct-dec-2027.zip",
    "varanasipanchang-festivals-recurring-batch5.zip",
    "varanasipanchang-festivals-supplement-batch6.zip",
]
PRESERVE_ENGLISH = {
    "amavasya", "devutthana-ekadashi", "diwali", "durga-ashtami",
    "kalabhairav-jayanti", "papankusha-ekadashi", "pausha-putrada-ekadashi",
    "pitru-paksha", "purnima", "saphala-ekadashi", "sawan-somvar",
    "sharad-purnima", "tulsi-vivah", "vijaya-dashami",
}
ALIASES = {'amarnath-yatra': 'shri-amarnath-ji-yatra',
    'badrinath-dham': 'badrinath-dham-kapat',
    'gangotri-dham': 'gangotri-dham-kapat',
    'kedarnath-dham': 'kedarnath-dham-kapat',
    'yamunotri-dham': 'yamunotri-dham-kapat'}
IMAGE = re.compile(r"!\[([^\]]+)\]\((/static/images/festivals/[a-z0-9-]+/[a-z0-9-]+\.webp)\)")


def evergreen(body):
    # These archive FAQs give a single fixed date for a recurring observance.
    return re.sub(r'(?m)^\*\*(?:When is [^?]+ in 2027|2027 [^?]+)\?\*\*[^\n]*\n\n?', '', body)


def archive_content():
    data = {}
    origins = {}
    for archive_name in ARCHIVES:
        with ZipFile(ROOT / archive_name if (ROOT / archive_name).exists() else ROOT / 'owner-private' / archive_name) as archive:
            for name in archive.namelist():
                if name.startswith("core/content/festivals/") and name.endswith(".md"):
                    filename = Path(name).name
                    slug, suffix = filename.split('.', 1)
                    filename = ALIASES.get(slug, slug) + '.' + suffix
                    # The standalone Ahoi package is substantially richer than batch 4.
                    if filename.startswith("ahoi-ashtami.") and filename in data:
                        continue
                    data[filename] = evergreen(archive.read(name).decode("utf-8-sig"))
                    origins[filename] = archive_name
    return data, origins


def archive_images():
    data = {}
    for archive_name in ARCHIVES:
        with ZipFile(ROOT / archive_name if (ROOT / archive_name).exists() else ROOT / 'owner-private' / archive_name) as archive:
            bad = archive.testzip()
            if bad:
                raise ValueError(f"Corrupt ZIP member: {archive_name}: {bad}")
            for name in archive.namelist():
                if not name.startswith("static/images/festivals/") or not name.endswith(".webp"):
                    continue
                path = Path(name)
                if ".." in path.parts or len(path.parts) != 5:
                    raise ValueError(f"Unsafe or unexpected image path: {name}")
                data[name] = archive.read(name)
    return data


def words(text):
    return len(text.split())


def main():
    registry = article_slugs()
    data, origins = archive_content()
    print("REGISTRY", len(registry), "ARCHIVE PAIRS", len(data) // 2)
    for slug in sorted(registry):
        en = f"{slug}.md"
        hi = f"{slug}.hi.md"
        old = ARTICLES / en
        old_words = words(old.read_text(encoding="utf-8")) if old.exists() else 0
        new_words = words(data[en]) if en in data else 0
        old_hi = (ARTICLES / hi).exists()
        print(f"{slug:30} old={old_words:5} new={new_words:5} hi={'old+' if old_hi else ''}{'new' if hi in data else 'NO'} {origins.get(en, '')}")
    if "--apply" not in sys.argv:
        return
    from verify_festival_content import COMPETITOR
    for filename, body in data.items():
        if COMPETITOR.search(body):
            raise ValueError(f"Remove competitor links before importing {filename}")
    images = archive_images()
    for slug in sorted(registry):
        en, hi = f"{slug}.md", f"{slug}.hi.md"
        if en not in data or hi not in data:
            continue
        for body in (data[en], data[hi]):
            for _alt, url in IMAGE.findall(body):
                relative = url.removeprefix("/")
                if relative not in images:
                    raise ValueError(f"Image referenced but not supplied: {slug}: {url}")
                target = ROOT / relative
                if target.exists() and target.read_bytes() != images[relative]:
                    raise ValueError(f"Existing asset differs: {target}")
    backup = ROOT / "docs/festival-content-before-zips.zip"
    if not backup.exists():
        with ZipFile(backup, "w", ZIP_DEFLATED) as out:
            for path in sorted(ARTICLES.glob("*.md")):
                out.write(path, path.relative_to(ROOT))
        print("BACKUP", backup)
    written_articles = written_images = 0
    preserved = []
    for slug in sorted(registry):
        en, hi = f"{slug}.md", f"{slug}.hi.md"
        if en not in data or hi not in data:
            continue
        english = data[en]
        if slug in PRESERVE_ENGLISH:
            path = ARTICLES / en
            if not path.is_file():
                raise ValueError(f"Preserved article missing: {path}")
            original = path.read_text(encoding="utf-8").split("\n\n## Editorial illustrations\n", 1)[0].rstrip()
            archive_pictures = IMAGE.findall(english)
            appendix = "\n\n## Editorial illustrations\n\n"
            appendix += "\n\n".join(f"![{alt}]({url})\n\n*Original editorial illustration; not a documentary photograph.*"
                                    for alt, url in archive_pictures)
            english = original + appendix + "\n"
            preserved.append(slug)
        for filename, body in ((en, english), (hi, data[hi])):
            path = ARTICLES / filename
            path.write_text(body, encoding="utf-8")
            written_articles += 1
        for body in (english, data[hi]):
            for _alt, url in IMAGE.findall(body):
                relative = url.removeprefix("/")
                if relative not in images:
                    raise ValueError(f"Image referenced but not supplied: {slug}: {url}")
                target = ROOT / relative
                if not target.exists():
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(images[relative])
                    written_images += 1
                elif target.read_bytes() != images[relative]:
                    raise ValueError(f"Existing asset differs: {target}")
    print("APPLIED", written_articles, "articles and", written_images, "images")
    print("PRESERVED RICH ENGLISH", ", ".join(preserved))


if __name__ == "__main__":
    main()
