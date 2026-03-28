# url2pdf

A simple Python script to convert web pages into individual PDF files.

## What it does

- Reads URLs from a single `--url` argument, a `--file` text file, or from `urls.txt` if none are provided.
- Fetches each web page and converts the HTML to PDF.
- Saves PDF files into a `downloads/` folder by default or a custom folder using `--saveto`.
- Names output files with the page title and an indexed pattern like:
  `Page Title - [001 of 120].pdf`.
- Handles accented characters and other filename-safe characters correctly.
- Logs progress and errors to both the console and `logs/log-[timestamp].log`.
- Retries failed requests for transient network errors.
- Skips invalid URLs and continues processing the rest.
- Skips HTTP 4xx errors immediately without retrying and logs the issue.

## Features

- `--url` support for one or more URLs
- positional URL support so you can run `python url2pdf.py https://example.com`
- ANSI color console output for messages and levels
- `--file` support for a text file containing URLs
- `--saveto` support to specify a custom output folder
- `--loglevel` support to control console logging verbosity
- `--retries` support for retrying network requests
- `--timeout` support for HTTP request timeout
- Automatic `https://` prefix for URLs without a protocol
- URL validation before downloads
- Graceful handling of bad input and partial failures
- Graceful Ctrl+C cancellation during download and conversion
- Compact ASCII progress bar at the top of the console while log messages scroll below
- PDF rendering using `weasyprint` if available
- Fallback to `pdfkit` only when `wkhtmltopdf` is installed

## Requirements

- Python 3.8+
- `requests`
- `weasyprint` or `pdfkit`
- If using `pdfkit`, you must also install `wkhtmltopdf`

## Installation

### 1. Create a Python environment (recommended)

```bash
python -m venv .venv
source .venv/bin/activate    # Linux / macOS
.venv\Scripts\activate     # Windows PowerShell
```

### 2. Install Python dependencies

```bash
pip install -r requirements.txt
```

### 3. Install `wkhtmltopdf` (only required for `pdfkit` fallback)

#### Linux

On Debian/Ubuntu:

```bash
sudo apt update
sudo apt install -y wkhtmltopdf
```

On Fedora:

```bash
sudo dnf install -y wkhtmltopdf
```

On Arch Linux:

```bash
sudo pacman -S wkhtmltopdf
```

#### macOS

Using Homebrew:

```bash
brew install wkhtmltopdf
```

#### Windows

1. Download the installer from the official repository:
   https://github.com/wkhtmltopdf/packaging/releases
2. Install the package and ensure the `wkhtmltopdf` executable is on your `PATH`.

## Usage

```bash
python url2pdf.py https://example.com https://example.org
```

```bash
python url2pdf.py --file urls.txt
```

```bash
python url2pdf.py --file urls.txt --saveto downloads --loglevel debug --retries 5
```

### Example: default file fallback

If no `--url` or `--file` is provided, the script will look for `urls.txt` in the same folder.

```bash
python url2pdf.py
```

## Log levels

- `0` or `debug` → debug
- `1` or `information` → info
- `2` or `warning` → warning
- `3` or `error` → error

## Notes

- The script uses `weasyprint` first if available.
- If `weasyprint` is unavailable, it will use `pdfkit` only if `wkhtmltopdf` is installed.
- If both renderers are unavailable, the script will exit with a clear error message.
- The script supports Ctrl+C and will terminate cleanly while preserving logs.

## Output

- PDF files are written to `downloads/` by default.
- Logs are written to `logs/log-[timestamp].log`.

## Troubleshooting

- If you see a `No wkhtmltopdf executable found` error, install `wkhtmltopdf` and make sure it is visible on your system `PATH`.
- If `weasyprint` fails due to missing GTK/WebKit dependencies, install the platform-specific dependencies from:
  https://doc.courtbouillon.org/weasyprint/stable/first_steps.html
