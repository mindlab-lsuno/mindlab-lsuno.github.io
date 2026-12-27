#!/usr/bin/env python3
"""Build the MiND Lab website.

    python3 build.py            # writes the site to _site/
    python3 -m http.server -d _site 8000

Content lives in _data/*.yml, page layout in templates/, styles and scripts in assets/.
GitHub Actions runs this script on every push to main and publishes _site/ to GitHub Pages.
"""
import hashlib
import datetime as dt
import html
import re
import shutil
from pathlib import Path

import yaml
from jinja2 import Environment, FileSystemLoader, StrictUndefined
from markupsafe import Markup

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "_site"
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()


def load(name):
    with open(ROOT / "_data" / f"{name}.yml", encoding="utf-8") as f:
        return yaml.safe_load(f)


def fmt_date(value):
    """'2026-03' -> 'Mar 2026', '2025' -> '2025'."""
    s = str(value)
    m = re.fullmatch(r"(\d{4})-(\d{1,2})", s)
    return f"{MONTHS[int(m.group(2)) - 1]} {m.group(1)}" if m else s


def authors_html(names, director):
    out = []
    for n in names:
        e = html.escape(n)
        out.append(f'<span class="me">{e}</span>' if n == director else e)
    if len(out) > 2:
        s = ", ".join(out[:-1]) + ", and " + out[-1]
    else:
        s = " and ".join(out)
    return Markup(s)


def latex_escape(s):
    s = html.unescape(s)
    for a, b in (("\\", r"\textbackslash{}"), ("&", r"\&"), ("%", r"\%"), ("_", r"\_"), ("#", r"\#")):
        s = s.replace(a, b)
    return s.replace("–", "--").replace("—", "---")


def authors_short_html(names, director, keep=4):
    """Long author lists on the home page: first `keep` authors, the director if later, then 'et al.'."""
    if len(names) <= keep + 2:
        return authors_html(names, director)
    shown = list(names[:keep])
    gap = False
    if director in names and director not in shown:
        gap = names.index(director) > keep
        shown.append(director)
    out = []
    for i, n in enumerate(shown):
        e = html.escape(n)
        if gap and i == len(shown) - 1:
            out.append("&hellip;")
        out.append(f'<span class="me">{e}</span>' if n == director else e)
    return Markup(", ".join(out) + ", et al.")

def bibtex(p):
    kind = p["type"]
    entry = {"journal": "article", "preprint": "article", "conference": "inproceedings",
             "report": "techreport", "thesis": "phdthesis" if p.get("thesis") == "phd" else "mastersthesis"}[kind]
    fields = [("title", "{" + latex_escape(p["title"]) + "}"), ("author", " and ".join(latex_escape(a) for a in p["authors"]))]
    venue = latex_escape(p["venue"])
    if kind in ("journal", "preprint"):
        fields.append(("journal", venue))
    elif kind == "conference":
        fields.append(("booktitle", venue))
    elif kind == "thesis":
        fields.append(("school", venue.split(", ", 1)[-1]))
    else:
        fields.append(("institution", venue))
    for k in ("volume", "issue", "pages"):
        if p.get(k):
            fields.append(("number" if k == "issue" else k, latex_escape(str(p[k]))))
    fields.append(("year", str(p["year"])))
    if p.get("doi"):
        fields.append(("doi", p["doi"]))
    if p.get("arxiv"):
        fields.append(("eprint", p["arxiv"]))
        fields.append(("archivePrefix", "arXiv"))
    body = ",\n".join(f"  {k} = {{{v}}}" for k, v in fields)
    return f"@{entry}{{{p['key']},\n{body}\n}}"


def venue_line(p):
    parts = [f"<em>{html.escape(html.unescape(p['venue']))}</em>"]
    vol = p.get("volume")
    if vol:
        v = f"vol. {vol}"
        if p.get("issue"):
            v += f", no. {p['issue']}"
        parts.append(v)
    if p.get("pages"):
        pg = str(p["pages"])
        parts.append(("pp. " if "–" in pg else "art. ") + pg)
    parts.append(str(p["year"]))
    return Markup(", ".join(parts))


