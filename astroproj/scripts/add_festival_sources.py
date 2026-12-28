"""Retain archive citations alongside richer pre-existing English articles."""

import re

from audit_festival_articles import ARTICLES
from reconcile_festival_archives import PRESERVE_ENGLISH, archive_content


LINK = re.compile(r"\[([^\]]+)\]\((https?://[^)]+)\)")


def main():
    supplied, _ = archive_content()
    for slug in sorted(PRESERVE_ENGLISH):
        path = ARTICLES / f"{slug}.md"
        body = path.read_text(encoding="utf-8")
        if "## Editorial source references" in body or "## Further reading and sources" in body:
            continue
        links = []
        seen = set()
        for label, url in LINK.findall(supplied[f"{slug}.md"]):
            if "2027" in label or "2027" in url or url in seen:
                continue
            seen.add(url)
            links.append(f"- [{label}]({url})")
        if not links:
            print("NO SOURCE", slug)
            continue
        path.write_text(body.rstrip() + "\n\n## Editorial source references\n\n" + "\n".join(links) + "\n", encoding="utf-8")
        print("SOURCES", slug, len(links))
    for slug in ("amavasya", "purnima", "kharmas"):
        for suffix in ("", ".hi"):
            path = ARTICLES / f"{slug}{suffix}.md"
            if not path.is_file():
                continue
            body = path.read_text(encoding="utf-8")
            revised = re.sub(r"(?<!\n)\n(## (?:Further reading and sources|Sources and further reading|स्रोत और आगे पढ़ें))",
                             r"\n\n\1", body)
            if revised != body:
                path.write_text(revised, encoding="utf-8")


if __name__ == "__main__":
    main()
