import time

import requests


def request_with_retry(method: str, url: str, attempts: int = 3, backoff_seconds: float = 3.0, **kwargs):
    """requests.request() with retries on network-level failures (timeouts,
    connection errors) — not on HTTP error status codes, which are the
    caller's business to interpret. Meant for unattended cron runs, where a
    single transient network blip shouldn't kill the whole job.
    """
    last_error = None
    for attempt in range(1, attempts + 1):
        try:
            return requests.request(method, url, **kwargs)
        except requests.exceptions.RequestException as e:
            last_error = e
            if attempt < attempts:
                time.sleep(backoff_seconds * attempt)
    raise last_error
