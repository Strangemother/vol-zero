import unittest

from doc_site.app import GLOSSARY, app
from tools.markdown_tool import parse_glossary, strip_frontmatter, to_html


GLOSSARY_SOURCE = """# Glossary

## HHDM

> Higher Half Direct Map (HHDM)

## template

> Nim language compile-time construct
"""

GLOSSARY_WITH_FRONTMATTER = """---
title: Glossary
tag: h2
---

# Glossary

## HHDM

> Higher Half Direct Map (HHDM)

## template

> Nim language compile-time construct
"""


class GlossaryRenderingTests(unittest.TestCase):
    def test_parse_glossary_entries_and_titles(self):
        glossary = parse_glossary(GLOSSARY_WITH_FRONTMATTER)

        self.assertEqual(glossary["hhdm"].term, "HHDM")
        self.assertEqual(glossary["hhdm"].title, "Higher Half Direct Map (HHDM)")
        self.assertEqual(glossary["hhdm"].slug, "hhdm")
        self.assertEqual(glossary["hhdm"].heading_level, 2)

    def test_annotations_apply_to_prose_but_not_code_or_links(self):
        source = (
            "HHDM and **template**. `HHDM` and [HHDM](https://example.test).\n\n"
            "```nim\nHHDM\n```\n"
        )
        html = str(to_html(source, glossary=parse_glossary(GLOSSARY_WITH_FRONTMATTER)))

        self.assertEqual(html.count("<abbr "), 2)
        self.assertIn(
            '<a class="glossary-ref" href="/docs/glossary.md#hhdm">'
            '<abbr title="Higher Half Direct Map (HHDM)">HHDM</abbr></a>',
            html,
        )
        self.assertIn('<code>HHDM</code>', html)
        self.assertIn('<a href="https://example.test">HHDM</a>', html)
        self.assertIn('class="highlight"', html)

    def test_glossary_heading_gets_github_style_anchor(self):
        html = str(to_html(GLOSSARY_WITH_FRONTMATTER, glossary=GLOSSARY))

        self.assertIn('<h2 id="hhdm">HHDM</h2>', html)

    def test_tag_selects_term_heading_level_and_frontmatter_is_removed(self):
        source = """---
tag: h3
---

# Glossary

### Term

> A sample term
"""
        glossary = parse_glossary(source)
        html = str(to_html(strip_frontmatter(source), glossary=glossary))

        self.assertEqual(glossary["term"].heading_level, 3)
        self.assertIn('<h3 id="term">Term</h3>', html)
        self.assertNotIn("<h2>tag: h3</h2>", html)

    def test_markdown_renderer_strips_frontmatter_from_any_markdown(self):
        source = """---
title: Example
tags:
  - kernel
  - docs
---

# Visible content
"""
        html = str(to_html(source))

        self.assertIn("<h1>Visible content</h1>", html)
        self.assertNotIn("title: Example", html)
        self.assertNotIn("tags:", html)
        self.assertEqual(strip_frontmatter("# No metadata\n"), "# No metadata\n")

    def test_math_fences_render_as_mathjax_display_math(self):
        source = """```math
V(t)=\\sum_{i=0}^{5}t_i 3^{5-i}
```

```
ordinary code
```
"""
        html = str(to_html(source))

        math_start = '<div class="math-display">\\[\n'
        math_end = '\\]</div>'
        self.assertIn(math_start, html)
        math_content = html.split(math_start, 1)[1].split(math_end, 1)[0]
        self.assertTrue(math_content.strip())
        self.assertIn(math_end, html)
        self.assertIn("<pre><code>", html)

    def test_markdown_tables_render_as_html_tables(self):
        source = """| Column | Value |
| --- | ---: |
| Entry | 3 |
"""
        html = str(to_html(source))

        self.assertIn("<table>", html)
        self.assertIn("<thead>", html)
        self.assertIn("<tbody>", html)
        self.assertEqual(html.count("<tr>"), 2)

    def test_documentation_page_renders_markdown_tables(self):
        with app.test_client() as client:
            page = client.get("/docs/kernel/memory/ternary-particles")

        self.assertEqual(page.status_code, 200)
        self.assertIn(b"<table>", page.data)
        self.assertIn(b"<thead>", page.data)
        self.assertIn(b"<tbody>", page.data)

    def test_unlisted_documentation_entries_remain_directly_accessible(self):
        with app.test_client() as client:
            page = client.get("/docs/")
            hidden_pages = [
                client.get("/docs/scratch/"),
                client.get("/docs/logo/"),
                client.get("/docs/indicies/"),
                client.get("/docs/license"),
            ]

        listing = page.data.split(b'<ul class="file-list">', 1)[1].split(
            b"</ul>",
            1,
        )[0]
        for path in (b"scratch/", b"logo/", b"indicies/", b"license"):
            self.assertNotIn(b'href="/docs/' + path + b'"', listing)
        self.assertTrue(all(hidden_page.status_code == 200 for hidden_page in hidden_pages))

    def test_base_template_loads_mathjax(self):
        with app.test_client() as client:
            page = client.get("/")

        self.assertEqual(page.status_code, 200)
        self.assertIn(
            b"https://cdn.jsdelivr.net/npm/mathjax@3/es5/tex-chtml.js",
            page.data,
        )

    def test_app_uses_glossary_for_markdown_and_nim_documentation(self):
        markdown = app.jinja_env.globals["md_to_html"]
        nim_markdown = app.jinja_env.globals["nim_md_to_html"]

        for render in (markdown, nim_markdown):
            self.assertIn(
                'href="/docs/glossary.md#hhdm"',
                str(render("HHDM")),
            )

    def test_source_and_documentation_have_distinct_routes(self):
        with app.test_client() as client:
            root = client.get("/")
            source_root = client.get("/src/")
            source_file = client.get("/src/core/serial")
            legacy_source = client.get("/core/serial")
            docs_root = client.get("/docs/")
            glossary_page = client.get("/docs/glossary")

        self.assertEqual(root.status_code, 200)
        self.assertEqual(source_root.status_code, 200)
        self.assertIn(b"/src/core/", source_root.data)
        self.assertEqual(source_file.status_code, 200)
        self.assertEqual(legacy_source.status_code, 308)
        self.assertEqual(legacy_source.location, "/src/core/serial")
        self.assertEqual(docs_root.status_code, 200)
        self.assertRegex(docs_root.data, rb"<h1>[^<]+</h1>")
        self.assertIn(b"docs/indicies", docs_root.data)
        self.assertIn(b"docs_index.md", docs_root.data)
        self.assertIn(b'href="/docs/tool"', docs_root.data)
        self.assertIn(b'href="/docs/core/"', docs_root.data)
        self.assertEqual(glossary_page.status_code, 200)
        self.assertNotIn(b"title: Glossary", glossary_page.data)
        self.assertNotIn(b"tag: h2", glossary_page.data)
        self.assertIn(b'<h2 id="vol">VOL</h2>', glossary_page.data)

    def test_rendered_pages_show_file_location_or_none_for_filename(self):
        with app.test_client() as client:
            docs_index = client.get("/")
            source_index = client.get("/src/")
            docs_file = client.get("/docs/glossary")
            source_file = client.get("/src/core/serial")
            source_directory = client.get("/src/core/")
            sheet = client.get("/sheet/")

        self.assertIn(b"docs/indicies", docs_index.data)
        self.assertIn(b"index.md", docs_index.data)
        self.assertIn(b"docs/indicies", source_index.data)
        self.assertIn(b"src_index.md", source_index.data)
        self.assertIn(b"docs/glossary.md", docs_file.data)
        self.assertIn(b"kernel/src/core", source_file.data)
        self.assertIn(b"serial.nim", source_file.data)
        self.assertIn(b"kernel/src/core", source_directory.data)
        self.assertNotIn(b"kernel/src/core/None", source_directory.data)
        self.assertEqual(sheet.status_code, 200)


if __name__ == "__main__":
    unittest.main()
