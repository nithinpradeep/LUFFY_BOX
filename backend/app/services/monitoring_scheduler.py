
import asyncio
import logging

from app.core.monitor_config import monitoring_config
from app.services.monitoring_service import run_monitoring_cycle


logger = logging.getLogger("luffybox.monitoring")


async def monitoring_loop(stop_event: asyncio.Event) -> None:
    """Run hardware monitoring periodically until shutdown."""

    logger.info("LUFFY BOX monitoring scheduler started")

    while not stop_event.is_set():
        try:
            # Run synchronous disk and SMART operations in a worker thread.
            result = await asyncio.to_thread(run_monitoring_cycle)

            print(f"[LUFFY BOX MONITOR] Cycle completed: {result}", flush=True)

        except Exception:
            logger.exception("Unexpected monitoring cycle failure")

        # Wait for the next cycle, or stop immediately on shutdown.
        try:
            await asyncio.wait_for(
                stop_event.wait(),
                timeout=monitoring_config.interval_seconds,
            )
        except TimeoutError:
            pass

    print("[LUFFY BOX MONITOR] Scheduler started", flush=True)
