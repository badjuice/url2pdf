<p align="center"><img src="docs/logo.png" width="96" alt="url2pdf logo"></p>

<h1 align="center">url2pdf</h1>

<p align="center">Save a list of web pages as PDF files, one per page, rendered in Chromium.</p>

<p align="center">
  <img src="docs/terminal.png" height="190" alt="Running url2pdf">
  &nbsp;
  <img src="docs/pdf-page.jpg" height="190" alt="A saved page">
</p>

I made it to help my brother save a few hundred driving-licence exercises from Google Forms without printing each one by hand.

## Use

```bash
pip install -r requirements.txt
python -m playwright install chromium

python url2pdf.py https://example.com https://example.org
python url2pdf.py --file urls.txt --saveto downloads --title "My Report"
```

With no arguments it reads `urls.txt`. Files are named `Page Title - [001 of 120].pdf` and go to `downloads/`; logs go to `logs/`. Other options: `--retries`, `--timeout` (seconds, default 60), `--loglevel debug|info|warning|error`. 4xx pages are skipped, other failures are retried.
