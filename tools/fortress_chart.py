"""Accuracy-against-size chart for the home page and the FORTRESS project page.

Data: Table I of Thrainer et al., "FORTRESS", IEEE TSMC 2026 (arXiv 2507.12675): segmentation models on the
Culvert-Sewer Defect Dataset (CSDD). x = parameters in millions (log scale), y = mean IoU with background.
Writes templates/_chart_fortress.svg, which the templates include inline so each point has a hover title.

    python3 tools/fortress_chart.py
"""
import math
from pathlib import Path

# model, params (M), GFLOPs, F1 (w/ bg), mean IoU (w/ bg)
ROWS = [
    ("U-Net", 31.04, 13.69, 0.754, 0.631),
    ("FPN", 21.20, 7.81, 0.768, 0.645),
    ("Att. U-Net", 31.40, 13.97, 0.788, 0.669),
    ("UNet++", 4.98, 6.46, 0.739, 0.613),
    ("BiFPN", 4.46, 17.76, 0.774, 0.654),
    ("UNet3+", 25.59, 33.04, 0.785, 0.666),
    ("UNeXt", 6.29, 1.16, 0.766, 0.643),
    ("EGE-UNet", 3.02, 0.31, 0.689, 0.551),
    ("Rolling UNet-L", 28.33, 8.22, 0.752, 0.625),
    ("HierarchicalViT U-Net", 14.58, 1.31, 0.540, 0.416),
    ("Swin-UNet", 14.50, 0.98, 0.710, 0.577),
    ("MobileUNETR", 12.71, 1.07, 0.747, 0.621),
    ("Segformer", 13.67, 0.78, 0.666, 0.531),
    ("FasterVit", 25.23, 1.57, 0.684, 0.552),
    ("U-KAN", 25.36, 1.73, 0.774, 0.653),
    ("SA-UNet", 7.86, 3.62, 0.788, 0.669),
    ("FORTRESS", 2.89, 1.17, 0.793, 0.677),
]
# labels placed by hand to avoid collisions: (dx, dy, anchor)
LABELS = {
    "FORTRESS": (0, -15, "middle"),
    "SA-UNet": (0, -12, "middle"),
    "Att. U-Net": (10, 4, "start"),
    "U-Net": (10, 5, "start"),
    "EGE-UNet": (10, 4, "start"),
    "HierarchicalViT U-Net": (-10, 4, "end"),
}

W, H = 560, 380
L, R, T, B = 58, 18, 22, 52          # plot margins
X0, X1 = math.log10(2), math.log10(70)
Y0, Y1 = 0.40, 0.70
INK, MUTED, RULE, PURPLE, GOLD, GREY = "#1e1b24", "#5e5a68", "#e3e0e9", "#461d7c", "#fdd023", "#a29bae"


def px(p):
    return L + (math.log10(p) - X0) / (X1 - X0) * (W - L - R)


def py(v):
    return T + (Y1 - v) / (Y1 - Y0) * (H - T - B)


out = [f'<svg class="chart" viewBox="0 0 {W} {H}" role="img" aria-labelledby="fc-title fc-desc" '
       f'xmlns="http://www.w3.org/2000/svg">',
       '<title id="fc-title">Accuracy against model size on CSDD</title>',
       '<desc id="fc-desc">Mean IoU against number of parameters for 17 segmentation models on the Culvert-Sewer '
       'Defect Dataset. FORTRESS has the highest mean IoU, 0.677, with 2.89 million parameters; the next best, '
       'SA-UNet and Attention U-Net, reach 0.669 with 7.86 and 31.40 million.</desc>',
       f'<g font-family="Source Sans 3, Source Sans Pro, Helvetica, Arial, sans-serif" font-size="13" fill="{MUTED}">']
for v in (0.40, 0.50, 0.60, 0.70):                       # recessive horizontal grid
    y = py(v)
    out.append(f'<line x1="{L}" x2="{W - R}" y1="{y:.1f}" y2="{y:.1f}" stroke="{RULE}" stroke-width="1"/>')
    out.append(f'<text x="{L - 8}" y="{y + 4:.1f}" text-anchor="end">{v:.2f}</text>')
for p in (2, 5, 10, 20, 50):                             # x ticks
    x = px(p)
    out.append(f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{H - B}" y2="{H - B + 5}" stroke="{MUTED}" stroke-width="1"/>')
    out.append(f'<text x="{x:.1f}" y="{H - B + 19}" text-anchor="middle">{p}</text>')
out.append(f'<line x1="{L}" x2="{W - R}" y1="{H - B}" y2="{H - B}" stroke="{MUTED}" stroke-width="1"/>')
out.append(f'<text x="{(L + W - R) / 2:.1f}" y="{H - 10}" text-anchor="middle">Parameters (millions, log scale)</text>')
out.append(f'<text transform="translate(15 {(T + H - B) / 2:.1f}) rotate(-90)" text-anchor="middle">Mean IoU</text>')
out.append(f'<text x="{L + 8}" y="{py(0.43):.1f}" font-size="12">Better: up and to the left</text>')
for name, p, g, f1, iou in sorted(ROWS, key=lambda r: r[0] == "FORTRESS"):   # FORTRESS drawn last, on top
    x, y = px(p), py(iou)
    tip = f"{name}: {p:.2f} M parameters, {g:.2f} GFLOPs, mean IoU {iou:.3f}, F1 {f1:.3f}"
    if name == "FORTRESS":
        out.append(f'<g class="pt"><title>{tip}</title><circle cx="{x:.1f}" cy="{y:.1f}" r="12" fill="transparent"/>'
                   f'<circle cx="{x:.1f}" cy="{y:.1f}" r="7" fill="{PURPLE}" stroke="{GOLD}" stroke-width="2.5"/></g>')
    else:
        out.append(f'<g class="pt"><title>{tip}</title><circle cx="{x:.1f}" cy="{y:.1f}" r="11" fill="transparent"/>'
                   f'<circle cx="{x:.1f}" cy="{y:.1f}" r="5" fill="{GREY}" stroke="#fff" stroke-width="2"/></g>')
    if name in LABELS:
        dx, dy, anchor = LABELS[name]
        weight = ' font-weight="700"' if name == "FORTRESS" else ""
        fill = INK if name == "FORTRESS" else MUTED
        out.append(f'<text x="{x + dx:.1f}" y="{y + dy:.1f}" text-anchor="{anchor}" fill="{fill}"{weight}>{name}</text>')
out.append("</g></svg>")
dest = Path(__file__).resolve().parent.parent / "templates" / "_chart_fortress.svg"
dest.write_text("\n".join(out) + "\n")

# data table for the page (screen readers and anyone who wants the numbers)
rows = "".join(f"<tr><th scope=\"row\">{n}</th><td>{p:.2f}</td><td>{g:.2f}</td><td>{iou:.3f}</td><td>{f1:.3f}</td></tr>"
               for n, p, g, f1, iou in sorted(ROWS, key=lambda r: -r[4]))
(dest.parent / "_chart_fortress_table.html").write_text(
    '<table class="data"><thead><tr><th scope="col">Model</th><th scope="col">Params (M)</th><th scope="col">GFLOPs</th>'
    f'<th scope="col">Mean IoU</th><th scope="col">F1</th></tr></thead><tbody>{rows}</tbody></table>\n')
print("wrote", dest)
