#!/usr/bin/env python3
"""Convert web pages to individual PDF files from a URL list."""

from __future__ import annotations

import argparse
import logging
import re
import sys
from datetime import datetime
from html import unescape
from pathlib import Path
from typing import TYPE_CHECKING, List, Optional
from urllib.parse import urlparse, urlunparse

if TYPE_CHECKING:
    import requests

INVALID_FILENAME_PATTERN = re.compile(r"[<>:/\\|?*\x00-\x1f]")
URL_CLEANUP = re.compile(r"^\s*([^\s]+)\s*$")
TITLE_RE = re.compile(r"<title[^>]*>(.*?)</title>", flags=re.I | re.S)


class RawDefaultsHelpFormatter(argparse.ArgumentDefaultsHelpFormatter, argparse.RawDescriptionHelpFormatter):
    pass


class Url2PdfError(Exception):
    pass


def parse_arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Convert a list of web pages into individual PDF files.",
        formatter_class=RawDefaultsHelpFormatter,
        epilog=(
            "Examples:\n"
            "  python url2pdf.py --url https://example.com https://example.org\n"
            "  python url2pdf.py --file urls.txt --saveto downloads --loglevel debug\n"
            "  python url2pdf.py --file urls.txt --saveto C:\\output --retries 5\n"
        ),
    )
    parser.add_argument(
        "--url",
        dest="urls",
        nargs="+",
        help="Single URL or list of URLs to convert.",
    )
    parser.add_argument(
        "--file",
        dest="file_path",
        help="Path to a text file containing one URL per line.",
    )
    parser.add_argument(
        "--saveto",
        dest="save_to",
        default="downloads",
        help="Directory where PDF files are written.",
    )
    parser.add_argument(
        "--loglevel",
        dest="loglevel",
        default="information",
        help="Log level: 0/debug, 1/information, 2/warning, 3/error.",
    )
    parser.add_argument(
        "--retries",
        type=int,
        default=3,
        help="Number of retries for HTTP requests.",
    )
    parser.add_argument(
        "--timeout",
        type=int,
        default=20,
        help="Timeout for each HTTP request in seconds.",
    )
    return parser.parse_args()


def normalize_loglevel(value: str) -> int:
    normalized = value.strip().lower()
    mapping = {
        "0": logging.DEBUG,
        "debug": logging.DEBUG,
        "1": logging.INFO,
        "information": logging.INFO,
        "info": logging.INFO,
        "2": logging.WARNING,
        "warning": logging.WARNING,
        "warn": logging.WARNING,
        "3": logging.ERROR,
        "error": logging.ERROR,
    }
    return mapping.get(normalized, logging.INFO)


def setup_logging(console_level: int, log_dir: Path) -> None:
    log_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    log_file = log_dir / f"log-{timestamp}.log"

    formatter = logging.Formatter(
        "%(asctime)s %(levelname)-8s %(message)s", datefmt="%Y-%m-%d %H:%M:%S"
    )

    root_logger = logging.getLogger()
    root_logger.setLevel(logging.DEBUG)
    root_logger.handlers.clear()

    file_handler = logging.FileHandler(log_file, encoding="utf-8")
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(formatter)
    root_logger.addHandler(file_handler)

    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(console_level)
    console_handler.setFormatter(formatter)
    root_logger.addHandler(console_handler)

    logging.debug("Logging initialized. File: %s", log_file)


def sanitize_filename(value: str, fallback: str = "page") -> str:
    value = value.strip()
    if not value:
        return fallback

    value = unescape(value)
    value = re.sub(INVALID_FILENAME_PATTERN, "", value)
    value = re.sub(r"[\s]+", " ", value).strip()
    value = value.strip(". ")

    if not value:
        return fallback
    return value


def normalize_url(candidate: str) -> Optional[str]:
    match = URL_CLEANUP.match(candidate)
    if not match:
        return None

    candidate = match.group(1)
    if candidate.startswith("//"):
        candidate = "https:" + candidate

    parsed = urlparse(candidate)
    if not parsed.scheme:
        candidate = "https://" + candidate
        parsed = urlparse(candidate)

    if parsed.scheme not in {"http", "https"}:
        return None

    if not parsed.netloc:
        return None

    return urlunparse(parsed._replace(fragment=""))


def read_urls_from_file(file_path: Path) -> List[str]:
    if not file_path.exists():
        raise Url2PdfError(f"URL file does not exist: {file_path}")
    if not file_path.is_file():
        raise Url2PdfError(f"URL path is not a file: {file_path}")

    with file_path.open("r", encoding="utf-8") as handle:
        lines = [line.strip() for line in handle if line.strip()]
    return lines


def collect_urls(args: argparse.Namespace, script_dir: Path) -> List[str]:
    raw_urls: List[str] = []
    if args.urls:
        raw_urls.extend(args.urls)
    if args.file_path:
        raw_urls.extend(read_urls_from_file(Path(args.file_path)))
    if not raw_urls:
        default_file = script_dir / "urls.txt"
        if default_file.exists():
            raw_urls.extend(read_urls_from_file(default_file))

    if not raw_urls:
        raise Url2PdfError(
            "No URLs provided. Pass a URL with --url, a file with --file, or create urls.txt."
        )

    valid_urls = []
    for raw in raw_urls:
        normalized = normalize_url(raw)
        if normalized:
            valid_urls.append(normalized)
        else:
            logging.warning("Skipping invalid URL: %s", raw)
    return valid_urls


