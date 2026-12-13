"""Build the paper-figure strip images from the arXiv figure renders (cropping and tiling only, no other edits).

Usage: python make_gallery.py ARXIV_FIGS_DIR SITE_IMG_DIR OUT_DIR
Writes OUT_DIR/<name>.webp (2x), <name>-1x.webp and <name>.jpg (1x) and prints the card sizes.
"""
import glob, os, sys
from PIL import Image

A, SITE, OUT = sys.argv[1:4]
os.makedirs(OUT, exist_ok=True)
fig = lambda aid, pat: Image.open(glob.glob(f"{A}/{aid}/render/*{pat}*.png")[0]).convert("RGB")
WHITE = (255, 255, 255)


def tile(panels, cols, gap):
    w, h = panels[0].size
    rows = (len(panels) + cols - 1) // cols
    c = Image.new("RGB", (cols * w + (cols - 1) * gap, rows * h + (rows - 1) * gap), WHITE)
    for i, p in enumerate(panels):
        c.paste(p.resize((w, h), Image.LANCZOS), ((i % cols) * (w + gap), (i // cols) * (h + gap)))
    return c


def center_crop(im, ratio):  # ratio = width / height
    w, h = im.size
    if w / h > ratio:
        nw = round(h * ratio); x = (w - nw) // 2; return im.crop((x, 0, x + nw, h))
    nh = round(w / ratio); y = (h - nh) // 2; return im.crop((0, y, w, y + nh))


cards = {}
# 1. Jackal robot inside a corrugated culvert (Edge-optimized VLMs, field test photo)
cards["culvert-robot"] = (center_crop(fig("2602.03742", "field_test"), 1.0), 352)
# 2. EfficientPENet: camera frame above the dense depth it predicts from sparse LiDAR
rgb, dep = fig("2604.18790", "s1_rgb"), fig("2604.18790", "s1_pred")
st = Image.new("RGB", (800, rgb.height + dep.height + 6), WHITE); st.paste(rgb, (0, 0)); st.paste(dep, (0, rgb.height + 6))
cards["efficientpenet-depth"] = (center_crop(st, 4 / 3), 320)
# 3. DeltaSeg: original images (left) and DeltaSeg predictions (right) for spalling, corrosion, vegetation
d = fig("2604.18745", "model_comparison_by_class")
cols = [(98, 661), (3009, 3571)]; rows = [(89, 650), (672, 1234), (1256, 1818)]
cards["deltaseg-masks"] = (tile([d.crop((c[0], r[0], c[1], r[1])) for r in rows for c in cols], 2, 14), 240)
# 4. FORTRESS predictions on CSDD (the site's existing overlay tiles: hole, fracture, joint, crack)
cards["fortress-csdd"] = (tile([Image.open(f"{SITE}/csdd-{n}.jpg").convert("RGB") for n in ("hole", "fracture", "joint", "crack")], 2, 8), 272)
# 5. KARMA: CCTV frame with tree roots (top) and the predicted root mask (bottom)
k = fig("2508.08186", "karma_defect_class_samples")
r = (2445, 3352)
cards["karma-roots"] = (tile([k.crop((30, r[0], 937, r[1])), k.crop((2840, r[0], 3747, r[1]))], 1, 12), 180)
# 6. Wave-model review: unstructured computational grid along a coastline (panel c)
g = fig("2511.21856", "grid_types")
cards["wave-unstructured-grid"] = (g.crop((42, 1652, 1196, 2918)), 272)
# 7. Two-dimensional turbulence, the kind of field SpectraNet forecasts (site simulation, tools/ns_vorticity.py)
cards["spectranet-turbulence"] = (center_crop(Image.open(f"{SITE}/vorticity.jpg").convert("RGB"), 4 / 5), 256)
# 8. DRACO-DehazeNet on O-HAZE: hazy input (left) and the DRACO output (right)
eps = lambda aid, n: Image.open(f"{A}/{aid}/eps_png/{n}_hi.png").convert("RGB")
dh = eps("2410.14595", "O-Haze_DRACO_2")
cards["draco-dehazing"] = (tile([dh.crop((57, 120, 760, 817)), dh.crop((1853, 1034, 2604, 1774))], 2, 12), 340)
# 9. ABHFA-Net Grad-CAM on AIDER: original (left) and ABHFA-Net attention (right) for collapsed building, fire, traffic accident
gc = eps("2510.18326", "GRADCAM_AIDER")
rows = [(100, 483), (513, 896), (1343, 1726)]
cards["abhfa-gradcam"] = (tile([gc.crop((x0, r[0], x1, r[1])) for r in rows for (x0, x1) in ((683, 1063), (2290, 2670))], 2, 10), 220)

for name, (im, w) in cards.items():
    h = round(w * im.height / im.width)
    big = im.resize((2 * w, 2 * h), Image.LANCZOS) if im.width >= 2 * w else im.resize((min(im.width, 2 * w), round(min(im.width, 2 * w) * im.height / im.width)), Image.LANCZOS)
    big.save(f"{OUT}/{name}.webp", quality=82, method=6)
    mw = round(1.4 * w)                                  # phones: 70% width at a ~2x pixel ratio
    im.resize((mw, round(mw * im.height / im.width)), Image.LANCZOS).save(f"{OUT}/{name}-mid.webp", quality=82, method=6)
    one = im.resize((w, h), Image.LANCZOS)
    one.save(f"{OUT}/{name}-1x.webp", quality=84, method=6)
    one.save(f"{OUT}/{name}.jpg", quality=84, optimize=True, progressive=True)
    print(f"{name}: w={w} h={h} 2x={big.size} src={im.size} "
          f"kb2x={os.path.getsize(f'{OUT}/{name}.webp')//1024} kb1x={os.path.getsize(f'{OUT}/{name}-1x.webp')//1024}")
