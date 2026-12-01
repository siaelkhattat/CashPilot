from scripts.benchmark_workflow import summarize


def test_benchmark_summary_reports_sample_and_median() -> None:
    result = summarize([1.0, 3.0, 2.0])
    assert result["sample_size"] == 3
    assert result["median_seconds"] == 2.0
    assert result["mean_seconds"] == 2.0
    assert result["sample_standard_deviation_seconds"] == 1.0
