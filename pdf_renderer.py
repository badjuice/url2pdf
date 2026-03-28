import importlib
import importlib.util
import logging
import shutil
import subprocess
import sys
from pathlib import Path

from exceptions import Url2PdfError


def is_module_importable(module_name: str) -> bool:
    if importlib.util.find_spec(module_name) is None:
        return False
    try:
        completed = subprocess.run(
            [sys.executable, "-c", f"import {module_name}"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        return completed.returncode == 0
    except Exception:
        return False


def choose_pdf_renderer() -> str:
    if is_module_importable("weasyprint"):
        return "weasyprint"

    try:
        import pdfkit  # noqa: F401
    except ImportError:
        pdfkit = None

    if pdfkit is not None:
        if shutil.which("wkhtmltopdf"):
            return "pdfkit"
        logging.warning(
            "pdfkit is installed but wkhtmltopdf executable is missing. "
            "Install wkhtmltopdf or use weasyprint."
        )

    raise Url2PdfError(
        "No supported PDF rendering backend found. "
        "Install weasyprint or pdfkit and wkhtmltopdf."
    )


def _render_with_pdfkit(html: str, output_path: Path) -> None:
    try:
        import pdfkit
    except ImportError as exc:
        raise Url2PdfError("pdfkit is not installed") from exc

    if shutil.which("wkhtmltopdf") is None:
        raise Url2PdfError("wkhtmltopdf executable not found")

    config = pdfkit.configuration()
    pdfkit.from_string(html, str(output_path), configuration=config)


def render_pdf(html: str, output_path: Path, base_url: str) -> None:
    renderer = choose_pdf_renderer()
    logging.debug("Using PDF renderer: %s", renderer)

    if renderer == "weasyprint":
        try:
            from weasyprint import HTML

            HTML(string=html, base_url=base_url).write_pdf(str(output_path))
        except Exception as exc:
            logging.warning("weasyprint failed: %s", exc)
            if shutil.which("wkhtmltopdf") is None:
                raise Url2PdfError(
                    "weasyprint failed and wkhtmltopdf is not available for fallback"
                ) from exc
            _render_with_pdfkit(html, output_path)
    elif renderer == "pdfkit":
        _render_with_pdfkit(html, output_path)
    else:
        raise Url2PdfError("Unsupported PDF renderer: %s" % renderer)
