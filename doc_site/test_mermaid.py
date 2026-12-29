import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.parse import urlsplit

from doc_site import app as site
from tools import site_export


EXAMPLE = r"""HHDM

```mermaid
flowchart TD
    accTitle: Copy and send
    accDescr: Send the copy once it is ready.
    A["Copy HHDM & <text>"] --> B["Send"]
```

```mermaid
flowchart TD
    A["Incomplete"
```

```mermaid
flowchart LR
    C --> D
```

```math
a < b
```

```latex
x^2
```

```python
print("HHDM")
```

```unknown
A --> B
```
"""


class MermaidTests(unittest.TestCase):
    def test_flask_printing_diagram(self):
        with site.app.test_client() as client:
            for path in ("/docs/Understanding-VOL", "/docs/Understanding-VOL.md"):
                page = client.get(path)
                self.assertEqual(page.status_code, 200)
                self.assertIn('<pre><code class="language-mermaid">flowchart TD', page.text)
                self.assertIn("Open the Bluetooth connection", page.text)
                self.assertIn('defer src="/static/diagrams.js"', page.text)
                self.assertIn("mathjax@3/es5/tex-chtml.js", page.text)

    def test_markdown_and_nim_keep_escaped_source_and_math(self):
        for render in (site.markdown_to_html, site.nim_markdown_to_html):
            html = str(render(EXAMPLE))
            self.assertEqual(html.count('class="language-mermaid"'), 3)
            self.assertIn("Copy HHDM &amp; &lt;text&gt;", html)
            self.assertIn("C --&gt; D", html)
            self.assertEqual(html.count('class="glossary-ref"'), 1)
            self.assertEqual(html.count('class="math-display"'), 2)
            self.assertIn("\\[\na &lt; b\n\\]", html)
            self.assertIn('class="highlight"', html)
            self.assertIn('class="language-unknown"', html)

    def export_example(self):
        # Crawl a two-page Flask site without a server, network or project writes.
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name).resolve()
        docs = root / "docs"
        (docs / "indicies").mkdir(parents=True)
        (docs / "indicies/index.md").write_text("[Test](/docs/example)", encoding="utf-8")
        (docs / "example.md").write_text(EXAMPLE, encoding="utf-8")
        config = site_export.ExportConfig(
            output_dir=root / "export",
            ignore_patterns=("src/*", "docs/index.html", "docs/glossary.md/*"),
        )

        def fetch(url):
            self.assertTrue(url.startswith(config.base_url))
            with client.get(urlsplit(url).path) as response:
                self.assertEqual(response.status_code, 200, url)
                return response.data, response.mimetype, "utf-8"

        with site.app.test_client() as client, patch.multiple(
            site, PROJECT_ROOT=root, DOCS_ROOT=docs
        ), patch.object(site_export, "fetch_response", fetch):
            site_export.export_site(config)
        return config

    def test_static_export_copies_loader_and_rewrites_relative_urls(self):
        config = self.export_example()
        root = config.output_root
        html = (root / "docs/example/index.html").read_text(encoding="utf-8")
        self.assertIn('src="../../static/diagrams.js"', html)
        self.assertIn('href="../../style.css"', html)
        self.assertIn("mathjax@3/es5/tex-chtml.js", html)
        self.assertIn('class="math-display"', html)
        self.assertIn('class="language-mermaid"', html)
        self.assertIn("C --&gt; D", html)
        manifest = json.loads(config.manifest_path.read_text(encoding="utf-8"))
        self.assertEqual(manifest.count("static/diagrams.js"), 1)
        self.assertEqual(
            (root / "static/diagrams.js").read_bytes(),
            (Path(__file__).parent / "static/diagrams.js").read_bytes(),
        )

    @unittest.skipUnless(os.getenv("VOL_MERMAID_JS"), "Optional local Mermaid browser test")
    def test_browser_keeps_bad_source_and_renders_its_neighbours(self):
        from playwright.sync_api import sync_playwright

        root = self.export_example().output_root
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch()
            page = browser.new_page()
            page.route("https://**", lambda route: route.abort())
            url = (root / "docs/example/index.html").as_uri()
            page.goto(url)
            self.assertEqual(page.locator("code.language-mermaid:visible").count(), 3)

            page.route("**/mermaid@*/dist/mermaid.min.js", lambda route: route.fulfill(
                path=os.environ["VOL_MERMAID_JS"],
                content_type="text/javascript",
                headers={"Access-Control-Allow-Origin": "*"},
            ))
            page.reload()
            page.locator("figure.diagram svg").nth(1).wait_for(timeout=5000)
            self.assertTrue(page.get_by_role("img", name="Copy and send").is_visible())
            fallback = page.locator("code.language-mermaid:visible")
            self.assertIn("Incomplete", fallback.inner_text())
            page.locator("summary").first.press("Enter")
            self.assertIn("Copy HHDM & <text>", page.locator("details[open] code").inner_text())
            browser.close()
