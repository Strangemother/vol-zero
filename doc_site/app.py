import fnmatch
import sys
import json
from pathlib import Path

from flask import Flask, abort, redirect, render_template, send_from_directory, url_for


PROJECT_ROOT = Path(__file__).resolve().parent.parent
SOURCE_ROOT = PROJECT_ROOT / "kernel" / "src"
DOCS_ROOT = PROJECT_ROOT / "docs"
CACHE_ROOT = PROJECT_ROOT / "doc_site" / "cache"
SITE_CONFIG = json.loads(
	(Path(__file__).with_name("config.json")).read_text(encoding="utf-8")
)
UNLISTED_PATTERNS = tuple(SITE_CONFIG.get("unlisted_patterns", ()))
VERSION = (PROJECT_ROOT / "kernel" / "VERSION").read_text(encoding="utf-8").strip()
GITHUB_URL = "https://github.com/Strangemother/vol-zero"
sys.path.insert(0, str(PROJECT_ROOT))

from tools.nim_docs import parse_nim_source
from tools.markdown_tool import (
	parse_glossary,
	code_to_html,
	signature_to_html,
	to_html,
)


app = Flask(__name__)
GLOSSARY_PATH = (DOCS_ROOT / "glossary.md").resolve()
GLOSSARY = parse_glossary(GLOSSARY_PATH.read_text(encoding="utf-8"))


@app.context_processor
def page_location_defaults():
	return {"directory": None, "filename": None}


def page_location(path: Path | None, is_file: bool = False) -> dict[str, str | None]:
	if path is None:
		return {"directory": None, "filename": None}

	relative_path = path.relative_to(PROJECT_ROOT)
	directory_path = relative_path.parent if is_file else relative_path
	directory = directory_path.as_posix()
	if directory == ".":
		directory = None
	return {
		"directory": directory,
		"filename": relative_path.name if is_file else None,
	}


def markdown_to_html(text):
	return to_html(text, glossary=GLOSSARY)


def nim_markdown_to_html(text):
	return to_html(text, "nim", glossary=GLOSSARY)


app.jinja_env.globals["md_to_html"] = markdown_to_html
app.jinja_env.globals["nim_md_to_html"] = nim_markdown_to_html
app.jinja_env.globals["code_to_html"] = code_to_html
app.jinja_env.globals["signature_to_html"] = signature_to_html
app.jinja_env.globals["project_version"] = VERSION
app.jinja_env.globals["github_url"] = GITHUB_URL


@app.get("/")
def home():
	index_path = DOCS_ROOT / "indicies/index.md"
	documentation = index_path.read_text(encoding="utf-8") if index_path.is_file() else None
	return render_template(
		"index.html",
		entries=[],
		documentation=documentation,
		**page_location(index_path if index_path.is_file() else None, is_file=True),
	)


@app.get("/src/")
def source_root():
	index_path = DOCS_ROOT / "indicies/src_index.md"
	documentation = index_path.read_text(encoding="utf-8") if index_path.is_file() else None
	return render_template(
		"src-index.html",
		entries=directory_entries(SOURCE_ROOT),
		documentation=documentation,
		**page_location(
			index_path if index_path.is_file() else SOURCE_ROOT,
			is_file=index_path.is_file(),
		),
	)


def _module_cache_path(source_path: Path) -> Path:
	relative_path = source_path.relative_to(SOURCE_ROOT).with_suffix("")
	cache_name = "_".join(relative_path.parts) + ".json"
	return CACHE_ROOT / cache_name


def _load_module(source_path: Path) -> dict:
	cache_path = _module_cache_path(source_path)
	if cache_path.exists():
		return json.loads(cache_path.read_text(encoding="utf-8"))

	module = parse_nim_source(source_path).to_dict()
	CACHE_ROOT.mkdir(parents=True, exist_ok=True)
	cache_path.write_text(json.dumps(module, indent=2) + "\n", encoding="utf-8")
	return module


