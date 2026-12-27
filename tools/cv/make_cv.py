#!/usr/bin/env python3
"""Build Dr. Ferdaus's CV from the site data.

    python3 tools/cv/make_cv.py          # writes tools/cv/cv.tex
    python3 tools/cv/make_cv.py --pdf    # also compiles it and copies the PDF to assets/cv/

cv_body.tex holds the hand-written sections (appointments, education, awards, funding, teaching, students,
service). This script fills in the Google Scholar figures from _data/scholar.yml and the publication lists from
_data/publications.yml (impact factors from _data/journals.yml): a Selected Publications section (papers with
`selected: true`, plus EXTRA_SELECTED below), then the full list, with papers marked `earlier: true` grouped last.
Compiling needs pdflatex and latexmk.
"""
import html
import shutil
import subprocess
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
PDF_OUT = ROOT / "assets/cv/md-meftahul-ferdaus-cv.pdf"
ME = "Md Meftahul Ferdaus"

VENUE_FIX = {
    "MIST INTERNATIONAL JOURNAL OF SCIENCE AND TECHNOLOGY": "MIST International Journal of Science and Technology",
    "Adv. Environ. Biol": "Advances in Environmental Biology",
}
AWARDS = {"ferdaus2024kanice": "Best Paper Award"}
NOTES = {"dam2027spear": "Accepted, to appear", "ferdaus2027learning": "Accepted, to appear"}
# Shown under Selected Publications in addition to the papers marked `selected: true` in publications.yml.
EXTRA_SELECTED = {"ferdaus2027frames", "ferdaus2024kanice"}
SMALL = {"a", "an", "and", "for", "of", "on", "in", "the", "to", "with", "by", "at", "or"}


def tex(s):
    s = html.unescape(str(s))
    table = {"\\": r"\textbackslash{}", "&": r"\&", "%": r"\%", "$": r"\$", "#": r"\#",
             "_": r"\_", "{": r"\{", "}": r"\}", "~": r"\textasciitilde{}", "^": r"\textasciicircum{}"}
    return "".join(table.get(c, c) for c in s)


def url(u):
    return u.replace("%", r"\%").replace("#", r"\#")


def authors(names):
    # Drop a repeated name (some Crossref records list an author twice).
    names = [n for i, n in enumerate(names) if i == 0 or n.replace(".", "") != names[i - 1].replace(".", "")]
    out = [r"\me{" + tex(n) + "}" if n == ME else tex(n) for n in names]
    if len(out) <= 2:
        return " and ".join(out)
    return ", ".join(out[:-1]) + ", and " + out[-1]


def entry(p, label, jif):
    kind = p["type"]
    title = p["title"]
    if title.isupper():
        words = title.lower().split()
        title = " ".join(w if (i and w in SMALL) else w.capitalize() for i, w in enumerate(words))
    bits = [("in " if kind == "conference" else "") + r"\emph{" + tex(VENUE_FIX.get(p["venue"], p["venue"])) + "}"]
    if p.get("volume"):
        vol = "vol.~" + tex(p["volume"])
        if p.get("issue"):
            vol += ", no.~" + tex(p["issue"])
        bits.append(vol)
    if p.get("pages"):
        pg = str(p["pages"])
        bits.append(("pp.~" if "–" in pg or "-" in pg else "art.~") + tex(pg).replace("–", "--"))
    bits.append(str(p["year"]))
    text = authors(p["authors"]) + ", ``" + tex(title) + ",'' " + ", ".join(bits) + "."
    tags = []
    if p["key"] in NOTES:
        tags.append(r"\pubnote{" + NOTES[p["key"]] + "}")
    if p["key"] in AWARDS:
        tags.append(r"\award{" + AWARDS[p["key"]] + "}")
    if jif:
        tags.append(r"\jif{" + f"{jif['jif']:.1f}" + "}")
    links = []
    if p.get("doi"):
        links.append(r"\href{https://doi.org/" + url(p["doi"]) + "}{DOI}")
    if p.get("arxiv"):
        links.append(r"\href{https://arxiv.org/abs/" + url(p["arxiv"]) + "}{arXiv}")
    if not p.get("doi") and not p.get("arxiv") and p.get("url"):
        links.append(r"\href{" + url(p["url"]) + "}{Link}")
    if p.get("pdf"):
        links.append(r"\href{" + url(p["pdf"]) + "}{PDF}")
    if p.get("code"):
        links.append(r"\href{" + url(p["code"]) + "}{Code}")
    if links:
        tags.append(r"\links{" + r"\,\textperiodcentered\,".join(links) + "}")
    return r"\item[\plabel{" + label + "}] " + text + ((" " + " ".join(tags)) if tags else "")