def structured_data(site, people, built):
    """JSON-LD for search engines: the lab (home page) and the director (People page)."""
    import json
    base = site["url"].rstrip("/") + site["baseurl"]
    d = people["director"]
    same_as = [l["url"] for l in d.get("links", []) if l["url"].startswith("http")]
    dept = {"@type": "EducationalOrganization", "name": f'{site["department"]}, {site["university"]}',
            "url": site["department_url"],
            "parentOrganization": {"@type": "CollegeOrUniversity", "name": site["university"],
                                   "url": site["university_url"]}}
    person = {"@type": "Person", "@id": base + "people/#director", "name": d["name"],
              "jobTitle": [d.get("role", "Lab Director"), html.unescape(site["director_title"])],
              "url": base + "people/", "image": base + "assets/img/" + d["photo"],
              "email": "mailto:" + site["email"], "affiliation": dept, "worksFor": {"@id": base + "#lab"},
              "sameAs": same_as}
    street, city_line = site["address"][2], site["address"][3]            # "2000 Lakeshore Drive", "New Orleans, LA 70148, USA"
    city, rest = city_line.split(",", 1)
    region, postcode = rest.strip().split(",")[0].split()
    lab = {"@type": "ResearchOrganization", "@id": base + "#lab", "name": site["name"],
           "alternateName": [html.unescape(site["full_name"]), f'{site["name"]}, {site["university"]}'],
           "url": base, "logo": base + "assets/img/mind-lab-mark-512.png", "image": base + "assets/img/og-image.jpg",
           "description": " ".join(site["description"].split()), "email": site["email"],
           "address": {"@type": "PostalAddress", "streetAddress": street, "addressLocality": city.strip(),
                       "addressRegion": region, "postalCode": postcode, "addressCountry": "US"},
           "parentOrganization": dept, "employee": {"@id": person["@id"]},
           "sameAs": ["https://github.com/mindlab-lsuno"]}
    website = {"@type": "WebSite", "@id": base + "#website", "name": site["name"],
               "alternateName": html.unescape(site["full_name"]), "url": base, "publisher": {"@id": base + "#lab"}}
    profile = {"@type": "ProfilePage", "url": base + "people/", "dateModified": built.isoformat(),
               "mainEntity": person, "isPartOf": {"@id": base + "#website"}}
    dump = lambda graph: json.dumps({"@context": "https://schema.org", "@graph": graph},
                                    ensure_ascii=False, indent=1).replace("</", "<\\/")
    return {"home": dump([lab, website, dict(person, **{"@id": person["@id"]})]),
            "people": dump([profile, {"@type": "ResearchOrganization", "@id": base + "#lab", "name": site["name"],
                                      "url": base}])}


