import logging
import time

from keepalive.pinger import load_config, ping

log = logging.getLogger("keepalive")

RETRIES = 3
RETRY_DELAY_SECONDS = 60


def ping_with_retries(
    url: str,
    timeout_seconds: int,
    retries: int = RETRIES,
    delay_seconds: int = RETRY_DELAY_SECONDS,
    sleep=time.sleep,
):
    result = ping(url, timeout_seconds=timeout_seconds)
    for attempt in range(1, retries + 1):
        if result.ok:
            break
        log.warning(
            "ping failed status=%s url=%s, retry %s/%s in %ss",
            result.status,
            result.url,
            attempt,
            retries,
            delay_seconds,
        )
        sleep(delay_seconds)
        result = ping(url, timeout_seconds=timeout_seconds)
    return result


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    config = load_config()
    log.info(
        "pinging %s every %s minutes (timeout %ss)",
        config.url,
        config.interval_minutes,
        config.timeout_seconds,
    )
    while True:
        result = ping_with_retries(config.url, timeout_seconds=config.timeout_seconds)
        if result.ok:
            log.info("%s %s", result.status, result.url)
        else:
            log.warning("ping failed status=%s url=%s", result.status, result.url)
        time.sleep(config.interval_minutes * 60)


if __name__ == "__main__":
    main()
