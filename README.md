# url2pdf

A simple Python script to convert web pages into individual PDF files.

## Why does this exist

I created this simple project in order to help a brother of mine with a problem he had, which was to save various driver's license exercises that were being served on Google Forms. So I basically needed to save HTML pages as PDF files. I could save the pages on the browser by using the Print to PDF feature but doing this task manually would have been very time consuming so, here we go...

## What it does

- Reads URLs from a single `--url` argument, a `--file` text file, or from `urls.txt` if none are provided.
- Renders each web page in Chromium via Playwright and saves a high-fidelity PDF.
- Saves PDF files into a `downloads/` folder by default or a custom folder using `--saveto`.
- Names output files with the page title and an indexed pattern like:
  `Page Title - [001 of 120].pdf`.
- Handles accented characters and other filename-safe characters correctly.
- Logs progress and errors to both the console and `logs/log-[timestamp].log`.
- Retries failed render attempts for transient network or load errors.
- Skips invalid URLs and continues processing the rest.
- Skips HTTP 4xx errors immediately without retrying and logs the issue.

## Features

- `--url` support for one or more URLs
- positional URL support so you can run `python url2pdf.py https://example.com`
- ANSI color console output for messages and levels
- `--file` support for a text file containing URLs
- `--title` support for a custom output PDF title
- `--saveto` support to specify a custom output folder
- `--loglevel` support to control console logging verbosity
- `--retries` support for retrying page rendering when network or timeout errors happen
- `--timeout` support for page render timeout in seconds
- URL validation before rendering
- Graceful handling of bad input and partial failures
- Graceful Ctrl+C cancellation during download and conversion
- Compact ASCII progress bar at the top of the console while log messages scroll below
- High-fidelity Chromium rendering through Playwright

## Requirements

- Python 3.8+
- `playwright`
- `beautifulsoup4`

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

### 3. Install Playwright browsers

```bash
python -m playwright install
```

If you use a virtual environment, activate it first and then run the install step.

## Usage

```bash
python url2pdf.py https://example.com https://example.org
```

```bash
python url2pdf.py --file urls.txt
```

```bash
python url2pdf.py --file urls.txt --saveto downloads --title "My Report" --loglevel debug --retries 5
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

Default `--timeout` is 60 seconds per page render. Increase it for heavy or slow-loading pages.

## Notes

- The script renders each page in Chromium through Playwright for high-fidelity PDFs.
- If Playwright is not installed, install it with `pip install playwright` and `python -m playwright install`.
- The script supports Ctrl+C and will terminate cleanly while preserving logs.

## Output

- PDF files are written to `downloads/` by default.
- Logs are written to `logs/log-[timestamp].log`.

## Troubleshooting

- If Playwright is not installed, run `pip install playwright` and then `python -m playwright install`.
- If Chromium fails to launch, ensure your environment has the required browser dependencies for Playwright.
