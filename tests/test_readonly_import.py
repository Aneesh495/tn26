"""Packaging and output-path regressions independent of election datasets."""

import subprocess
import sys
from pathlib import Path


def test_config_import_never_creates_output_directories():
    root = Path(__file__).resolve().parents[1]
    result = subprocess.run(
        [
            sys.executable, "-c",
            "from pathlib import Path; from unittest.mock import patch; "
            "guard = patch.object(Path, 'mkdir', side_effect=PermissionError('read-only install')); "
            "guard.start(); import tn26.config as c; guard.stop(); "
            "assert c.DOCS_DIR.name == 'docs' and c.PLOTS_DIR.name == 'plots'",
        ],
        cwd=root,
        capture_output=True,
        text=True,
        timeout=10,
        check=False,
    )
    assert result.returncode == 0, result.stderr


def test_plot_writer_creates_custom_output_directory(tmp_path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import pandas as pd
    from tn26.visualization.maps_and_choropleths import RegionalSeatVisualizer

    class FixtureParser:
        def get_regional_breakdown(self):
            return pd.DataFrame({"Example bloc": [2, 4]}, index=["North", "South"])

    before = plt.get_fignums()
    destination = tmp_path / "new reports"
    plotter = RegionalSeatVisualizer(parser=FixtureParser(), output_dir=destination)
    assert not destination.exists()
    output = plotter.plot_regional_seat_breakdown("chart.png")
    assert output == destination / "chart.png"
    assert output.read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
    assert plt.get_fignums() == before


def test_chart_failure_preserves_previous_artifact(tmp_path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from unittest.mock import patch
    from tn26.visualization.style import save_figure

    target = tmp_path / "chart.png"
    target.write_bytes(b"previous chart")
    fig = plt.figure()

    def interrupted_write(path, **kwargs):
        Path(path).write_bytes(b"incomplete new chart")
        raise OSError("write interrupted")

    with patch.object(plt, "savefig", side_effect=interrupted_write):
        try:
            save_figure(target)
        except OSError as error:
            assert str(error) == "write interrupted"
        else:
            raise AssertionError("failed chart write was reported as success")
    assert target.read_bytes() == b"previous chart"
    assert not plt.fignum_exists(fig.number)
    assert list(tmp_path.iterdir()) == [target]


def test_chart_without_suffix_retains_default_format(tmp_path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from tn26.visualization.style import save_figure

    fig = plt.figure()
    plt.plot([0, 1], [1, 0])
    with plt.rc_context({"savefig.format": "png"}):
        save_figure(tmp_path / "chart")
    assert (tmp_path / "chart.png").read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
    assert not plt.fignum_exists(fig.number)
    assert len(list(tmp_path.iterdir())) == 1
