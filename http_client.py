import logging
import sys
import time
from typing import Optional, Tuple, TYPE_CHECKING

from exceptions import Url2PdfError

if TYPE_CHECKING:
    import requests


def import_requests():
    try:
        import requests
        from requests.adapters import HTTPAdapter
        from requests.exceptions import RequestException
        from urllib3.util.retry import Retry
    except ModuleNotFoundError as exc:
        print("Missing required Python module: %s" % exc.name, file=sys.stderr)
        print(
            "Install dependencies with: pip install -r requirements.txt",
            file=sys.stderr,
        )
        raise SystemExit(1)
    return requests, HTTPAdapter, RequestException, Retry


def get_requests_session(retries: int, backoff_factor: float = 0.5):
    requests, HTTPAdapter, _, Retry = import_requests()

    session = requests.Session()
    retry = Retry(
        total=retries,
        backoff_factor=backoff_factor,
        status_forcelist=[429, 500, 502, 503, 504],
        allowed_methods=["HEAD", "GET"],
        raise_on_status=False,
    )
    adapter = HTTPAdapter(max_retries=retry)
    session.mount("http://", adapter)
    session.mount("https://", adapter)
    session.headers.update(
        {
            "User-Agent": "url2pdf/1.0 (+https://github.com)"
        }
    )
    return session


def fetch_page(
    session,
    url: str,
    timeout: int,
    retries: int,
) -> Tuple[Optional["requests.Response"], int, float]:
    requests, _, RequestException, _ = import_requests()
    last_error: Optional[Exception] = None
    start = time.perf_counter()

    for attempt in range(1, retries + 1):
        try:
            logging.debug("Requesting URL [%d/%d]: %s", attempt, retries, url)
            response = session.get(url, timeout=timeout, allow_redirects=True)
            response.raise_for_status()
            elapsed = time.perf_counter() - start
            return response, len(response.content), elapsed
        except RequestException as exc:
            last_error = exc
            response_obj = getattr(exc, "response", None)
            status_code = response_obj.status_code if response_obj is not None else None
            if status_code is not None and 400 <= status_code < 500:
                logging.warning(
                    "HTTP 4xx error for URL %s: %s -- skipping",
                    url,
                    exc,
                )
                break

            if status_code is not None:
                logging.warning(
                    "HTTP error for URL %s: %s (attempt %d of %d)",
                    url,
                    exc,
                    attempt,
                    retries,
                )
            else:
                logging.warning(
                    "Connection error for URL %s: %s (attempt %d of %d)",
                    url,
                    exc,
                    attempt,
                    retries,
                )

            if attempt < retries:
                continue
            break

    elapsed = time.perf_counter() - start
    logging.error("Failed to fetch %s after %d attempts: %s", url, retries, last_error)
    return None, 0, elapsed
