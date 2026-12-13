"""Download arXiv sources (each into its own folder), render every figure, and build one numbered contact sheet per paper.

Usage: python -I fetch_sheets.py OUTDIR ID [ID ...]
"""
import io, os, sys, tarfile, gzip, time, urllib.request
import fitz
from PIL import Image, ImageDraw

out = sys.argv[1]
ids = sys.argv[2:]
UA = {"User-Agent": "Mozilla/5.0 (lab-site figure check)"}
EXT = (".png", ".jpg", ".jpeg", ".pdf", ".eps")
GS = os.environ.get("GS", "gs")
import subprocess, tempfile

for k, aid in enumerate(ids):
    d = os.path.join(out, aid.replace("/", "_"))
    src = os.path.join(d, "src")
    os.makedirs(src, exist_ok=True)
    tgz = os.path.join(d, "src.tgz")
    if not os.path.exists(tgz):
        if k:
            time.sleep(4)
        with urllib.request.urlopen(urllib.request.Request("https://arxiv.org/e-print/" + aid, headers=UA), timeout=120) as r:
            open(tgz, "wb").write(r.read())
    try:
        with tarfile.open(tgz) as t:
            for m in t.getmembers():
                if m.isfile() and m.name.lower().endswith(EXT) and ".." not in m.name and not m.name.startswith("/"):
                    t.extract(m, src, filter="data")
    except tarfile.ReadError:
        pass  # single-file submission (plain gzip TeX): no figures
    files = sorted(os.path.join(r, f) for r, _, fs in os.walk(src) for f in fs if f.lower().endswith(EXT))
    thumbs = []
    rend = os.path.join(d, "render"); os.makedirs(rend, exist_ok=True)
    for i, f in enumerate(files):
        try:
            if f.lower().endswith(".eps"):
                tmp = os.path.join(d, "eps_tmp.png")
                subprocess.run([GS, "-q", "-dSAFER", "-dBATCH", "-dNOPAUSE", "-dEPSCrop", "-sDEVICE=png16m", "-r150",
                                "-dTextAlphaBits=4", "-dGraphicsAlphaBits=4", "-sOutputFile=" + tmp, f], timeout=90, check=True,
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                im = Image.open(tmp).convert("RGB")
            elif f.lower().endswith(".pdf"):
                doc = fitz.open(f); pg = doc[0]
                zoom = min(4.0, 1600 / max(pg.rect.width, 1))
                pix = pg.get_pixmap(matrix=fitz.Matrix(zoom, zoom), alpha=False)
                im = Image.open(io.BytesIO(pix.tobytes("png"))).convert("RGB")
            else:
                im = Image.open(f).convert("RGB")
        except Exception as e:  # noqa
            continue
        name = f"{i:02d}_" + os.path.basename(f).rsplit(".", 1)[0] + ".png"
        im.save(os.path.join(rend, name))
        t = im.copy(); t.thumbnail((300, 220))
        thumbs.append((i, os.path.relpath(f, src), im.size, t))
    if not thumbs:
        print(aid, "no figures"); continue
    cols = 4; rows = (len(thumbs) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * 310, rows * 250), "white"); dr = ImageDraw.Draw(sheet)
    for j, (i, rel, size, t) in enumerate(thumbs):
        x, y = (j % cols) * 310 + 5, (j // cols) * 250 + 5
        sheet.paste(t, (x, y)); dr.text((x, y + 224), f"{i}: {rel[:34]} {size[0]}x{size[1]}", fill="black")
    sheet.save(os.path.join(out, f"sheet_{aid}.png"))
    print(aid, len(thumbs), "figures")
