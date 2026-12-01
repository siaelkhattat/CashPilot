"""Benchmark integrated CashPilot against an equivalent multi-process baseline."""

from __future__ import annotations

import argparse
import json
import statistics
import subprocess
import sys
import tempfile
import time
from datetime import date
from pathlib import Path


def timed(commands: list[list[str]]) -> float:
    started = time.perf_counter()
    for command in commands:
        subprocess.run(
            command,
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    return time.perf_counter() - started


def summarize(samples: list[float]) -> dict[str, object]:
    return {
        "sample_size": len(samples),
        "seconds": samples,
        "mean_seconds": statistics.mean(samples),
        "median_seconds": statistics.median(samples),
        "min_seconds": min(samples),
        "max_seconds": max(samples),
        "sample_standard_deviation_seconds": (
            statistics.stdev(samples) if len(samples) > 1 else None
        ),
    }


def benchmark(source: Path, repetitions: int, output: Path) -> dict[str, object]:
    if repetitions < 2:
        raise ValueError("Use at least two repetitions")
    source = source.resolve()
    python = sys.executable
    with tempfile.TemporaryDirectory(prefix="cashpilot-benchmark-") as temporary:
        root = Path(temporary)

        def integrated_commands() -> list[list[str]]:
            return [
                [
                    python,
                    "-m",
                    "cashpilot.automation",
                    "--source",
                    str(source),
                    "--database",
                    str(root / "integrated.sqlite"),
                    "--artifacts-dir",
                    str(root / "integrated-artifacts"),
                    "--output-root",
                    str(root / "integrated-output"),
                    "--minimum-reserve",
                    "500000",
                ]
            ]

        def baseline_commands() -> list[list[str]]:
            database = root / "baseline.sqlite"
            artifacts = root / "baseline-artifacts"
            return [
                [
                    python,
                    "-m",
                    "cashpilot.importing",
                    str(source),
                    "--database",
                    str(database),
                    "--quarantine",
                    str(root / "baseline-quarantine.csv"),
                    "--processed-dir",
                    str(root / "baseline-processed"),
                    "--reports-dir",
                    str(artifacts),
                ],
                [
                    python,
                    "-m",
                    "cashpilot.forecasting",
                    "--database",
                    str(database),
                    "--output-dir",
                    str(artifacts),
                ],
                [
                    python,
                    "-m",
                    "cashpilot.anomaly",
                    "--database",
                    str(database),
                    "--output",
                    str(artifacts / "anomalies.csv"),
                ],
                [
                    python,
                    "-m",
                    "cashpilot.report_cli",
                    "--database",
                    str(database),
                    "--artifacts-dir",
                    str(artifacts),
                    "--output-root",
                    str(root / "baseline-output"),
                    "--minimum-reserve",
                    "500000",
                ],
            ]

        timed(integrated_commands())
        timed(baseline_commands())
        integrated_samples: list[float] = []
        baseline_samples: list[float] = []
        for index in range(repetitions):
            if index % 2 == 0:
                integrated_samples.append(timed(integrated_commands()))
                baseline_samples.append(timed(baseline_commands()))
            else:
                baseline_samples.append(timed(baseline_commands()))
                integrated_samples.append(timed(integrated_commands()))

    integrated = summarize(integrated_samples)
    baseline = summarize(baseline_samples)
    integrated_median = float(integrated["median_seconds"])
    baseline_median = float(baseline["median_seconds"])
    result = {
        "benchmark_date": date.today().isoformat(),
        "source": str(source),
        "repetitions_per_mode": repetitions,
        "warmup_runs_per_mode": 1,
        "integrated_single_process": integrated,
        "modular_four_process_baseline": baseline,
        "median_speed_ratio_baseline_over_integrated": baseline_median / integrated_median,
        "median_time_reduction_vs_modular_baseline": 1.0 - integrated_median / baseline_median,
        "interpretation": (
            "Measures local process orchestration overhead for equivalent automated "
            "steps. It is not a human productivity or monetary savings estimate."
        ),
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    return result


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--repetitions", type=int, default=5)
    parser.add_argument("--output", type=Path, default=Path("reports/generated/benchmark.json"))
    return parser


def main() -> None:
    args = build_parser().parse_args()
    print(json.dumps(benchmark(args.source, args.repetitions, args.output), indent=2))


if __name__ == "__main__":
    main()