def main():
    site = load("site")
    pubs = load("publications")
    news = load("news")
    research = load("research")
    people = load("people")
    teaching = load("teaching")
    code = load("code")
    projects = load("projects")
    gallery = load("gallery")
    highlight = load("highlight")

    citations = load("citations")
    journals = load("journals")
    unused = set(journals) - {p["venue"] for p in pubs if p["type"] == "journal"}
    if unused:
        print(f"journals.yml: no journal paper has venue {sorted(unused)}")

    by_key = {p["key"]: p for p in pubs}
    for p in pubs:
        for k in ("doi", "arxiv", "code", "pdf", "short", "volume", "issue", "pages", "url"):
            p.setdefault(k, "")
        p.setdefault("tags", [])
        p.setdefault("selected", False)
        p.setdefault("earlier", False)
        p["bibtex"] = bibtex(p)
        # "Cited by": sum of the paper's Scholar entries; the link goes to the entry with the most citations.
        ids = p.get("scholar") or []
        ids = [i for i in ([ids] if isinstance(ids, str) else ids) if i in citations["counts"]]
        p["cites"] = sum(citations["counts"][i] for i in ids)
        top = max(ids, key=lambda i: citations["counts"][i]) if ids else ""
        p["cites_url"] = ("https://scholar.google.com/citations?view_op=view_citation&amp;hl=en&amp;user=1IOdoKAAAAAJ"
                          f"&amp;citation_for_view=1IOdoKAAAAAJ:{top}") if top else ""
        p["cites_date"] = citations["updated"].strftime("%-d %B %Y")
        p["jif"] = journals.get(p["venue"]) if p["type"] == "journal" else None
    for area in research:
        area.setdefault("figure", None)
        missing = [k for k in area["papers"] if k not in by_key]
        if missing:
            raise SystemExit(f"research.yml: unknown publication keys {missing}")
        area["paper_list"] = [by_key[k] for k in area["papers"]]
        area.setdefault("projects", [])
        area.setdefault("resources", [])
    areas = {a["id"]: a for a in research}
    for pr in projects:
        if pr["paper"] not in by_key:
            raise SystemExit(f"projects.yml: unknown publication key {pr['paper']}")
        if pr["area"] not in areas:
            raise SystemExit(f"projects.yml: unknown research area {pr['area']}")
        pr["pub"] = by_key[pr["paper"]]
        pr["area_obj"] = areas[pr["area"]]
        for k in ("featured", "figure", "figure_note", "data", "links"):
            pr.setdefault(k, [] if k in ("figure", "data", "links") else None)
    proj_ids = {pr["id"] for pr in projects}
    for area in research:
        for item in area["projects"]:
            if item.get("project") and item["project"] not in proj_ids:
                raise SystemExit(f"research.yml: unknown project {item['project']}")
    for item in code["software"] + code["datasets"]:
        missing = [k for k in item.get("papers", []) if k not in by_key]
        if missing:
            raise SystemExit(f"code.yml: unknown publication keys {missing}")
        item["paper_list"] = [by_key[k] for k in item.get("papers", [])]

    for hp in highlight["papers"]:
        if hp["pub"] not in by_key:
            raise SystemExit(f"highlight.yml: unknown publication key {hp['pub']}")
        hp["paper"] = by_key[hp["pub"]]
        for k in ("figure", "card"):
            img = ROOT / "assets/img" / highlight["img_dir"] / f"{hp[k]['img']}.jpg"
            missing = [w for w in hp[k]["widths"] if not img.with_name(f"{hp[k]['img']}-{w}.webp").exists()]
            if not img.exists() or missing:
                raise SystemExit(f"highlight.yml: missing image files for {hp[k]['img']} (run tools/iclr2027/make_images.py)")

    years = sorted({p["year"] for p in pubs if not p.get("earlier")}, reverse=True)
    main_pubs = [p for p in pubs if not p.get("earlier")]
    earlier = [p for p in pubs if p.get("earlier")]
    counts = {
        "all": len(pubs),
        "journal": sum(p["type"] == "journal" for p in pubs),
        "conference": sum(p["type"] == "conference" for p in pubs),
        "preprint": sum(p["type"] == "preprint" for p in pubs),
        "thesis": sum(p["type"] == "thesis" for p in pubs),
        "report": sum(p["type"] == "report" for p in pubs),
    }

    env = Environment(loader=FileSystemLoader(ROOT / "templates"), autoescape=False,
                      undefined=StrictUndefined, trim_blocks=True, lstrip_blocks=True)
    env.filters["date"] = fmt_date
    env.filters["authors"] = lambda names: authors_html(names, site["director"])
    env.filters["authors_short"] = lambda names: authors_short_html(names, site["director"])
    env.filters["venue"] = venue_line

    def initials(person):
        if person.get("initials"):
            return person["initials"]
        words = [w for w in re.sub(r"[^\w\s.-]", "", html.unescape(person["name"])).split() if w.rstrip(".") not in ("Md", "Dr")]
        return (words[0][0] + (words[-1][0] if len(words) > 1 else "")).upper()
    env.filters["initials"] = initials
    env.filters["e"] = lambda s: Markup(html.escape(html.unescape(str(s))))

    built = dt.date.today()
    # Footer "Connect with Us" icons come from the director's links in people.yml, in this order.
    footer_order = ["Google Scholar", "ORCID", "LinkedIn", "ResearchGate", "GitHub", "Personal website", "Email"]
    links = people["director"]["links"]
    connect = sorted(links, key=lambda l: footer_order.index(l["label"]) if l["label"] in footer_order else len(footer_order))
    # Short content hashes added to the CSS and JS links, so a page never mixes a new script with a cached old stylesheet.
    asset_v = {k: hashlib.sha1((ROOT / p).read_bytes()).hexdigest()[:8]
               for k, p in (("css", "assets/css/main.css"), ("js", "assets/js/site.js"))}
    scholar = load("scholar")
    scholar["updated_str"] = scholar["updated"].strftime("%-d %B %Y")
    scholar["jcr_years"] = sorted({j["jcr"] for j in journals.values()})
    env.filters["num"] = lambda n: f"{n:,}"
    common = dict(site=site, built=built, built_str=built.strftime("%-d %B %Y"), year=built.year, connect=connect,
                  asset_v=asset_v, scholar=scholar)

    by_key_all = {p["key"]: p for p in pubs}
    for g in gallery:
        if g["paper"] not in by_key_all:
            raise SystemExit(f"gallery.yml: unknown publication key {g['paper']}")
        if not (ROOT / "assets/img/gallery" / f"{g['img']}.webp").exists():
            raise SystemExit(f"gallery.yml: missing image assets/img/gallery/{g['img']}.webp")
        p = by_key_all[g["paper"]]
        g["venue"] = f"{p.get('short') or p['venue']} {p['year']}"
        g.setdefault("link", "")
        g["url"] = p.get("url", "")
    ld = structured_data(site, people, built)
    pages = {
        "index.html": ("index.html", dict(news=news[:4], research=research, gallery=gallery, highlight=highlight,
                                          featured=[pr for pr in projects if pr["featured"]][:3],
                                          selected=[p for p in pubs if p.get("selected")][:site.get("home_selected", 5)])),
        "research/index.html": ("research.html", dict(research=research)),
        "projects/index.html": ("projects.html", dict(projects=projects)),
        "people/index.html": ("people.html", dict(people=people)),
        "publications/index.html": ("publications.html", dict(years=years, pubs=main_pubs, earlier=earlier,
                                                               counts=counts)),
        "code/index.html": ("code.html", dict(code=code)),
        "teaching/index.html": ("teaching.html", dict(teaching=teaching)),
        "news/index.html": ("news.html", dict(news=news)),
        "join/index.html": ("join.html", dict()),
        "404.html": ("404.html", dict()),
    }
    for pr in projects:
        pages[f"projects/{pr['id']}/index.html"] = ("project.html", dict(pr=pr))
    pages[f"news/{highlight['id']}/index.html"] = ("highlight.html", dict(hl=highlight))

    pages["index.html"][1]["jsonld"] = ld["home"]
    pages["people/index.html"][1]["jsonld"] = ld["people"]

    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()
    for out_path, (tpl, ctx) in pages.items():
        depth = out_path.count("/")
        root = site["baseurl"] if out_path == "404.html" else "../" * depth
        page = "home" if out_path == "index.html" else out_path.split("/")[0].replace(".html", "")
        text = env.get_template(tpl).render(root=root, page=page, **common, **ctx)
        text = text.replace("{root}", root)          # placeholder usable inside YAML text
        dest = OUT / out_path
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(text, encoding="utf-8")

    shutil.copytree(ROOT / "assets", OUT / "assets")
    (OUT / ".nojekyll").write_text("")
    for f in ROOT.glob("google*.html"):          # Google Search Console ownership file; keep it
        shutil.copy(f, OUT / f.name)
    base = site["url"].rstrip("/") + site["baseurl"]
    urls = [base] + [base + p.split("index.html")[0] for p in pages if p.endswith("/index.html")]
    sm = "\n".join(f"  <url><loc>{u}</loc><lastmod>{built.isoformat()}</lastmod></url>" for u in urls)
    (OUT / "sitemap.xml").write_text(
        f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{sm}\n</urlset>\n')
    (OUT / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {base}sitemap.xml\n")
    print(f"Built {len(pages)} pages, {len(pubs)} publications -> {OUT}")


if __name__ == "__main__":
    main()
