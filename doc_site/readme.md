# Documentation Site

This directory contains the source and assets for the project's custom documentation site.

## Getting Started

It's a Flask-based web application that serves the project's documentation.

```bash
pip install -r doc_site/requirements.txt
python doc_site/app.py
```

This will serve the app, typically accessible at `http://127.0.0.1:9050/` in your web browser.

## Mermaid diagrams

Use a fenced `mermaid` block in Markdown or Nim documentation. Describe
the important relationship in the surrounding prose. For screen readers,
you can also add a title and description inside the fence.

```mermaid
flowchart TD
    accTitle: Printing a paragraph
    accDescr: Page preparation and connection run in parallel. Sending needs both.
    A[Copy] --> B[Prepare page]
    A --> C[Connect]
    B --> D[Send]
    C --> D
```

The Flask template loads `static/diagrams.js`. The static exporter copies
this file and rewrites its URL, so both views use the same renderer.
Only pages with diagrams fetch Mermaid from jsDelivr. If JavaScript or
the CDN is unavailable, the escaped source stays visible. A syntax error
affects only its own block. Otherwise, expand **Diagram source** to read
or copy the original text.

Pre-generated SVGs would work offline without JavaScript. They would also
require a renderer and a way to keep generated files in sync with live
Flask edits. Browser rendering keeps the current Python build unchanged.
When upgrading Mermaid, update its pinned URL and SHA-384 integrity value
together in `diagrams.js`.

Start the site as above. From another terminal at the project root, export
to a fresh directory to preview the result.

```bash
python -m tools.site_export --output-dir ./preview-site
python -m unittest doc_site.test_mermaid doc_site.test_markdown_glossary tools.test_site_export
```

Open `preview-site/docs/Understanding-VOL/index.html`. The two branches
should join at “Send when both are ready”. Tab to **Diagram source** and
press Enter to inspect the fence.

For the optional browser test, install Playwright with `python -m pip install
playwright` and `python -m playwright install chromium`. Set `VOL_MERMAID_JS`
to the path of a local copy of the pinned bundle from `diagrams.js`, then
rerun the tests. The test blocks external requests and serves that copy locally.
