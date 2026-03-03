# utils/retry_handler.py - Error recovery with exponential backoff
#
# Usage:
#   from utils.retry_handler import with_retry, TransientError, AuthError
#
#   @with_retry(max_attempts=3)
#   def call_api():
#       ...

import time
import logging
from functools import wraps

logger = logging.getLogger("RetryHandler")


# ---- Error Categories ----

class AIEmployeeError(Exception):
    """Base error for all AI Employee errors."""
    pass

class TransientError(AIEmployeeError):
    """Network timeout, API rate limit, etc. Safe to retry."""
    pass

class AuthError(AIEmployeeError):
    """Expired token, revoked access. Needs human intervention."""
    pass

class LogicError(AIEmployeeError):
    """Claude misinterprets message. Needs human review."""
    pass

class DataError(AIEmployeeError):
    """Corrupted file, missing field. Quarantine + alert."""
    pass

class SystemError(AIEmployeeError):
    """Orchestrator crash, disk full. Watchdog + restart."""
    pass


# ---- Retry Decorator ----

def with_retry(max_attempts=3, base_delay=1, max_delay=60, retryable=(TransientError,)):
    """Decorator for retrying functions with exponential backoff.

    Args:
        max_attempts: Maximum number of retry attempts
        base_delay: Initial delay in seconds
        max_delay: Maximum delay in seconds
        retryable: Tuple of exception types that trigger retries
    """
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            last_error = None
            for attempt in range(max_attempts):
                try:
                    return func(*args, **kwargs)
                except retryable as e:
                    last_error = e
                    if attempt == max_attempts - 1:
                        logger.error(
                            f"[FAIL] {func.__name__} failed after {max_attempts} attempts: {e}"
                        )
                        raise
                    delay = min(base_delay * (2 ** attempt), max_delay)
                    logger.warning(
                        f"[RETRY] {func.__name__} attempt {attempt+1}/{max_attempts} "
                        f"failed ({e}), retrying in {delay}s..."
                    )
                    time.sleep(delay)
                except AuthError as e:
                    logger.error(f"[AUTH] {func.__name__}: {e} - pausing, needs human fix")
                    raise
                except DataError as e:
                    logger.error(f"[DATA] {func.__name__}: {e} - quarantining")
                    raise
            return None
        return wrapper
    return decorator


# ---- Graceful Degradation ----

class GracefulQueue:
    """Queues actions locally when external services are down."""

    def __init__(self, queue_dir):
        from pathlib import Path
        import json
        self.queue_dir = Path(queue_dir)
        self.queue_dir.mkdir(parents=True, exist_ok=True)

    def enqueue(self, action_type, payload):
        """Queue an action for later processing."""
        import json
        from datetime import datetime
        entry = {
            "action_type": action_type,
            "payload": payload,
            "queued_at": datetime.now().isoformat(),
            "status": "queued",
        }
        filename = f"{action_type}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        filepath = self.queue_dir / filename
        filepath.write_text(json.dumps(entry, indent=2), encoding="utf-8")
        logger.info(f"[QUEUE] Queued {action_type} for later: {filename}")
        return filepath

    def process_queue(self, handler_fn):
        """Process all queued items with the given handler."""
        import json
        processed = 0
        for f in sorted(self.queue_dir.glob("*.json")):
            try:
                data = json.loads(f.read_text(encoding="utf-8"))
                if data.get("status") == "queued":
                    handler_fn(data)
                    data["status"] = "processed"
                    f.write_text(json.dumps(data, indent=2), encoding="utf-8")
                    processed += 1
            except Exception as e:
                logger.error(f"[QUEUE] Failed to process {f.name}: {e}")
        if processed:
            logger.info(f"[QUEUE] Processed {processed} queued items")
        return processed