def main():
    data = lambda name: yaml.safe_load((ROOT / "_data" / f"{name}.yml").read_text(encoding="utf-8"))
    pubs, journals, scholar = data("publications"), data("journals"), data("scholar")
    order = {id(p): i for i, p in enumerate(pubs)}
    newest_first = lambda items: sorted(items, key=lambda p: (-int(p["year"]), order[id(p)]))
    jif = lambda p: journals.get(p["venue"]) if p["type"] == "journal" else None
    listed = [p for p in pubs if p["type"] in ("journal", "conference", "preprint")]
    early = [p for p in listed if p.get("earlier")]
    years = sorted({int(p["year"]) for p in early})
    groups = (
        ("J", "Journal Articles", [p for p in listed if p["type"] == "journal" and not p.get("earlier")]),
        ("C", "Conference Papers", [p for p in listed if p["type"] == "conference" and not p.get("earlier")]),
        ("P", "Preprints and Manuscripts Under Review", [p for p in listed if p["type"] == "preprint"]),
        ("E", f"Earlier Work in Mechatronics and Electrical Engineering, {years[0]}--{years[-1]}", early),
    )
    blocks, labels = [], {}
    for letter, head, items in groups:
        items = newest_first(items)
        n = len(items)
        lines = [r"\subsection*{" + f"{head} ({n})" + "}"]
        if letter == "J":
            lines.append(r"\pubhint{JIF: Clarivate two-year Journal Impact Factor (JCR 2025), shown where the journal has one.}")
        lines.append(r"\begin{publist}")
        for i, p in enumerate(items):
            labels[p["key"]] = f"{letter}{n - i}"
            lines.append(entry(p, labels[p["key"]], jif(p)))
        lines.append(r"\end{publist}")
        blocks.append("\n".join(lines))
    # Selected publications: the papers marked `selected: true` on the website, plus EXTRA_SELECTED.
    # Each keeps its label from the full list.
    chosen = newest_first(p for p in listed if p.get("selected") or p["key"] in EXTRA_SELECTED)
    selected = "\n".join([r"\begin{publist}"] + [entry(p, labels[p["key"]], jif(p)) for p in chosen]
                         + [r"\end{publist}"])
    counts = {k: sum(p["type"] == k for p in listed) for k in ("journal", "conference", "preprint")}
    updated = scholar["updated"]
    fields = {
        "SELECTED": selected,
        "PUBLICATIONS": "\n\n".join(blocks),
        "NEARLY": len(early), "EARLY_YEARS": f"{years[0]} to {years[-1]}",
        "NJ": counts["journal"], "NC": counts["conference"], "NP": counts["preprint"],
        "CITES": f"{scholar['citations']:,}", "H": scholar["h_index"], "I10": scholar["i10_index"],
        "SINCE_YEAR": scholar["since_year"], "CITES_SINCE": f"{scholar['citations_since']:,}",
        "H_SINCE": scholar["h_index_since"], "I10_SINCE": scholar["i10_index_since"],
        "SCHOLAR_DATE": updated.strftime("%-d %B %Y"), "MONTH": updated.strftime("%B %Y"),
    }
    body = (HERE / "cv_body.tex").read_text(encoding="utf-8")
    for k, v in fields.items():
        body = body.replace(f"%%{k}%%", str(v))
    (HERE / "cv.tex").write_text(body, encoding="utf-8")
    print(f"tools/cv/cv.tex: {counts}, {len(chosen)} selected, {len(early)} earlier")
    if "--pdf" in sys.argv:
        subprocess.run(["latexmk", "-pdf", "-interaction=nonstopmode", "-halt-on-error", "cv.tex"],
                       cwd=HERE, check=True, stdout=subprocess.DEVNULL)
        PDF_OUT.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(HERE / "cv.pdf", PDF_OUT)
        print(f"copied to {PDF_OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
