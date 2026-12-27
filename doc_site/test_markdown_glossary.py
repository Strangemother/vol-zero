import unittest

from doc_site.app import GLOSSARY, app
from tools.markdown_tool import parse_glossary, to_html


GLOSSARY_SOURCE = """# Glossary

## HHDM

> Higher Half Direct Map (HHDM)

## template

> Nim language compile-time construct
"""


class GlossaryRenderingTests(unittest.TestCase):
    def test_parse_glossary_entries_and_titles(self):
        glossary = parse_glossary(GLOSSARY_SOURCE)

        self.assertEqual(glossary["hhdm"].term, "HHDM")
        self.assertEqual(glossary["hhdm"].title, "Higher Half Direct Map (HHDM)")
        self.assertEqual(glossary["hhdm"].slug, "hhdm")

    def test_annotations_apply_to_prose_but_not_code_or_links(self):
        source = (
            "HHDM and **template**. `HHDM` and [HHDM](https://example.test).\n\n"
            "```nim\nHHDM\n```\n"
        )
        html = str(to_html(source, glossary=parse_glossary(GLOSSARY_SOURCE)))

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
        html = str(to_html(GLOSSARY_SOURCE, glossary=GLOSSARY))

        self.assertIn('<h2 id="hhdm">HHDM</h2>', html)

    def test_app_uses_glossary_for_markdown_and_nim_documentation(self):
        markdown = app.jinja_env.globals["md_to_html"]
        nim_markdown = app.jinja_env.globals["nim_md_to_html"]

        for render in (markdown, nim_markdown):
            self.assertIn(
                'href="/docs/glossary.md#hhdm"',
                str(render("HHDM")),
            )


if __name__ == "__main__":
    unittest.main()
