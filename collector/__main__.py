import logging
from datetime import datetime
from zoneinfo import ZoneInfo

from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.interval import IntervalTrigger

from collector.core.settings import settings
from collector.entrypoints.cli import bootstrap_and_collect, run_async, run_collect

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
)
logger = logging.getLogger(__name__)


def run_scheduler() -> None:
    scheduler = BlockingScheduler(timezone="UTC")
    scheduler.add_job(
        lambda: run_async(run_collect()),
        IntervalTrigger(minutes=settings.collect_interval_minutes),
        next_run_time=datetime.now(ZoneInfo("UTC")),
    )
    logger.info(
        "Scheduler started: collect every %s minutes (next run immediately)",
        settings.collect_interval_minutes,
    )
    logger.info("Press Ctrl+C to stop")

    try:
        scheduler.start()
    except (KeyboardInterrupt, SystemExit):
        logger.info("Scheduler stopped")


def main() -> None:
    run_async(bootstrap_and_collect())
    run_scheduler()


if __name__ == "__main__":
    main()
