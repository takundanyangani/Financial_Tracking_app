from datetime import datetime, timezone


def utcnow():
    """Current UTC time as a naive datetime (how the existing database columns store it)."""
    return datetime.now(timezone.utc).replace(tzinfo=None)
