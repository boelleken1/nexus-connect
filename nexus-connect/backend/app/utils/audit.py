import logging
from datetime import datetime, timezone

logger = logging.getLogger("nexus.audit")


async def audit(db, actor, action, target=None, meta=None, ip=None) -> None:
    try:
        await db.auditLogs.insert_one(
            {
                "at": datetime.now(timezone.utc),
                "actor": actor,
                "action": action,
                "target": target,
                "meta": meta or {},
                "ip": ip,
            }
        )
    except Exception:
        logger.exception("Failed to write audit log for %s", action)
