"""Write the editor's page-by-page bilingual festival file index."""

from audit_festival_articles import ARTICLES, ROOT, source_slugs
from reconcile_festival_archives import PRESERVE_ENGLISH, archive_content


def write_report():
    registry = source_slugs()
    supplied, _origins = archive_content()
    supplied_slugs = {name.removesuffix(".hi.md").removesuffix(".md") for name in supplied}
    extra = sorted(supplied_slugs - registry)
    new = sorted(registry - supplied_slugs)
    lines = [
        "# Festival article reconciliation and edit index\n\n",
        "The live page pattern remains `/festivals/<year>/<slug>/`, with Hindi under `/hi/festivals/<year>/<slug>/`. "
        "The registry in `core/utils/festival_calculations.py` defines the slugs. "
        "Each Markdown file is loaded by `core/utils/festival_about.py`. "
        "Edit the two linked files for a festival and redeploy or restart the app to clear the rendered-article cache. "
        "Dates, tithis and muhurats come from the Panchang engine and should not be entered in the articles.\n\n",
        "## Reconciliation\n\n",
        f"- Existing festival slugs: **{len(registry)}**.\n",
        f"- Supplied articles mapped to existing slugs: **{len(registry & supplied_slugs)} bilingual pairs**.\n",
        f"- New bilingual articles for gaps: **{len(new)} pairs** ({', '.join(new)}).\n",
        f"- Supplied articles without existing pages: **{len(extra)} pairs** ({', '.join(extra)}).\n",
        f"- Richer existing English bodies retained: **{len(PRESERVE_ENGLISH)}**.\n",
        "- All supplied 2027 example dates were removed from article prose; the page's calculated date remains authoritative.\n\n",
        "## Every existing festival page\n\n",
        "| Slug | English file | Hindi file | Content source |\n| --- | --- | --- | --- |\n",
    ]
    for slug in sorted(registry):
        en = f"{slug}.md"
        hi = f"{slug}.hi.md"
        assert (ARTICLES / en).is_file() and (ARTICLES / hi).is_file(), slug
        source = "New article" if slug in new else ("Existing English retained; supplied Hindi and illustrations" if slug in PRESERVE_ENGLISH else "Supplied bilingual pair")
        lines.append(f"| `{slug}` | [Edit English](../core/content/festivals/{en}) | [Edit Hindi](../core/content/festivals/{hi}) | {source} |\n")
    lines += [
        "\n## Supplied but not registered\n\n",
        "These eleven articles were not published as new festival URLs. Their source Markdown remains in the six ZIP archives for future editorial decisions: "
        + ", ".join(f"`{slug}`" for slug in extra) + ".\n\n",
        "## Images and validation\n\n",
        "Images live under `static/images/festivals/<slug>/`; the four new diagrams are in the matching named directories. "
        "Run `python scripts/verify_festival_content.py` to check the full registry, both languages, local images, duplicate bodies, fixed-year prose and internal festival links.\n",
    ]
    path = ROOT / "docs/festival-article-review.md"
    path.write_text("".join(lines), encoding="utf-8")
    print("WROTE", path)


if __name__ == "__main__":
    write_report()
