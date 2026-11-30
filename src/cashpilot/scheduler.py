"""Run CashPilot on a documented local weekly APScheduler schedule."""

from __future__ import annotations

import argparse
from pathlib import Path
from zoneinfo import ZoneInfo

from apscheduler.schedulers.blocking import BlockingScheduler

from cashpilot.automation import run_workflow


def build_scheduler(
    source: Path,
    day_of_week: str,
    hour: int,
    minute: int,
    timezone_name: str,
    minimum_reserve: float,
) -> BlockingScheduler:
    timezone = ZoneInfo(timezone_name)
    scheduler = BlockingScheduler(timezone=timezone)
    scheduler.add_job(
        run_workflow,
        trigger="cron",
        day_of_week=day_of_week,
        hour=hour,
        minute=minute,
        kwargs={"source": source, "minimum_reserve": minimum_reserve},
        id="cashpilot_weekly_refresh",
        name="CashPilot weekly advisory refresh",
        max_instances=1,
        coalesce=True,
        misfire_grace_time=3_600,
        replace_existing=True,
    )
    return scheduler


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--day-of-week", default="mon")
    parser.add_argument("--hour", type=int, default=7)
    parser.add_argument("--minute", type=int, default=0)
    parser.add_argument("--timezone", default="Africa/Casablanca")
    parser.add_argument("--minimum-reserve", type=float, default=0.0)
    parser.add_argument("--run-now", action="store_true")
    return parser


def main() -> None:
    args = build_parser().parse_args()
    if args.run_now:
        run_workflow(args.source, minimum_reserve=args.minimum_reserve)
    scheduler = build_scheduler(
        args.source,
        args.day_of_week,
        args.hour,
        args.minute,
        args.timezone,
        args.minimum_reserve,
    )
    job = scheduler.get_job("cashpilot_weekly_refresh")
    print(f"Scheduled {job.name} in {args.timezone}; press Ctrl-C to stop.")
    try:
        scheduler.start()
    except (KeyboardInterrupt, SystemExit):
        print("Scheduler stopped safely.")


if __name__ == "__main__":
    main()
