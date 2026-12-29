"""Centralized Markdown parsing for the VOL documentation tools."""

from dataclasses import dataclass
from html import escape as escape_html
import re
from typing import Any, Mapping

from markupsafe import Markup, escape
import mistune
from pygments import highlight
from pygments.formatters import HtmlFormatter
from pygments.lexers import get_lexer_by_name
from pygments.util import ClassNotFound


_FORMATTER = HtmlFormatter()
_INLINE_FORMATTER = HtmlFormatter(nowrap=True)
_AST_MARKDOWN = mistune.create_markdown(renderer="ast")


class _HighlightRenderer(mistune.HTMLRenderer):
    def __init__(self, default_language: str | None = None, **kwargs):
        super().__init__(**kwargs)
        self.default_language = default_language

    def block_code(self, code: str, info: str | None = None) -> str:
        language = (info or "").strip().split(None, 1)[0] if info else self.default_language
        if language and language.lower() == "mermaid":
            # Keep the escaped source intact even if a Mermaid lexer is installed.
            return super().block_code(code, "mermaid")
        if language and language.lower() in {"math", "latex"}:
            return f'<div class="math-display">\\[\n{escape_html(code)}\\]</div>\n'
        if language:
            try:
                lexer = get_lexer_by_name(language)
            except ClassNotFound:
                lexer = None
            if lexer is not None:
                return highlight(code, lexer, _FORMATTER)
        return super().block_code(code, info)


@dataclass(frozen=True)
class GlossaryTerm:
    term: str
    title: str
    slug: str
    heading_level: int


def _plain_text(tokens: list[dict[str, Any]]) -> str:
    parts = []
    for token in tokens:
        if "raw" in token:
            parts.append(str(token["raw"]))
        elif token["type"] in {"softbreak", "linebreak"}:
            parts.append(" ")
        elif "children" in token:
            parts.append(_plain_text(token["children"]))
    return "".join(parts)


def _github_heading_slug(text: str) -> str:
    slug = re.sub(r"[^\w -]", "", text.lower()).strip()
    slug = re.sub(r"\s+", "-", slug)
    return re.sub(r"-+", "-", slug)


def _split_frontmatter(text: str) -> tuple[dict[str, str], str]:
    lines = text.splitlines(keepends=True)
    if not lines or lines[0].strip() != "---":
        raise ValueError("Glossary frontmatter must start with '---'")

    closing_index = next(
        (index for index, line in enumerate(lines[1:], start=1) if line.strip() == "---"),
        None,
    )
    if closing_index is None:
        raise ValueError("Glossary frontmatter is missing its closing '---'")

    metadata: dict[str, str] = {}
    for line in lines[1:closing_index]:
        if not line.strip():
            continue
        key, separator, value = line.partition(":")
        if not separator or not key.strip():
            raise ValueError(f"Invalid glossary frontmatter line: {line.strip()!r}")
        key = key.strip()
        if key in metadata:
            raise ValueError(f"Duplicate glossary frontmatter key: {key}")
        metadata[key] = value.strip()

    return metadata, "".join(lines[closing_index + 1:])


def strip_frontmatter(text: str) -> str:
    lines = text.splitlines(keepends=True)
    if not lines or lines[0].strip() != "---":
        return text

    closing_index = next(
        (index for index, line in enumerate(lines[1:], start=1) if line.strip() == "---"),
        None,
    )
    if closing_index is None:
        raise ValueError("Markdown frontmatter is missing its closing '---'")
    return "".join(lines[closing_index + 1:])


def parse_glossary(text: str) -> dict[str, GlossaryTerm]:
    metadata, markdown = _split_frontmatter(text)
    tag = metadata.get("tag", "").lower()
    tag_match = re.fullmatch(r"h([2-6])", tag)
    if not tag_match:
        raise ValueError("Glossary frontmatter 'tag' must be h2 through h6")

    heading_level = int(tag_match.group(1))
    tokens = _AST_MARKDOWN(markdown)
    glossary: dict[str, GlossaryTerm] = {}
    slug_counts: dict[str, int] = {}
    in_glossary = False

    for index, token in enumerate(tokens):
        if token["type"] != "heading":
            continue

        level = token.get("attrs", {}).get("level")
        heading_text = _plain_text(token.get("children", [])).strip()
        if level == 1 and heading_text.casefold() == "glossary":
            in_glossary = True
            continue
        if not in_glossary or level != heading_level:
            continue

        term = heading_text
        key = term.casefold()
        if key in glossary:
            raise ValueError(f"Duplicate glossary term: {term}")

        quote_index = index + 1
        while (
            quote_index < len(tokens)
            and tokens[quote_index]["type"] == "blank_line"
        ):
            quote_index += 1
        quote = tokens[quote_index] if quote_index < len(tokens) else None
        if quote is None or quote["type"] != "block_quote":
            raise ValueError(
                f"Glossary term {term!r} must be followed by a blockquote title"
            )
        title = _plain_text(quote.get("children", [])).strip()
        if not title:
            raise ValueError(f"Glossary term {term!r} has an empty title")

        base_slug = _github_heading_slug(term)
        if not base_slug:
            raise ValueError(f"Glossary term {term!r} has no usable heading slug")
        occurrence = slug_counts.get(base_slug, 0)
        slug_counts[base_slug] = occurrence + 1
        slug = base_slug if occurrence == 0 else f"{base_slug}-{occurrence}"

        glossary[key] = GlossaryTerm(term, title, slug, heading_level)

    if not glossary:
        raise ValueError("No glossary terms were found under the Glossary heading")
    return glossary