def _load_supersheet() -> list[dict[str, str]]:
	sheet_cache_path = CACHE_ROOT / "supersheet.json"
	if sheet_cache_path.exists():
		return json.loads(sheet_cache_path.read_text(encoding="utf-8"))["entries"]

	entries: list[dict[str, str]] = []
	directories: set[str] = set()
	for source_path in sorted(SOURCE_ROOT.rglob("*.nim")):
		relative_path = source_path.relative_to(SOURCE_ROOT).with_suffix("")
		module_name = ".".join(relative_path.parts)
		for index in range(1, len(relative_path.parts)):
			directory_name = ".".join(relative_path.parts[:index])
			if directory_name not in directories:
				directories.add(directory_name)
				directory_url = "/src/" + "/".join(relative_path.parts[:index]) + "/"
				entries.append({
					"kind": "dir",
					"name": directory_name,
					"url": directory_url,
				})

		module_url = "/src/" + relative_path.as_posix()
		entries.append({"kind": "module", "name": module_name, "url": module_url})
		module = _load_module(source_path)
		for declaration in module["declarations"]:
			entries.append({
				"kind": "declaration",
				"name": declaration["name"],
				"full_name": f"{module_name}.{declaration['name']}",
				"url": f"{module_url}#declaration-{declaration['line']}",
			})

	CACHE_ROOT.mkdir(parents=True, exist_ok=True)
	sheet_cache_path.write_text(
		json.dumps({"entries": entries}, indent=2) + "\n",
		encoding="utf-8",
	)
	return entries


@app.get("/sheet/")
def sheet():
	return render_template("sheet.html", entries=_load_supersheet())


@app.get("/docs/<path:requested_path>")
def documentation_view(requested_path: str):
	path = requested_path.strip("/")
	document_path = (DOCS_ROOT / path).resolve()
	if not document_path.suffix:
		if document_path.is_dir():
			return documentation_directory_view(document_path)
		document_path = document_path.with_suffix(".md")
	try:
		document_path.relative_to(DOCS_ROOT.resolve())
	except ValueError:
		abort(404)
	if document_path.is_file() and document_path.suffix.lower() != ".md":
		return send_from_directory(DOCS_ROOT, document_path.relative_to(DOCS_ROOT).as_posix())
	if not document_path.is_file() or document_path.suffix.lower() != ".md":
		abort(404)

	return render_documentation_file(document_path)


def render_documentation_file(
	document_path: Path,
	entries: list[dict[str, str]] | None = None,
):
	relative_path = document_path.relative_to(DOCS_ROOT).with_suffix("")
	parent_path = relative_path.parent
	parent_url = "/docs/"
	if str(parent_path) != ".":
		parent_url += parent_path.as_posix().strip("/") + "/"
	documentation = document_path.read_text(encoding="utf-8")
	return render_template(
		"doc-file.html",
		module=None,
		documentation=documentation,
		file_content=None,
		asset_type='markdown-doc',
		file_extension="md",
		parent_url=parent_url,
		source_path=f"docs/{relative_path.as_posix()}",
		entries=entries,
		**page_location(document_path, is_file=True),
	)


@app.get("/docs/")
def documentation_root():
	index_path = DOCS_ROOT / "indicies" / "docs_index.md"
	if not index_path.is_file():
		# abort(404)
		return documentation_directory_view(DOCS_ROOT)
	return render_documentation_file(
		index_path,
		entries=documentation_directory_entries(DOCS_ROOT),
	)


def documentation_directory_view(directory: Path):
	try:
		directory.relative_to(DOCS_ROOT.resolve())
	except ValueError:
		abort(404)
	if not directory.is_dir():
		abort(404)

	relative_path = directory.relative_to(DOCS_ROOT)
	parent_url = "/docs/"
	if str(relative_path) != ".":
		parent_path = relative_path.parent
		if str(parent_path) != ".":
			parent_url += parent_path.as_posix().strip("/") + "/"
	readme_path = readme_path_for(directory)
	return render_template(
		"directory.html",
		directory_path=f"docs/{relative_path.as_posix()}" if str(relative_path) != "." else "docs",
		parent_url=parent_url,
		asset_type='markdown-doc',
		documentation=readme_path.read_text(encoding="utf-8") if readme_path else None,
		entries=documentation_directory_entries(directory),
		**page_location(directory),
	)


def documentation_directory_entries(directory: Path) -> list[dict[str, str]]:
	entries = []
	for path in sorted(directory.iterdir(), key=lambda item: (not item.is_dir(), item.name.lower())):
		if _is_unlisted_documentation_path(path):
			continue
		relative_path = path.relative_to(DOCS_ROOT)
		if path.is_dir():
			url = "/docs/" + relative_path.as_posix().strip("/") + "/"
			name = path.name
		elif path.is_file():
			url_path = relative_path.with_suffix("") if path.suffix.lower() == ".md" else relative_path
			url = "/docs/" + url_path.as_posix().strip("/")
			name = path.stem if path.suffix.lower() == ".md" else path.name
		else:
			continue
		entries.append({
			"name": name,
			"kind": "directory" if path.is_dir() else "file",
			"url": url,
		})
	return entries


def _is_unlisted_documentation_path(path: Path) -> bool:
	relative_path = path.relative_to(DOCS_ROOT)
	if path.is_dir():
		pattern_path = relative_path.as_posix() + "/"
	elif path.suffix.lower() == ".md":
		pattern_path = relative_path.with_suffix("").as_posix()
	else:
		pattern_path = relative_path.as_posix()
	return any(
		fnmatch.fnmatchcase(pattern_path, pattern)
		for pattern in UNLISTED_PATTERNS
	)


