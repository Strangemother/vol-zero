import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from tools.site_export import (
    ExportConfig,
    Route,
    export_site,
    load_config,
    normalize_route,
    url_for_route,
)


class SiteExportBinaryResponseTests(unittest.TestCase):
    def test_binary_linked_route_is_saved_without_text_decoding(self):
        responses = [
            self.make_response(b"body {}", "text/css"),
            self.make_response(
                b'<a href="/assets/font.bin">Download</a>',
                "text/html",
            ),
            self.make_response(b"\xb0\x00", "application/octet-stream"),
        ]

        with tempfile.TemporaryDirectory() as output_dir:
            config = ExportConfig(
                base_url="http://example.test/",
                output_dir=Path(output_dir),
            )

            with patch("tools.site_export.urlopen", side_effect=responses):
                export_site(config)

            asset_path = Path(output_dir) / "assets/font.bin"
            self.assertEqual(asset_path.read_bytes(), b"\xb0\x00")

    def test_relative_routes_resolve_from_the_current_page(self):
        route = normalize_route(
            "../tool.md",
            "http://example.test/",
            ExportConfig(),
            current_path="/docs/indicies/index",
        )

        self.assertEqual(route, Route("/docs/tool.md"))

    def test_route_urls_encode_spaces_for_http_requests(self):
        self.assertEqual(
            url_for_route(
                "http://example.test/",
                "/docs/scratch/notes with spaces",
            ),
            "http://example.test/docs/scratch/notes%20with%20spaces",
        )

    def test_dev_only_dirs_are_loaded_and_skipped_during_scrape(self):
        responses = [
            self.make_response(b"body {}", "text/css"),
            self.make_response(
                b'<a href="/docs/scratch/private">Docs</a>'
                b'<a href="/src/scratch/private">Source</a>'
                b'<img src="/docs/scratch/image.png">',
                "text/html",
            ),
        ]

        with tempfile.TemporaryDirectory() as temporary_dir:
            root = Path(temporary_dir)
            config_path = root / "config.json"
            config_path.write_text(
                json.dumps({
                    "base_url": "http://example.test/",
                    "output_dir": "site",
                    "dev_only_dirs": ["scratch/", "scratch/**"],
                }),
                encoding="utf-8",
            )
            config = load_config(config_path)

            with patch(
                "tools.site_export.urlopen",
                side_effect=responses,
            ) as open_url:
                export_site(config)

            self.assertEqual(open_url.call_count, 2)
            self.assertFalse(
                (config.output_root / "docs/scratch/private/index.html").exists()
            )
            self.assertFalse(
                (config.output_root / "src/scratch/private/index.html").exists()
            )
            index_html = (config.output_root / "index.html").read_text(
                encoding="utf-8"
            )
            self.assertEqual(index_html.count('href="#"'), 2)

    def test_unlisted_routes_are_exported_unless_dev_only(self):
        responses = [
            self.make_response(b"body {}", "text/css"),
            self.make_response(b"<html></html>", "text/html"),
            self.make_response(
                b'<a href="/docs/hidden/nested">Nested</a>',
                "text/html",
            ),
            self.make_response(b"<html></html>", "text/html"),
            self.make_response(b"<html></html>", "text/html"),
        ]

        with tempfile.TemporaryDirectory() as temporary_dir:
            root = Path(temporary_dir)
            docs_root = root / "docs"
            (docs_root / "hidden").mkdir(parents=True)
            (docs_root / "dev-only").mkdir()
            (docs_root / "license.md").write_text("# License", encoding="utf-8")
            config_path = root / "config.json"
            config_path.write_text(
                json.dumps({
                    "base_url": "http://example.test/",
                    "output_dir": "site",
                    "unlisted_patterns": ["hidden/", "dev-only/", "license"],
                    "dev_only_dirs": ["dev-only/"],
                }),
                encoding="utf-8",
            )
            config = load_config(config_path)

            with patch("tools.site_export.PROJECT_ROOT", root):
                with patch(
                    "tools.site_export.urlopen",
                    side_effect=responses,
                ) as open_url:
                    export_site(config)

            self.assertEqual(open_url.call_count, len(responses))
            self.assertEqual(
                config.unlisted_patterns,
                ("hidden/", "dev-only/", "license"),
            )
            self.assertTrue(
                (config.output_root / "docs/hidden/index.html").is_file()
            )
            self.assertTrue(
                (config.output_root / "docs/hidden/nested/index.html").is_file()
            )
            self.assertTrue(
                (config.output_root / "docs/license/index.html").is_file()
            )
            self.assertFalse(
                (config.output_root / "docs/dev-only/index.html").exists()
            )

    @staticmethod
    def make_response(body, content_type):
        response = MagicMock()
        response.__enter__.return_value = response
        response.read.return_value = body
        response.headers.get_content_charset.return_value = "utf-8"
        response.headers.get_content_type.return_value = content_type
        return response


if __name__ == "__main__":
    unittest.main()
