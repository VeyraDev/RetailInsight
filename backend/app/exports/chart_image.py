import base64
import io
from pathlib import Path

import matplotlib
import matplotlib.pyplot as plt
import numpy as np

matplotlib.use("Agg")

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False


def chart_data_to_png_bytes(chart_data: dict) -> bytes:
    buf = io.BytesIO()
    chart_type = chart_data.get("chart_type", "bar")
    fig, ax = plt.subplots(figsize=(8, 4.5), dpi=120)

    if chart_type == "heatmap" and chart_data.get("matrix"):
        matrix = np.array(chart_data["matrix"])
        labels = chart_data.get("labels", [])
        im = ax.imshow(matrix, cmap="RdYlGn", vmin=-1, vmax=1)
        ax.set_xticks(range(len(labels)))
        ax.set_yticks(range(len(labels)))
        ax.set_xticklabels(labels, rotation=35, ha="right", fontsize=8)
        ax.set_yticklabels(labels, fontsize=8)
        fig.colorbar(im, ax=ax, fraction=0.046)
    elif chart_type == "pie":
        categories = chart_data.get("categories", [])
        values = (chart_data.get("series") or [{}])[0].get("data", [])
        ax.pie(values, labels=categories, autopct="%1.1f%%", textprops={"fontsize": 8})
    elif chart_type == "scatter":
        pts = (chart_data.get("series") or [{}])[0].get("data", [])
        if pts:
            xs = [p[0] for p in pts]
            ys = [p[1] for p in pts]
            ax.scatter(xs, ys, alpha=0.6, s=12, c="#2d5a3d")
        ax.set_xlabel(chart_data.get("x_axis_name", ""))
        ax.set_ylabel(chart_data.get("y_axis_name", ""))
    elif chart_type == "histogram":
        categories = chart_data.get("categories", [])
        values = (chart_data.get("series") or [{}])[0].get("data", [])
        ax.bar(range(len(categories)), values, color="#2d5a3d", alpha=0.85)
        ax.set_xticks(range(len(categories)))
        ax.set_xticklabels(categories, rotation=35, ha="right", fontsize=7)
        ax.set_xlabel(chart_data.get("x_axis_name", ""))
        ax.set_ylabel(chart_data.get("y_axis_name", "频数"))
    else:
        categories = chart_data.get("categories", [])
        series_list = chart_data.get("series") or []
        x = np.arange(len(categories))
        width = 0.8 / max(1, len(series_list))
        for i, s in enumerate(series_list):
            offset = (i - len(series_list) / 2 + 0.5) * width
            data = s.get("data", [])
            if chart_type == "line":
                ax.plot(x + offset, data, marker="o", label=s.get("name", ""))
            else:
                ax.bar(x + offset, data, width=width, label=s.get("name", ""))
        ax.set_xticks(x)
        ax.set_xticklabels(categories, rotation=35, ha="right", fontsize=8)
        ax.set_ylabel(chart_data.get("y_axis_name", ""))
        if len(series_list) > 1:
            ax.legend(fontsize=8)

    title = chart_data.get("title", "图表")
    ax.set_title(title, fontsize=11, color="#2d5a3d")
    fig.tight_layout()
    fig.savefig(buf, format="png", bbox_inches="tight")
    plt.close(fig)
    buf.seek(0)
    return buf.read()


def chart_data_to_base64(chart_data: dict) -> str:
    raw = chart_data_to_png_bytes(chart_data)
    return base64.b64encode(raw).decode("ascii")


def save_chart_png(chart_data: dict, out_path: Path) -> None:
    out_path.write_bytes(chart_data_to_png_bytes(chart_data))
