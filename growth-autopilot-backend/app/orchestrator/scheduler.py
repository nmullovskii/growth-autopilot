import logging
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

logger = logging.getLogger(__name__)
scheduler = AsyncIOScheduler()


def start_scheduler(run_all_active_playbooks_fn, monitor_fn=None) -> None:
    scheduler.add_job(
        run_all_active_playbooks_fn,
        CronTrigger(hour=6, minute=0, timezone="UTC"),
        id="daily_playbook_run",
        replace_existing=True,
    )
    if monitor_fn:
        scheduler.add_job(
            monitor_fn,
            CronTrigger(minute="*/30"),  # every 30 minutes
            id="post_market_monitor",
            replace_existing=True,
        )
    scheduler.start()
    logger.info("Scheduler started: daily playbook run at 06:00 UTC")
