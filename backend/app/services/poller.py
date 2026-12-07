import asyncio
import logging

logger = logging.getLogger("nexus.poller")


async def poll_cycle(app) -> None:
    servers = app.state.servers
    broadcasts = app.state.broadcasts
    docs = await servers.db.servers.find({}).to_list(500)

    async def one(doc: dict) -> None:
        updated = await servers.poll_server(doc)
        if updated and (updated.get("online") or updated.get("delivery") == "agent"):
            await broadcasts.dispatch_due(str(doc["_id"]))

    await app.state.agents.janitor()
    results = await asyncio.gather(*(one(d) for d in docs), return_exceptions=True)
    for r in results:
        if isinstance(r, Exception):
            logger.error("Poll failed: %s", type(r).__name__)


async def run_poller(app, interval: int) -> None:
    while True:
        try:
            await poll_cycle(app)
        except asyncio.CancelledError:
            raise
        except Exception:
            logger.exception("Poll cycle failed")
        await asyncio.sleep(interval)
