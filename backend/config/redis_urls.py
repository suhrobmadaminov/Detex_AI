"""Helpers for building Redis connection URLs."""


def redis_url_for_database(
    redis_url: str,
    database: int,
    supports_db_indexes: bool,
) -> str:
    """Append a logical database index only when the Redis provider supports it."""
    if not supports_db_indexes:
        return redis_url

    return f'{redis_url.rstrip("/")}/{database}'
