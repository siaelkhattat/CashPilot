from pathlib import Path

from cashpilot.treasury import aggregate_weekly
from cashpilot.visualization import write_history_svg
from tests.test_treasury import artificial_daily_facts


def test_history_svg_contains_source_context(tmp_path: Path) -> None:
    output = tmp_path / "history.svg"

    write_history_svg(aggregate_weekly(artificial_daily_facts()), output)

    content = output.read_text(encoding="utf-8")
    assert content.startswith("<svg")
    assert "USD millions" in content
    assert "no missing dates were filled" in content
