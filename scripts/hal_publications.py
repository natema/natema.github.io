#!/usr/bin/env python3
"""Keep publications.md in sync with HAL (https://hal.science).

publications.md is a hand-curated, static list: every entry links to its HAL
record (hal-XXXXXXX / tel-XXXXXXX). This script compares that list with the
records HAL attributes to the author's idHal.

Usage (from the repository root):

    python3 scripts/hal_publications.py check      # default
        Lists HAL records that are neither linked from publications.md nor
        listed in scripts/hal_excluded.txt, each printed as a ready-to-paste
        Markdown entry. Exit status 1 if any are missing, 0 otherwise.

    python3 scripts/hal_publications.py generate
        Prints the whole list (all sections) to stdout, skipping excluded ids.
        Used once to bootstrap publications.md; afterwards the page is edited
        by hand, so do not overwrite it with this output.

Requires Python 3.8+, standard library only. HAL search API docs: https://api.archives-ouvertes.fr/docs/search
"""
import datetime
import json
import re
import sys
import urllib.parse
import urllib.request
from pathlib import Path

ID_HAL = "emanuele-natale"
ROOT = Path(__file__).resolve().parent.parent
PAGE = ROOT / "publications.md"
EXCLUDED = ROOT / "scripts" / "hal_excluded.txt"
API = "https://api.archives-ouvertes.fr/search/"
FIELDS = [
    "halId_s", "docType_s", "title_s", "authFullName_s", "producedDate_s",
    "producedDateY_i", "journalTitle_s", "conferenceTitle_s", "bookTitle_s",
    "doiId_s", "arxivId_s",
]
HAL_ID_RE = re.compile(r"\b((?:hal|tel)-\d{8})\b")

# Page sections, in display order: (heading, HAL document types).
# On the page, preprints are split into "Recent preprints" (current year, at the
# top) and "Other preprints" (after the conference papers); `generate` puts them
# all in one section.
SECTIONS = [
    ("Recent preprints / Other preprints", {"UNDEFINED"}),
    ("Journal articles", {"ART"}),
    ("Conference papers", {"COMM"}),
    ("Edited proceedings", {"PROCEEDINGS"}),
    ("Theses", {"THESE", "HDR"}),
    ("Reports, data and other", {"REPORT", "OTHER"}),
]


def fetch():
    query = urllib.parse.urlencode({
        "q": f"authIdHal_s:{ID_HAL}", "rows": 1000, "wt": "json",
        "fl": ",".join(FIELDS), "sort": "producedDate_s desc",
    })
    with urllib.request.urlopen(f"{API}?{query}", timeout=60) as r:
        return json.load(r)["response"]["docs"]


def excluded_ids():
    if not EXCLUDED.exists():
        return set()
    return {m.group(1) for line in EXCLUDED.read_text().splitlines()
            if (m := HAL_ID_RE.match(line.strip()))}


def clean(text):
    # Collapse whitespace; escape characters Franklin's Markdown would interpret.
    text = re.sub(r"\s+", " ", text).strip()
    for ch in "$*_{}":
        text = text.replace(ch, "\\" + ch)
    return text


def entry(d):
    authors = ", ".join(d.get("authFullName_s", []))
    title = clean(d["title_s"][0]).rstrip(".")
    venue = d.get("journalTitle_s") or d.get("conferenceTitle_s") or d.get("bookTitle_s")
    kind = {"HDR": "Habilitation thesis (HDR)", "THESE": "PhD thesis"}.get(d["docType_s"])
    parts = [f"{clean(authors)}.", f"**{title}**."]
    if venue or kind:
        parts.append(f"*{clean(venue or kind)}*,")
    parts.append(f"{d.get('producedDateY_i', '')}.")
    links = [f"[HAL](https://hal.science/{d['halId_s']})"]
    if doi := d.get("doiId_s"):
        links.append(f"[DOI](https://doi.org/{doi})")
    if arxiv := d.get("arxivId_s"):
        links.append(f"[arXiv](https://arxiv.org/abs/{re.sub(r'v[0-9]+$', '', arxiv)})")
    return "* " + " ".join(parts) + " " + " · ".join(links)


def section_of(d):
    for heading, types in SECTIONS:
        if d["docType_s"] in types:
            return heading
    return "Other (unsupported HAL type " + d["docType_s"] + ")"


def generate(docs):
    skip = excluded_ids()
    out = []
    for heading, types in SECTIONS:
        items = [d for d in docs if d["docType_s"] in types and d["halId_s"] not in skip]
        if items:
            out.append(f"## {heading}\n")
            out.extend(entry(d) for d in items)
            out.append("")
    print("\n".join(out))


def check_recent_preprints(text):
    """The "Recent preprints" section holds only current-year preprints, and is
    omitted when there are none. Returns a list of problems."""
    year = datetime.date.today().year
    m = re.search(r"(?ms)^## Recent preprints\n(.*?)(?=^## |\Z)", text)
    if not m:
        return []
    entries = [l for l in m.group(1).splitlines() if l.startswith("* ")]
    problems = []
    if not entries:
        problems.append('"Recent preprints" is empty: remove the section.')
    for l in entries:
        y = re.search(r"\*\*\. .*?(\d{4})\. \[HAL\]", l)
        if y and int(y.group(1)) < year:
            problems.append(f'Older than {year}, move to "Other preprints": {l[:100]}...')
    return problems


def check(docs):
    text = PAGE.read_text()
    recent_problems = check_recent_preprints(text)
    if recent_problems:
        print('"Recent preprints" section needs updating:')
        for msg in recent_problems:
            print("  " + msg)
        print()
    on_page = set(HAL_ID_RE.findall(text))
    known = on_page | excluded_ids()
    hal_ids = {d["halId_s"] for d in docs}
    missing = [d for d in docs if d["halId_s"] not in known]
    gone = sorted(on_page - hal_ids)
    print(f"HAL records for {ID_HAL}: {len(docs)}; linked from the page: "
          f"{len(on_page & hal_ids)}; excluded: {len(excluded_ids() & hal_ids)}.")
    if gone:
        print("\nLinked from the page but not (or no longer) attributed on HAL:")
        for i in gone:
            print(f"  {i}  https://hal.science/{i}")
    if not missing:
        print("\nThe page is up to date with HAL.")
        return 1 if recent_problems else 0
    print(f"\n{len(missing)} HAL record(s) not on the page. Add each to its section of "
          f"publications.md, or list it in {EXCLUDED.relative_to(ROOT)} with a reason:\n")
    for d in missing:
        print(f"[{section_of(d)}]  ({d['docType_s']})")
        print(entry(d) + "\n")
    return 1


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "check"
    docs = fetch()
    if cmd == "generate":
        generate(docs)
    elif cmd == "check":
        sys.exit(check(docs))
    else:
        sys.exit(__doc__)
