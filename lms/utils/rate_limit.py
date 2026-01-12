import redis

r = redis.Redis(host="localhost", port=6379, db=0)


def is_rate_limited(ip: str, max_attempts: int = 5, window_seconds: int = 60) -> bool:
    """
    Check if an IP address is rate limited for login attempts.
    
    Args:
        ip: The IP address to check
        max_attempts: Maximum allowed attempts within the window (default: 5)
        window_seconds: Time window in seconds (default: 60)
    
    Returns:
        True if rate limited, False otherwise
    """
    key = f"login:{ip}"
    current = r.get(key)

    if current and int(current) >= max_attempts:
        return True

    r.incr(key)
    r.expire(key, window_seconds)
    return False
