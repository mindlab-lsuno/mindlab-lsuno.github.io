"""Images for the ICLR 2027 highlight (home band, story page news/iclr-2027/ and two figure-strip cards).

Usage: python make_images.py SPEAR_PANEL_B FEDTAXO_FIG1 FEDTAXO_FIG1_LEFT_MID SITE_ROOT

Inputs are vector renders of the papers' own Figure 1, made outside this repository:
  SPEAR_PANEL_B          panel (b) of SPEAR Figure 1, rendered at 600 dpi from the paper PDF (1708 x 1547 px)
  FEDTAXO_FIG1           FedTaxo Figure 1 compiled from the paper's TikZ source at 720 dpi (3981 x 1753 px)
  FEDTAXO_FIG1_LEFT_MID  its left and middle columns at 760 dpi (2976 x 1850 px)
Cropping and resizing only; the figures themselves are not edited.

The link-preview card og-iclr-2027.jpg is og_card.html in this folder, rendered after this script has run:
  chrome-headless-shell --headless --force-device-scale-factor=2 --window-size=1200,630 --allow-file-access-from-files \
      --screenshot=og2x.png file://$PWD/tools/iclr2027/og_card.html
and then resized to 1200 x 630 (Lanczos) and saved as JPEG in assets/img/iclr2027/.
"""
import os, sys
from PIL import Image

SPEAR, FIG1, LM, SITE = sys.argv[1:5]
OUT = os.path.join(SITE, "assets/img/iclr2027")
GAL = os.path.join(SITE, "assets/img/gallery")
os.makedirs(OUT, exist_ok=True)


def rgb(path):
    im = Image.open(path)
    if im.mode in ("RGBA", "LA", "P"):
        im = im.convert("RGBA")
        bg = Image.new("RGBA", im.size, (255, 255, 255, 255))
        bg.alpha_composite(im)
        im = bg
    return im.convert("RGB")


def width(im, w):
    return im if im.width == w else im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)


def save_set(im, name, widths, jpg_w):
    """<name>-<w>.webp for each width and <name>.jpg as the fallback."""
    for w in widths:
        width(im, w).save(os.path.join(OUT, f"{name}-{w}.webp"), "WEBP", quality=90, method=6)
    width(im, jpg_w).save(os.path.join(OUT, f"{name}.jpg"), "JPEG", quality=90, optimize=True, progressive=True)
    print(name, im.size, "->", widths, "jpg", jpg_w)


def save_card(im, name, w):
    """Figure-strip card in the gallery format: <name>.webp (2x), -mid.webp (1.4x), -1x.webp and .jpg (1x)."""
    width(im, 2 * w).save(os.path.join(GAL, f"{name}.webp"), "WEBP", quality=88, method=6)
    width(im, round(1.4 * w)).save(os.path.join(GAL, f"{name}-mid.webp"), "WEBP", quality=88, method=6)
    width(im, w).save(os.path.join(GAL, f"{name}-1x.webp"), "WEBP", quality=88, method=6)
    width(im, w).save(os.path.join(GAL, f"{name}.jpg"), "JPEG", quality=90, optimize=True, progressive=True)
    print("card", name, "w", w, "h", round(im.height * w / im.width))


spear, fig1, lm = rgb(SPEAR), rgb(FIG1), rgb(LM)
save_set(spear, "spear-fig1b", (560, 840, 1120), 840)
save_set(fig1, "fedtaxo-fig1", (1200, 1800, 2400), 1600)
save_set(lm, "fedtaxo-fig1-lm", (640, 960, 1280), 960)
save_card(spear, "spear-draft-verify", 300)
# strip card: the "Private taxonomies" panel (bottom of the left column): four clients' labels for jays
x0, y0, x1, y1 = [int(v) for v in os.environ.get("TAXO_BOX", "0,0,0,0").split(",")]
if x1 > x0:
    save_card(fig1.crop((x0, y0, x1, y1)), "fedtaxo-private-labels", 300)