def source_path_for(requested_path: str) -> Path:
	path = requested_path.strip("/")
	candidate = (SOURCE_ROOT / path).resolve()
	if candidate.is_dir() or candidate.is_file() or Path(path).suffix:
		return candidate
	return (SOURCE_ROOT / f"{path}.nim").resolve()


def readme_path_for(directory: Path) -> Path | None:
	for path in directory.iterdir():
		if path.is_file() and path.name.lower() == "readme.md":
			return path
	return None


def directory_entries(directory: Path) -> list[dict[str, str]]:
	entries = []
	for path in sorted(directory.iterdir(), key=lambda item: (not item.is_dir(), item.name.lower())):
		if path.is_dir() or path.is_file():
			relative_path = path.relative_to(SOURCE_ROOT)
			url_path = relative_path if path.is_dir() or path.suffix != ".nim" else relative_path.with_suffix("")
			url = "/src/" + url_path.as_posix().strip("/")
			if path.is_dir():
				url += "/"
			entries.append({
				"name": path.stem if path.suffix == ".nim" else path.name,
				"kind": "directory" if path.is_dir() else "file",
				"url": url,
			})
	return entries


def parent_url_for(relative_path: Path) -> str:
	parent = relative_path.parent
	if str(parent) == ".":
		return "/src/"
	return "/src/" + parent.as_posix().strip("/") + "/"


def _documentation_asset_response(requested_path: str):
	document_asset_path = (DOCS_ROOT / requested_path.strip("/")).resolve()
	try:
		document_asset_path.relative_to(DOCS_ROOT.resolve())
	except ValueError:
		return None
	if document_asset_path.is_file() and document_asset_path.suffix.lower() != ".md":
		return send_from_directory(DOCS_ROOT, document_asset_path.relative_to(DOCS_ROOT).as_posix())


@app.get("/src/<path:requested_path>")
def source_file_view(requested_path: str):
	asset_response = _documentation_asset_response(requested_path)
	if asset_response is not None:
		return asset_response

	source_path = source_path_for(requested_path)
	try:
		source_path.relative_to(SOURCE_ROOT.resolve())
	except ValueError:
		abort(404)
	if source_path.is_dir():
		relative_path = source_path.relative_to(SOURCE_ROOT)
		readme_path = readme_path_for(DOCS_ROOT / relative_path) if (DOCS_ROOT / relative_path).is_dir() else None
		documentation = readme_path.read_text(encoding="utf-8") if readme_path else None
		return render_template(
			"directory.html",
			directory_path=relative_path.as_posix(),
			parent_url=parent_url_for(relative_path),
			asset_type='file-doc',
			documentation=documentation,
			entries=directory_entries(source_path),
			**page_location(source_path),
		)
	if not source_path.is_file():
		abort(404)

	relative_source_path = source_path.relative_to(SOURCE_ROOT)
	relative_path = relative_source_path.with_suffix("")
	display_source_path = (
		relative_path if source_path.suffix == ".nim" else relative_source_path
	)
	doc_path = DOCS_ROOT / relative_path.with_suffix(".md")
	documentation = doc_path.read_text(encoding="utf-8") if doc_path.is_file() else None
	file_content = source_path.read_text(encoding="utf-8", errors="replace")
	module = parse_nim_source(source_path) if source_path.suffix == ".nim" else None
	return render_template(
		"file.html",
		module=module.to_dict() if module else None,
		documentation=documentation,
		file_content=file_content,
		asset_type='file-doc',
		file_extension=source_path.suffix.lstrip(".").lower(),
		parent_url=parent_url_for(relative_path),
		source_path=display_source_path.as_posix(),
		**page_location(source_path, is_file=True),
	)


@app.get("/<path:requested_path>")
def legacy_source_view(requested_path: str):
	asset_response = _documentation_asset_response(requested_path)
	if asset_response is not None:
		return asset_response

	source_path = source_path_for(requested_path)
	try:
		source_path.relative_to(SOURCE_ROOT.resolve())
	except ValueError:
		abort(404)
	if not source_path.exists():
		abort(404)

	target = url_for(
		"source_file_view",
		requested_path=requested_path.strip("/"),
	)
	if source_path.is_dir() and requested_path.endswith("/"):
		target += "/"
	return redirect(target, code=308)


def main(host: str = "127.0.0.1", port: int = 9050, debug: bool = True):
	app.run(debug=debug, host=host, port=port)


if __name__ == "__main__":
	main()
