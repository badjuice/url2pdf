#!/usr/bin/env python3
"""Convert web pages to individual PDF files from a URL list."""

from pathlib import Path

from cli import parse_arguments, normalize_loglevel
from exceptions import Url2PdfError
from http_client import fetch_page, get_requests_session
from logging_config import setup_logging
from pdf_renderer import render_pdf
from progress import ProgressDisplay
from utils import collect_urls, extract_title, sanitize_filename


def run_conversion(urls, output_dir: Path, retries: int, timeout: int) -> None:
    if not urls:
        raise Url2PdfError("No valid URLs to convert.")

    output_dir.mkdir(parents=True, exist_ok=True)
    session = get_requests_session(retries)
    total = len(urls)
    progress = ProgressDisplay(total)
    progress.update(0, 0)

    for index, url in enumerate(urls, start=1):
        response, bytes_downloaded, _ = fetch_page(session, url, timeout=timeout, retries=retries)
        progress.update(index, bytes_downloaded)

        if response is None:
            continue

        content = response.text
        if not content.strip():
            continue

        title = extract_title(content, url)
        safe_title = sanitize_filename(title, fallback="page")
        filename = f"{safe_title} - [{index:0{len(str(total))}d} of {total}].pdf"
        target_path = output_dir / filename

        try:
            render_pdf(content, target_path, base_url=url)
        except Url2PdfError:
            raise
        except Exception as exc:
            raise Url2PdfError(f"Failed to convert {url} to PDF: {exc}") from exc

    progress.done()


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
        run_conversion(urls, save_path, retries=args.retries, timeout=args.timeout)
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
