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
        self.assertIn(b"<h1>Vol Zero</h1>", docs_root.data)
        self.assertNotIn(b"The primary / index file", docs_root.data)
        self.assertIn(b"docs/indicies", docs_root.data)
        self.assertIn(b"docs_index.md", docs_root.data)
        self.assertIn(b'href="/docs/tool"', docs_root.data)
        self.assertIn(b'href="/docs/core/"', docs_root.data)
        self.assertIn(b'href="/docs/indicies/"', docs_root.data)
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
