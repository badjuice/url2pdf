import logging
import re
from argparse import Namespace
from html import unescape
from pathlib import Path
from typing import List, Optional
from urllib.parse import urlparse, urlunparse

from exceptions import Url2PdfError

INVALID_FILENAME_PATTERN = re.compile(r"[<>:/\\|?*\x00-\x1f]")
URL_CLEANUP = re.compile(r"^\s*([^\s]+)\s*$")
TITLE_RE = re.compile(r"<title[^>]*>(.*?)</title>", flags=re.I | re.S)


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


def collect_urls(args: Namespace, script_dir: Path) -> List[str]:
    raw_urls: List[str] = []
    if getattr(args, "urls", None):
        raw_urls.extend(args.urls)
    if getattr(args, "positional_urls", None):
        raw_urls.extend(args.positional_urls)
    if args.file_path:
        raw_urls.extend(read_urls_from_file(Path(args.file_path)))
    if not raw_urls:
        default_file = script_dir / "urls.txt"
        if default_file.exists():
            raw_urls.extend(read_urls_from_file(default_file))

    if not raw_urls:
        raise Url2PdfError(
            "No URLs provided. Pass URLs as arguments, use --url, specify --file, or create urls.txt."
        )

    valid_urls = []
    for raw in raw_urls:
        normalized = normalize_url(raw)
        if normalized:
            valid_urls.append(normalized)
        else:
            logging.warning("Skipping invalid URL: %s", raw)
    return valid_urls


def extract_title(html: str, url: str) -> str:
    match = TITLE_RE.search(html)
    if match:
        raw_title = unescape(match.group(1)).strip()
        if raw_title:
            return raw_title
    parsed = urlparse(url)
    fallback = parsed.netloc or parsed.path or "page"
    return fallback
