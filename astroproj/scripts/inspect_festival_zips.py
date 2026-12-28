"""Print a safe inventory of the supplied festival ZIP archives."""

import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from zipfile import ZipFile

from audit_festival_articles import source_slugs


ROOT = Path(__file__).resolve().parents[1]
all_slugs = defaultdict(list)
for archive in sorted(ROOT.glob("*.zip")):
    if "festival" not in archive.name and "ahoi" not in archive.name:
        continue
    with ZipFile(archive) as z:
        files = [n for n in z.namelist() if not n.endswith("/")]
        ext = Counter(Path(n).suffix.lower() for n in files)
        print(f"\n{archive.name}: {len(files)} files {dict(ext)}")
        if "--docs" in sys.argv:
            for name in files:
                if name in {"README.md", "COVERAGE-TRACKER.md", "PUBLICATION-PRIORITY.md"}:
                    print("\n  DOC", name)
                    print(z.read(name).decode("utf-8-sig")[:6500])
        for name in files[:35]:
            print("  " + name)
        if len(files) > 35:
            print(f"  ... {len(files) - 35} more")
        for name in files:
            if name.startswith("core/content/festivals/") and name.endswith(".md"):
                all_slugs[Path(name).name].append(archive.name)
        for name in files:
            if name.endswith(".json"):
                try:
                    obj = json.loads(z.read(name))
                    print("  METADATA", name, "keys:", list(obj)[:12] if isinstance(obj, dict) else f"list of {len(obj)}")
                except Exception as exc:
                    print("  METADATA ERROR", name, str(exc))
        sample = next((n for n in files if n.startswith("core/content/festivals/") and n.endswith(".md") and ".hi.md" not in n), None)
        if sample:
            body = z.read(sample).decode("utf-8-sig")
            print("  SAMPLE", sample, "lines:", len(body.splitlines()))
            for line in body.splitlines()[:16]:
                print("    " + line[:180])
            print("  SAMPLE IMAGES", re.findall(r"!\[[^]]*\]\(([^)]+)\)", body)[:5])
print("\nUNIQUE CONTENT FILENAMES", len(all_slugs))
archive_slugs = {n.removesuffix(".hi.md").removesuffix(".md") for n in all_slugs}
registry = source_slugs()
print("ARCHIVE TOPICS", len(archive_slugs), "REGISTRY", len(registry))
print("REGISTRY NOT SUPPLIED", sorted(registry - archive_slugs))
print("SUPPLIED NOT REGISTERED", sorted(archive_slugs - registry))
for name, origins in sorted(all_slugs.items()):
    if len(origins) > 1:
        print("DUPLICATE", name, "::", ", ".join(origins))
