"""Render the v8 ScPCA held-out results as a standalone SVG (stdlib only).

Usage: python plot_results.py heldout_summary.tsv results.svg
"""
import argparse
import csv
import math
from pathlib import Path
from xml.etree import ElementTree as ET


LABELS = {
    "scfoundation": "scFoundation",
    "scfoundation_ft": "scFoundation FT",
    "scgpt": "scGPT",
    "scgpt_ft": "scGPT FT",
    "uce": "UCE",
    "transcriptformer": "TranscriptFormer",
    "geneformer": "Geneformer",
    "scimilarity": "SCimilarity",
}
METRICS = ("macro_f1", "macro_f1_ci95_low", "macro_f1_ci95_high",
           "accuracy", "coverage")


def read_rows(stream):
    reader = csv.DictReader(stream, delimiter="\t")
    if not {"model", *METRICS}.issubset(reader.fieldnames or []):
        raise ValueError("Missing model or metric columns")
    rows = {}
    for row in reader:
        model = row["model"]
        if model not in LABELS or model in rows:
            raise ValueError("Unexpected or duplicate model")
        values = tuple(float(row[key]) for key in METRICS)
        if not all(0 <= value <= 1 for value in values) or values[1] > values[2]:
            raise ValueError("Invalid score or confidence interval")
        rows[model] = values
    if rows.keys() != LABELS.keys():
        raise ValueError("Expected all eight v8 models")
    return sorted(rows.items(), key=lambda item: (-item[1][0], item[0]))


def render(rows):
    ink, muted, grid = "#172D40", "#465F71", "#DCE5EB"
    frozen, tuned = "#096C7C", "#B24A16"
    svg = ET.Element("svg", xmlns="http://www.w3.org/2000/svg",
                     width="1160", height="598", viewBox="0 0 1160 598", role="img")
    ET.SubElement(svg, "title").text = "Cell-level macro-F1 on ScPCA (v8)"
    ET.SubElement(svg, "desc").text = (
        "Eight models ranked by decreasing cell-level macro-F1. "
        "Circles indicate frozen models and diamonds indicate fine-tuned models. "
        "Horizontal lines show 95% confidence intervals."
    )
    canvas = ET.SubElement(svg, "g", {
        "font-family": "Arial, Helvetica, sans-serif",
        "style": "font-variant-numeric:tabular-nums",
    })

    def draw(tag, **attrs):
        return ET.SubElement(canvas, tag, {
            key.replace("_", "-"): str(value) for key, value in attrs.items()
        })

    def label(x, y, text, size=17, color=ink, weight=400, anchor="middle"):
        draw("text", x=x, y=y, font_size=size, fill=color,
             font_weight=weight, text_anchor=anchor).text = text

    def line(x1, y1, x2, y2, color=grid, width=1):
        draw("line", x1=x1, y1=y1, x2=x2, y2=y2, stroke=color, stroke_width=width)

    def interval(left, right, y, color):
        line(left, y, right, y, color, 2.5)
        for x in (left, right):
            line(x, y-6, x, y+6, color, 2)

    def marker(x, y, fine_tuned):
        if fine_tuned:
            draw("polygon", points=f"{x},{y-9} {x+9},{y} {x},{y+9} {x-9},{y}",
                 fill=tuned, stroke="white", stroke_width=1.5)
        else:
            draw("circle", cx=x, cy=y, r=7, fill=frozen, stroke="white", stroke_width=1.5)

    draw("rect", width=1160, height=598, fill="#FFFFFF")
    label(30, 45, "Cell-level macro-F1 on ScPCA", 30, ink, 700, "start")
    label(30, 77, "v8   ·   18,850 test cells   ·   13 held-out groups", 18, muted, 400, "start")
    marker(734, 56, False)
    label(751, 62, "Frozen", anchor="start")
    marker(843, 56, True)
    label(861, 62, "Fine-tuned", anchor="start")
    interval(991, 1033, 56, muted)
    label(1048, 62, "95% CI", anchor="start")

    # Keep the axis stable for v8, expanding if a rerun exceeds its bounds.
    low = min(55, 5 * math.floor(min(min(v[:3]) for _, v in rows) * 20))
    high = max(95, 5 * math.ceil(max(max(v[:3]) for _, v in rows) * 20))

    def x_pos(score):
        return round(242 + 460 * (100 * score - low) / (high - low), 2)

    draw("rect", x=18, y=101, width=1124, height=44, fill="#EEF3F6")
    for x, name in [(30, "Model"), (837, "Macro-F1 (95% CI)"),
                    (996, "Accuracy"), (1091, "Coverage")]:
        label(x, 129, name, 17, ink, 700, "start" if x == 30 else "middle")
    for i in range(len(rows)):
        if i % 2:
            draw("rect", x=18, y=145 + i*48, width=1124, height=48, fill="#F7F9FB")
    for tick in range(low, high + 1, 5 if high - low <= 45 else 10):
        x = x_pos(tick / 100)
        label(x, 129, f"{tick/100:.2f}", 16, muted)
        line(x, 145, x, 529)
    for i, (model, (score, lower, upper, accuracy, coverage)) in enumerate(rows):
        y = 169 + i*48
        fine_tuned = model.endswith("_ft")
        label(30, y+6, LABELS[model], 18, ink, 600, "start")
        interval(x_pos(lower), x_pos(upper), y, tuned if fine_tuned else frozen)
        marker(x_pos(score), y, fine_tuned)
        label(837, y+6, f"{score:.3f} ({lower:.3f}–{upper:.3f})", 18)
        label(996, y+6, f"{accuracy:.1%}", 18)
        label(1091, y+6, f"{coverage:.1%}", 18)
    line(18, 529, 1142, 529)
    label(30, 568, "95% confidence intervals use 5,000 patient-group bootstrap draws.",
          17, muted, 400, "start")
    label(1130, 568, "FT = fine-tuned", 17, muted, 400, "end")
    return ET.tostring(svg, encoding="unicode") + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("summary", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    with args.summary.open(encoding="utf-8-sig", newline="") as stream:
        result = render(read_rows(stream))
    args.output.write_text(result, encoding="utf-8")


if __name__ == "__main__":
    main()
