import logging
import time
from pathlib import Path

from exceptions import Url2PdfError
from typing import Optional
from utils import extract_title, sanitize_filename


def render_pdf(
    url: str,
    output_dir: Path,
    seq: int,
    total: int,
    timeout: int = 30000,
    retries: int = 3,
    custom_title: Optional[str] = None,
):
    try:
        from playwright.sync_api import TimeoutError as PlaywrightTimeoutError, sync_playwright
    except ImportError as exc:
        raise Url2PdfError(
            "Playwright is not installed. Install it with: pip install playwright"
        ) from exc

    output_dir.mkdir(parents=True, exist_ok=True)
    seq_width = max(1, len(str(total)))
    timeout_ms = int(timeout * 1000)

    for attempt in range(1, max(1, retries) + 1):
        start = time.perf_counter()
        try:
            with sync_playwright() as playwright:
                browser = playwright.chromium.launch()
                page = browser.new_page()

                response = page.goto(url, timeout=timeout_ms, wait_until="load")
                if response is not None and 400 <= response.status < 500:
                    raise Url2PdfError(f"HTTP {response.status} error for URL: {url}")

                try:
                    page.wait_for_load_state("networkidle", timeout=timeout_ms)
                except PlaywrightTimeoutError:
                    logging.debug(
                        "Network idle did not occur for %s within %s seconds; continuing with loaded page.",
                        url,
                        timeout,
                    )

                page.evaluate(
                    '''() => {
                        document.querySelectorAll('body *').forEach((node) => {
                            const style = getComputedStyle(node);
                            if (['fixed', 'sticky'].includes(style.position)) {
                                node.remove();
                            }
                        });
                        document.querySelectorAll('html *').forEach((node) => {
                            const style = getComputedStyle(node);
                            if (style.overflow === 'hidden') {
                                node.style.overflow = 'visible';
                            }
                            if (style.overflowX === 'hidden') {
                                node.style.overflowX = 'visible';
                            }
                            if (style.overflowY === 'hidden') {
                                node.style.overflowY = 'visible';
                            }
                        });
                        const html = document.querySelector('html');
                        if (html) {
                            html.style.overflow = 'visible';
                            html.style.overflowX = 'visible';
                            html.style.overflowY = 'visible';
                        }
                    }''',
                )

                content = page.content()
                raw_title = custom_title if custom_title else extract_title(content, url)
                safe_title = sanitize_filename(raw_title, fallback="page")
                seq_str = str(seq).zfill(seq_width)
                filename = f"{safe_title} - [{seq_str} of {total}].pdf"
                output_path = output_dir / filename
                page.pdf(path=str(output_path), format="A4", print_background=True)

                if not output_path.exists():
                    raise Url2PdfError(f"PDF generation failed for {url}")

                elapsed = time.perf_counter() - start
                file_size = output_path.stat().st_size
                return output_path, file_size, elapsed
        except Url2PdfError:
            raise
        except PlaywrightTimeoutError as exc:
            if attempt >= retries:
                raise Url2PdfError(f"Timeout while loading {url}") from exc
            logging.warning(
                "Timeout on attempt %s/%s for %s; retrying...",
                attempt,
                retries,
                url,
            )
            continue
        except Exception as exc:
            if attempt >= retries:
                raise Url2PdfError(f"Failed rendering {url} after {retries} attempts") from exc
            logging.warning(
                "Attempt %s/%s failed for %s: %s; retrying...",
                attempt,
                retries,
                url,
                exc,
            )
            continue

    raise Url2PdfError(f"Failed rendering {url} after {retries} attempts")
