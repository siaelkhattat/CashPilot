from pathlib import Path

from cashpilot.scheduler import build_scheduler


def test_scheduler_registers_one_coalescing_weekly_job() -> None:
    scheduler = build_scheduler(Path("artificial.csv"), "mon", 7, 0, "Africa/Casablanca", 0.0)
    job = scheduler.get_job("cashpilot_weekly_refresh")
    assert job is not None
    assert job.max_instances == 1
    assert job.coalesce
