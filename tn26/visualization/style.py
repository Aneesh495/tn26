"""Academic publication plotting style definitions and aesthetic configurations."""
from pathlib import Path
from tempfile import TemporaryDirectory
import matplotlib.pyplot as plt
import seaborn as sns


def apply_academic_style() -> None:
    """Set rigorous publication-standard aesthetics for all figures."""
    plt.rcParams.update({
        "figure.dpi": 300,
        "savefig.dpi": 300,
        "font.family": "sans-serif",
        "font.sans-serif": ["Helvetica", "Arial", "DejaVu Sans"],
        "font.size": 10,
        "axes.titlesize": 12,
        "axes.titleweight": "bold",
        "axes.labelsize": 10,
        "axes.labelweight": "medium",
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.linewidth": 0.8,
        "xtick.labelsize": 9,
        "ytick.labelsize": 9,
        "legend.fontsize": 9,
        "legend.frameon": False,
        "figure.titlesize": 14,
        "figure.titleweight": "bold",
        "grid.color": "#E5E5E5",
        "grid.linestyle": "--",
        "grid.linewidth": 0.5,
    })
    sns.set_palette(["#C41E3A", "#003366", "#00873E", "#FF9933", "#8B0000", "#808080"])


def save_figure(output: Path) -> None:
    """Create the output folder only when a chart is about to be written."""
    try:
        output.parent.mkdir(parents=True, exist_ok=True)
        # Matplotlib appends the default format when no suffix is supplied.
        if not output.suffix:
            output = output.with_name(output.name + "." + plt.rcParams["savefig.format"])
        # Publish only after rendering succeeds; the temporary file is on the
        # same filesystem so replace is atomic, and failures leave no partial.
        with TemporaryDirectory(dir=output.parent) as folder:
            temporary = Path(folder) / output.name
            plt.savefig(temporary, dpi=300)
            temporary.replace(output)
    finally:
        plt.close()
