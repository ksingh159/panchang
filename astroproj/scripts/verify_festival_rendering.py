"""Verify production Markdown rendering uses collected, hashed festival assets."""

import os
import re
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT.parent / "venv" / "Lib" / "site-packages"))
os.environ["DJANGO_SETTINGS_MODULE"] = "astroproj.settings"
os.environ["DJANGO_DEBUG"] = "false"

import django  # noqa: E402

django.setup()

from django.contrib.staticfiles.storage import staticfiles_storage  # noqa: E402
from core.utils import festival_about  # noqa: E402
from scripts.audit_festival_articles import article_slugs  # noqa: E402


def verify():
    errors = []
    checked = 0
    for slug in sorted(article_slugs()):
        for hindi in (False, True):
            body = festival_about.body_html(slug, hindi)
            path = ROOT / "core" / "content" / "festivals" / (slug + (".hi" if hindi else "") + ".md")
            source = path.read_text(encoding="utf-8")
            for asset in re.findall(r"!\[[^\]]*\]\(/static/(images/festivals/[^)]+)\)", source):
                url = staticfiles_storage.url(asset)
                if url not in body:
                    errors.append(f"Rendered image URL mismatch: {path.name}: {asset}")
                checked += 1
    print(f"Rendered {len(article_slugs()) * 2} language pages; checked {checked} image URLs; issues: {len(errors)}")
    for error in errors:
        print("FAIL", error)
    return not errors


if __name__ == "__main__":
    raise SystemExit(0 if verify() else 1)
