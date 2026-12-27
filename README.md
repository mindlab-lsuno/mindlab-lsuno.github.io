# MiND Lab website

Source for the website of the Machine Intelligence & Neural Discovery Lab (MiND Lab),
Department of Computer Science, LSU New Orleans.

Live site: https://mindlab-lsuno.github.io/

## Editing content

All text lives in `_data/`. Edit a file, commit it to `main`, then run `./deploy.sh`. The
script builds the site and pushes the result to the `gh-pages` branch, which GitHub Pages serves.

| File | What it holds |
| --- | --- |
| `_data/news.yml` | News items, newest first. `date` is `YYYY-MM` or `YYYY`. The home page shows the first six. |
| `_data/people.yml` | Director profile, current members, alumni, mentees and collaborators. Add new students under `members`. |
| `_data/publications.yml` | One entry per paper. Set `selected: true` to show a paper on the home page. |
| `_data/citations.yml` | Google Scholar citation counts per Scholar entry, shown as "Cited by" under each paper. Written by `tools/scholar_counts.py`; a paper's `scholar` field in `publications.yml` links it to its entries. |
| `_data/journals.yml` | Clarivate Journal Impact Factor for each journal, keyed by the `venue` text in `publications.yml`. Update each July after the June release. |
| `_data/research.yml` | The four research areas. `papers` lists BibTeX keys from `publications.yml`. |
| `_data/teaching.yml` | Courses. |
| `_data/site.yml` | Lab name, address, navigation, topic labels, and the director's title line. |
| `_data/highlight.yml` | A highlighted story: a line under the header and a purple band on the home page, and its own page at `news/<id>/`. Set `show: false` to take it off the home page; the page stays. Images come from `tools/iclr2027/make_images.py`. |

Adding a publication: copy an existing entry in `publications.yml` and fill in `title`, `authors`,
`year`, `type` (`journal`, `conference`, `preprint`, `thesis` or `report`), `venue`, a short `short`
badge such as `IEEE TSMC`, a unique `key`, and whichever of `doi`, `arxiv`, `url` and `code` apply.
Take the title, venue and pages from the publisher or Crossref record, not from Google Scholar.
BibTeX is generated from these fields.

## CV

Dr. Ferdaus's CV is served at `assets/cv/md-meftahul-ferdaus-cv.pdf` and linked from the People page. Its source is
in `tools/cv/`: `cv_body.tex` holds the hand-written sections (appointments, education, awards, funding, teaching,
students, service), and `make_cv.py` adds the Google Scholar figures from `_data/scholar.yml` and the publication
lists from `_data/publications.yml`. Selected Publications near the front shows the papers marked `selected: true`
plus the keys in `EXTRA_SELECTED` in `make_cv.py`; papers marked `earlier: true` are grouped at the end of the full
list. To refresh it after editing either, run (needs pdflatex and latexmk):

```bash
python3 tools/cv/make_cv.py --pdf    # writes tools/cv/cv.tex and copies the PDF to assets/cv/
```

Then commit the new PDF.

## Building locally

```bash
pip install -r requirements.txt
python3 build.py                     # writes _site/
python3 -m http.server -d _site 8000 # open http://localhost:8000
```

## Layout and images

* `templates/` holds the Jinja2 page templates and `assets/css/main.css` the styles. Colours follow the
  LSU New Orleans brand guide.
* The vorticity field on the home and research pages is a real simulation of decaying two-dimensional
  turbulence produced by `tools/ns_vorticity.py`.
* The four CCTV frames on the research page are FORTRESS predictions on the Culvert-Sewer Defect Dataset,
  from Thrainer et al., *IEEE Transactions on Systems, Man, and Cybernetics: Systems*, 2026.

## Automatic deploys (optional)

`tools/github-pages-workflow.yml` is a GitHub Actions workflow that rebuilds the site on every
push, so edits made on github.com go live without running `deploy.sh`. To use it:

1. Move it to `.github/workflows/pages.yml` and push. Pushing workflow files needs a token with the
   `workflow` scope (`gh auth refresh -h github.com -s workflow`), or create the file in the GitHub web editor.
2. In the repository settings under Pages, set the source to "GitHub Actions".

## Moving the site

If the repository is renamed, transferred to a lab organization, or given a custom domain, update
`url` and `baseurl` in `_data/site.yml`.

Logo

The lab logo files are in assets/img/. In each one the M of MiND Lab is the Source Serif M with one gold node at its vertex, as in the site header and footer. Use mind-lab-logo.svg (horizontal) on light backgrounds, mind-lab-logo-reverse.svg on purple or dark backgrounds, mind-lab-logo-stacked.svg where space is square, mind-lab-mark-outline.svg (the M alone, purple) on light backgrounds, mind-lab-mark-reverse.svg (the M alone, white) on purple, and mind-lab-mark.svg (with the purple square) only for icons and avatars. PNG copies (mind-lab-logo.png, mind-lab-mark-512.png) are there for slides and documents. Colours: purple #461D7C, gold #FDD023. The palette is defined at the top of assets/css/main.css. Text in the logo files is outlined, so they need no fonts. In the header and footer the M is ordinary text and the node is drawn in CSS (.wm-initial::after in main.css), so no image is loaded.

## Figure strip on the home page

The strip under "Research directions" shows one figure from each of several papers and drifts slowly to the left. It
pauses on hover, on keyboard focus and with its Pause button. For visitors who ask for reduced motion it is a still row
that scrolls sideways, and its images load only when the strip comes near the screen.

Cards are listed in `_data/gallery.yml` (image name, card size, caption, paper key). To add one:

1. Render the figures of a paper's arXiv source: `python3 -I tools/gallery/fetch_sheets.py OUTDIR ARXIV_ID`
   (needs PyMuPDF and Pillow; set `GS=/path/to/gs` so EPS figures are rendered with Ghostscript).
   `make_gallery.py` takes the first batch folder, the site image folder, an output folder and, optionally,
   a folder of high-resolution renders for the second batch of cards.
2. Add a crop to `tools/gallery/make_gallery.py`, run it, and copy the four files it writes
   (`name.webp`, `name-mid.webp`, `name-1x.webp`, `name.jpg`) into `assets/img/gallery/`.
3. Add an entry to `_data/gallery.yml`. Crop and tile only; do not edit the content of a figure.
