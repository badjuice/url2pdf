import argparse


class RawDefaultsHelpFormatter(argparse.ArgumentDefaultsHelpFormatter, argparse.RawDescriptionHelpFormatter):
    pass


def parse_arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Convert a list of web pages into individual PDF files.",
        formatter_class=RawDefaultsHelpFormatter,
        epilog=(
            "Examples:\n"
            "  python url2pdf.py https://example.com https://example.org\n"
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
        "positional_urls",
        nargs="*",
        help="Optional URLs to convert without using --url.",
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
        "--title",
        dest="custom_title",
        help="Custom base title to use for all output PDF files.",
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
        default=60,
        help="Timeout for each page render in seconds.",
    )
    return parser.parse_args()


def normalize_loglevel(value: str) -> int:
    normalized = value.strip().lower()
    mapping = {
        "0": 10,
        "debug": 10,
        "1": 20,
        "information": 20,
        "info": 20,
        "2": 30,
        "warning": 30,
        "warn": 30,
        "3": 40,
        "error": 40,
    }
    return mapping.get(normalized, 20)