class _GlossaryRenderer(_HighlightRenderer):
    def __init__(
        self,
        glossary: Mapping[str, GlossaryTerm],
        glossary_url: str,
        default_language: str | None = None,
        **kwargs,
    ):
        super().__init__(default_language=default_language, **kwargs)
        self.glossary = glossary
        self.glossary_url = glossary_url
        self._annotation_suppressed = 0
        terms = sorted(
            (entry.term for entry in glossary.values()),
            key=lambda term: (-len(term), term.casefold()),
        )
        self._term_pattern = re.compile(
            r"(?<!\w)(" + "|".join(re.escape(term) for term in terms) + r")(?!\w)",
            re.IGNORECASE,
        )

    def text(self, text: str) -> str:
        if self._annotation_suppressed:
            return super().text(text)
        return self._term_pattern.sub(self._render_term, text)

    def _render_term(self, match: re.Match[str]) -> str:
        matched_term = match.group(0)
        entry = self.glossary[matched_term.casefold()]
        href = escape_html(f"{self.glossary_url}#{entry.slug}", quote=True)
        title = escape_html(entry.title, quote=True)
        label = escape_html(matched_term)
        return (
            f'<a class="glossary-ref" href="{href}"><abbr title="{title}">'
            f"{label}</abbr></a>"
        )

    def render_token(self, token: dict[str, Any], state) -> str:
        token_type = token["type"]
        if token_type == "heading":
            attrs = token.setdefault("attrs", {})
            term = _plain_text(token.get("children", [])).strip()
            entry = self.glossary.get(term.casefold())
            if entry and attrs.get("level") == entry.heading_level:
                attrs["id"] = entry.slug

        if token_type in {"heading", "image", "link"}:
            self._annotation_suppressed += 1
            try:
                return super().render_token(token, state)
            finally:
                self._annotation_suppressed -= 1
        return super().render_token(token, state)


_MARKDOWN = mistune.create_markdown(
    renderer=_HighlightRenderer(escape=False),
    plugins=["table"],
    escape=False,
)
_NIM_MARKDOWN = mistune.create_markdown(
    renderer=_HighlightRenderer(default_language="nim", escape=False),
    plugins=["table"],
    escape=False,
)


def code_to_html(text: str, language: str) -> Markup:
    """Render a source file with syntax highlighting when its language is known."""

    lexer_name = {"h": "c", "hh": "cpp", "hpp": "cpp"}.get(language.lower(), language.lower())
    try:
        lexer = get_lexer_by_name(lexer_name)
    except ClassNotFound:
        return Markup("<pre><code>") + escape(text) + Markup("</code></pre>")
    return Markup(highlight(text, lexer, _FORMATTER))


def signature_to_html(signature: str) -> Markup:
    """Render a Nim declaration signature as inline highlighted HTML."""

    lexer = get_lexer_by_name("nim")
    return Markup(highlight(signature, lexer, _INLINE_FORMATTER).strip())


def to_html(
    text: str | None,
    language: str | None = None,
    *,
    glossary: Mapping[str, GlossaryTerm] | None = None,
    glossary_url: str = "/docs/glossary.md",
) -> Markup:
    """Convert trusted Markdown text, including raw HTML, to HTML."""

    if not text:
        return Markup("")
    text = strip_frontmatter(text)
    if not text:
        return Markup("")
    if glossary:
        renderer = _GlossaryRenderer(
            glossary,
            glossary_url,
            default_language="nim" if language in {"nim", "nimrod"} else None,
            escape=False,
        )
        markdown = mistune.create_markdown(
            renderer=renderer,
            plugins=["table"],
            escape=False,
        )
    else:
        markdown = _NIM_MARKDOWN if language in {"nim", "nimrod"} else _MARKDOWN
    return Markup(markdown(text))
