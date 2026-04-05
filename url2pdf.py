#!/usr/bin/env python3
"""Convert web pages to individual PDF files from a URL list."""

import logging
from pathlib import Path
from typing import Optional

from cli import parse_arguments, normalize_loglevel
from exceptions import Url2PdfError
from logging_config import setup_logging
from pdf_renderer import render_pdf
from progress import ProgressDisplay
from utils import collect_urls


def run_conversion(urls, output_dir: Path, retries: int, timeout: int, custom_title: Optional[str] = None) -> None:
    if not urls:
        raise Url2PdfError("No valid URLs to convert.")

    output_dir.mkdir(parents=True, exist_ok=True)
    total = len(urls)
    failures = 0
    progress = ProgressDisplay(total)
    progress.update(0, 0)

    for index, url in enumerate(urls, start=1):
        try:
            _, bytes_written, elapsed = render_pdf(
                url,
                output_dir,
                index,
                total,
                timeout=timeout,
                retries=retries,
                custom_title=custom_title,
            )
            progress.update(index, bytes_written, elapsed)
        except Url2PdfError as exc:
            logging.error("Failed to convert %s: %s", url, exc)
            failures += 1
            progress.update(index, 0)
            continue

    progress.done()
    if failures == total:
        raise Url2PdfError("All URL conversions failed. Check your timeout settings or network access.")


def main() -> int:
    script_dir = Path(__file__).resolve().parent
    args = parse_arguments()
    log_level = normalize_loglevel(args.loglevel)
    setup_logging(log_level, script_dir / "logs")

    try:
        urls = collect_urls(args, script_dir)
    except Url2PdfError as exc:
        print(f"Error: {exc}")
        return 1

    if not urls:
        print("No valid URLs found after validation.")
        return 1

    save_path = Path(args.save_to).expanduser()
    if not save_path.is_absolute():
        save_path = (script_dir / save_path).resolve()

    try:
        run_conversion(
            urls,
            save_path,
            retries=args.retries,
            timeout=args.timeout,
            custom_title=getattr(args, "custom_title", None),
        )
    except KeyboardInterrupt:
        print("\nConversion interrupted by user.")
        return 1
    except Url2PdfError as exc:
        print(f"Error: {exc}")
        return 1
    except Exception as exc:
        print(f"Unexpected error: {exc}")
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
