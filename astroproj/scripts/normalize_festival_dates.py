"""Remove the supplied 2027 example dates from evergreen festival prose."""

import re
from pathlib import Path

from audit_festival_articles import ARTICLES


def normalize(path: Path):
    hindi = path.name.endswith(".hi.md")
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()
    output = []
    skip_table = False
    skip_sawan = False
    for line in lines:
        if path.name == "diwali.hi.md" and line.startswith("| पर्व |"):
            skip_table = True
            output.append("वर्ष के लिए धनतेरस, नरक चतुर्दशी, दीपावली, गोवर्धन पूजा और भाई दूज की अलग-अलग गणना इसी साइट के पर्व पृष्ठों पर देखें।")
            continue
        if skip_table:
            if line.startswith("|") or not line.strip():
                continue
            skip_table = False
        if path.name == "sawan-somvar.hi.md" and line.startswith("## 2027"):
            skip_sawan = True
            output.append("## क्षेत्रीय सावन और सोमवार")
            output.append("")
            output.append("पूर्णिमान्त और अमान्त मास-पद्धति में श्रावण की सीमाएँ अलग होती हैं। इस वर्ष के सोमवार इस पृष्ठ की गणना में देखें और अपने क्षेत्र की मास-पद्धति भी जाँचें।")
            continue
        if skip_sawan:
            if line.startswith("## "):
                skip_sawan = False
            else:
                continue
        if re.search(r"\b20(?:2[4-9]|3\d)\b", line) and "http" not in line:
            if line.startswith("**"):
                line = ("**इस पर्व की तारीख और मुहूर्त कब हैं?** चयनित वर्ष के लिए इस पृष्ठ पर दी गई पंचांग गणना देखें।"
                        if hindi else "**When is this festival?** See the calculated date and local timings above for the selected year.")
            elif line.startswith("## "):
                line = re.sub(r"\b20(?:2[4-9]|3\d)\s*(?:में|for)?\s*", "", line)
            else:
                # A dated example occupies one sentence in the supplied prose.
                sentences = re.split(r"(?<=[.!?।])\s+", line)
                line = " ".join(s for s in sentences if not re.search(r"\b20(?:2[4-9]|3\d)\b", s))
                if not line:
                    line = ("वर्ष के अनुसार तिथि और स्थानीय समय के लिए ऊपर दी गई पंचांग गणना देखें।"
                            if hindi else "See the Panchang calculation above for this year's date and local time.")
        output.append(line)
    new = "\n".join(output).rstrip() + "\n"
    if new != text:
        path.write_text(new, encoding="utf-8")
        return True
    return False


if __name__ == "__main__":
    changed = [path.name for path in sorted(ARTICLES.glob("*.md")) if normalize(path)]
    print("Normalized", len(changed), "articles")
