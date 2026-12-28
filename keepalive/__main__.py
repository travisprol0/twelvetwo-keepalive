import logging
import threading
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


def keep_alive(url: str, interval_minutes: int, timeout_seconds: int) -> None:
    while True:
        result = ping_with_retries(url, timeout_seconds=timeout_seconds)
        if result.ok:
            log.info("%s %s", result.status, result.url)
        else:
            log.warning("ping failed status=%s url=%s", result.status, result.url)
        time.sleep(interval_minutes * 60)


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    config = load_config()
    log.info(
        "pinging %s every %s minutes (timeout %ss)",
        ", ".join(config.urls),
        config.interval_minutes,
        config.timeout_seconds,
    )
    # One thread per site, so a slow or failing site does not delay the others.
    threads = [
        threading.Thread(
            target=keep_alive,
            args=(url, config.interval_minutes, config.timeout_seconds),
            daemon=True,
        )
        for url in config.urls
    ]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()


if __name__ == "__main__":
    main()
