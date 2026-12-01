
from pathlib import Path
import json

import matplotlib.pyplot as plt
import pandas as pd


REPORT = Path("reports/day07/xai_demo.json")
OUTPUT = Path("reports/day07/visualizations")

if not REPORT.exists():
    raise FileNotFoundError(f"Missing XAI report: {REPORT}")

OUTPUT.mkdir(parents=True, exist_ok=True)

data = json.loads(REPORT.read_text(encoding="utf-8"))

for method in ("shap", "lime"):
    explanation = data["explanations"][method]
    contributions = explanation["contributions"]

    if not contributions:
        raise ValueError(f"No contributions found for {method}.")

    series = pd.Series(contributions, dtype=float).sort_values()

    fig, ax = plt.subplots(figsize=(10, 5))

    bars = ax.barh(
        series.index,
        series.values,
    )

    ax.axvline(0, linewidth=0.8)
    ax.set_title(
        f"{method.upper()} Feature Contributions\n"
        "Synthetic WealthPilot AI Demonstration"
    )
    ax.set_xlabel("Contribution to model prediction")
    ax.set_ylabel("Feature")

    for bar, value in zip(bars, series.values):
        offset = 0.003 if value >= 0 else -0.003
        alignment = "left" if value >= 0 else "right"

        ax.text(
            value + offset,
            bar.get_y() + bar.get_height() / 2,
            f"{value:.5f}",
            va="center",
            ha=alignment,
        )

    fig.tight_layout()

    output_file = OUTPUT / f"{method}_feature_contributions.png"

    fig.savefig(
        output_file,
        dpi=200,
        bbox_inches="tight",
    )

    plt.close(fig)

    print(f"Generated: {output_file}")

print("\nXAI visualisation completed.")
print("Data provenance:", data["provenance"])