def get_requests_session(retries: int, backoff_factor: float = 0.5) -> "requests.Session":
    try:
        import requests
        from requests.adapters import HTTPAdapter
        from urllib3.util.retry import Retry
    except ModuleNotFoundError as exc:
        print("Missing required Python module: %s" % exc.name, file=sys.stderr)
        print(
            "Install dependencies with: pip install requests weasyprint\n"
            "or: pip install requests pdfkit",
            file=sys.stderr,
        )
        raise SystemExit(1)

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


def fetch_page(session: "requests.Session", url: str, timeout: int, retries: int) -> Optional["requests.Response"]:
    try:
        from requests.exceptions import RequestException
    except ModuleNotFoundError as exc:
        print("Missing required Python module: %s" % exc.name, file=sys.stderr)
        print(
            "Install dependencies with: pip install requests weasyprint\n"
            "or: pip install requests pdfkit",
            file=sys.stderr,
        )
        raise SystemExit(1)

    last_error: Optional[Exception] = None
    for attempt in range(1, retries + 1):
        try:
            logging.debug("Requesting URL [%d/%d]: %s", attempt, retries, url)
            response = session.get(url, timeout=timeout, allow_redirects=True)
            response.raise_for_status()
            return response
        except RequestException as exc:
            last_error = exc
            response = getattr(exc, "response", None)
            status_code = response.status_code if response is not None else None
            if status_code is not None:
                if 400 <= status_code < 500:
                    logging.warning(
                        "HTTP 4xx error for URL %s: %s -- skipping without retry",
                        url,
                        exc,
                    )
                    break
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
            if attempt < retries and (status_code is None or status_code >= 500):
                continue
            break
    logging.error("Failed to fetch %s after %d attempts: %s", url, retries, last_error)
    return None


def extract_title(html: str, url: str) -> str:
    match = TITLE_RE.search(html)
    if match:
        raw_title = unescape(match.group(1)).strip()
        if raw_title:
            return raw_title
    parsed = urlparse(url)
    fallback = parsed.netloc or parsed.path or "page"
    return fallback


def choose_pdf_renderer() -> str:
    try:
        from weasyprint import HTML  # noqa: F401
        return "weasyprint"
    except (ImportError, OSError):
        pass

    try:
        import pdfkit  # noqa: F401
        return "pdfkit"
    except ImportError:
        pass

    raise Url2PdfError(
        "No supported PDF rendering backend found. Install weasyprint or pdfkit."
    )


def render_pdf(html: str, output_path: Path, base_url: str) -> None:
    renderer = choose_pdf_renderer()
    logging.debug("Using PDF renderer: %s", renderer)
    if renderer == "weasyprint":
        from weasyprint import HTML

        HTML(string=html, base_url=base_url).write_pdf(str(output_path))
    elif renderer == "pdfkit":
        import pdfkit

        pdfkit.from_string(html, str(output_path))
    else:
        raise Url2PdfError("Unsupported PDF renderer: %s" % renderer)


def run_conversion(urls: List[str], output_dir: Path, retries: int, timeout: int) -> None:
    if not urls:
        logging.warning("No valid URLs to convert.")
        return

    output_dir.mkdir(parents=True, exist_ok=True)
    session = get_requests_session(retries)
    total = len(urls)
    digits = len(str(total))

    for index, url in enumerate(urls, start=1):
        ordinal = f"{index:0{digits}d}"
        label = f"[{ordinal} of {total}]"
        logging.info("Processing %s %s", label, url)
        print(f"Downloading {label}: {url}")

        response = fetch_page(session, url, timeout=timeout, retries=retries)
        if response is None:
            continue

        content = response.text
        if not content.strip():
            logging.warning("Empty page content: %s", url)
            continue

        title = extract_title(content, url)
        safe_title = sanitize_filename(title, fallback="page")
        filename = f"{safe_title} - [{ordinal} of {total}].pdf"
        target_path = output_dir / filename

        try:
            render_pdf(content, target_path, base_url=url)
            logging.info("Saved PDF: %s", target_path)
            print(f"Saved: {target_path}")
        except Url2PdfError as exc:
            logging.error("PDF renderer error for %s: %s", url, exc)
        except Exception as exc:
            logging.error("Failed to convert %s to PDF: %s", url, exc)


def main() -> int:
    script_dir = Path(__file__).resolve().parent
    args = parse_arguments()
    log_level = normalize_loglevel(args.loglevel)
    setup_logging(log_level, script_dir / "logs")

    try:
        urls = collect_urls(args, script_dir)
    except Url2PdfError as exc:
        logging.error(str(exc))
        print(f"Error: {exc}")
        return 1

    if not urls:
        logging.error("No valid URLs found after validation.")
        print("No valid URLs found after validation.")
        return 1

    save_path = Path(args.save_to).expanduser()
    if not save_path.is_absolute():
        save_path = (script_dir / save_path).resolve()

    try:
        run_conversion(urls, save_path, retries=args.retries, timeout=args.timeout)
    except Url2PdfError as exc:
        logging.error(str(exc))
        print(f"Error: {exc}")
        return 1
    except Exception as exc:
        logging.exception("Unexpected error during conversion.")
        print(f"Unexpected error: {exc}")
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
