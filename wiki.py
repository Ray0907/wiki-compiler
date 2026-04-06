from __future__ import annotations

import json
import os
import re
import sys
from dataclasses import dataclass
from datetime import date, datetime
from html import unescape
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import click
import yaml


SCHEMA_PATH = Path("schema.yaml")
OUTPUT_DIR = Path("vault") / "agent"
MODEL_NAME = "claude-sonnet-4-6"
MAX_SOURCE_CHARS = 20000
RESERVED_PAGES: frozenset[str] = frozenset({"index.md", "log.md"})


class WikiCompilerError(Exception):
    """Base exception for user-facing wiki compiler errors."""


@dataclass(frozen=True)
class CompiledPage:
    title: str
    url: str
    summary: str
    categories: list[str]
    tags: list[str]
    key_concepts: list[str]
    date_compiled: str


@click.group()
def cli() -> None:
    """Wiki Compiler CLI."""


@cli.command()
@click.argument("url")
def add(url: str) -> None:
    """Fetch a URL and compile it into a wiki page."""
    try:
        schema = load_schema(SCHEMA_PATH)
        api_key = require_api_key()
        output_path = add_document(url=url, schema=schema, api_key=api_key, output_dir=OUTPUT_DIR)
    except WikiCompilerError as exc:
        fail(str(exc))
    except Exception as exc:  # pragma: no cover - defensive fallback
        fail(f"Unexpected failure: {exc}")

    click.echo(f"Written: {output_path.as_posix()}")


@cli.command()
@click.argument("question")
def query(question: str) -> None:
    """Answer a question using the local wiki vault as context."""
    try:
        api_key = require_api_key()
        answer = query_vault(question=question, api_key=api_key, output_dir=OUTPUT_DIR)
    except WikiCompilerError as exc:
        fail(str(exc))
    except Exception as exc:  # pragma: no cover - defensive fallback
        fail(f"Unexpected failure: {exc}")

    click.echo(answer)


@cli.command()
def lint() -> None:
    """Audit the wiki vault for contradictions, orphans, and missing cross-references."""
    try:
        api_key = require_api_key()
        report = lint_vault(api_key=api_key, output_dir=OUTPUT_DIR)
        append_log(OUTPUT_DIR, "LINT", report.splitlines()[0][:80] if report else "complete")
    except WikiCompilerError as exc:
        fail(str(exc))
    except Exception as exc:  # pragma: no cover
        fail(f"Unexpected failure: {exc}")

    click.echo(report)


def load_schema(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise WikiCompilerError(f"Failed to load schema: {path} not found")

    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except yaml.YAMLError as exc:
        raise WikiCompilerError(f"Failed to load schema: {exc}") from exc

    if not isinstance(data, dict):
        raise WikiCompilerError("Failed to load schema: schema.yaml must contain a mapping")

    return data


def require_api_key() -> str:
    api_key = os.environ.get("ANTHROPIC_API_KEY", "").strip()
    if not api_key:
        raise WikiCompilerError("ANTHROPIC_API_KEY not set")
    return api_key


def add_document(*, url: str, schema: dict[str, Any], api_key: str, output_dir: Path) -> Path:
    html = fetch_url(url)
    compiled = compile_with_claude(url=url, html=html, schema=schema, api_key=api_key)
    page = normalize_compiled_page(compiled=compiled, url=url, schema=schema)
    output_path = write_markdown(page=page, schema=schema, output_dir=output_dir)
    update_index(output_dir)
    append_log(output_dir, "ADD", f"{url} → {output_path.name}")
    return output_path


def fetch_url(url: str) -> str:
    validate_url(url)

    try:
        import httpx
    except ImportError as exc:  # pragma: no cover - dependency issue
        raise WikiCompilerError("Failed to fetch URL: httpx is not installed") from exc

    try:
        with httpx.Client(follow_redirects=True, timeout=20.0) as client:
            response = client.get(url)
            response.raise_for_status()
    except httpx.HTTPError as exc:
        raise WikiCompilerError(f"Failed to fetch URL: {exc}") from exc

    return response.text


def validate_url(url: str) -> None:
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise WikiCompilerError("Failed to fetch URL: Invalid URL")


def compile_with_claude(*, url: str, html: str, schema: dict[str, Any], api_key: str) -> dict[str, Any]:
    try:
        from anthropic import Anthropic
    except ImportError as exc:  # pragma: no cover - dependency issue
        raise WikiCompilerError("Anthropic SDK is not installed") from exc

    allowed_categories = schema.get("categories", [])
    backlink_rules = schema.get("backlinks", {})
    source_text = extract_text_from_html(html)
    prompt = build_prompt(
        url=url,
        source_text=source_text,
        allowed_categories=allowed_categories,
        min_concepts=int(backlink_rules.get("min_concepts", 2)),
        max_concepts=int(backlink_rules.get("max_concepts", 8)),
    )

    client = Anthropic(api_key=api_key)
    response = client.messages.create(
        model=MODEL_NAME,
        max_tokens=1200,
        temperature=0,
        messages=[{"role": "user", "content": prompt}],
    )
    return parse_claude_json(extract_text_blocks(response))


def build_prompt(
    *,
    url: str,
    source_text: str,
    allowed_categories: list[str],
    min_concepts: int,
    max_concepts: int,
) -> str:
    category_list = ", ".join(allowed_categories)
    return (
        "You are compiling a source into a structured wiki entry.\n"
        "Return JSON only with this exact shape:\n"
        '{"title": "...", "summary": "...", "key_concepts": ["..."], "categories": ["..."], "tags": ["..."]}\n'
        f"Source URL: {url}\n"
        f"Allowed categories: {category_list}\n"
        f"Key concepts: return between {min_concepts} and {max_concepts} concepts.\n"
        "Rules:\n"
        "- Summary must be at least one complete sentence.\n"
        "- Categories must only use values from the allowed categories list.\n"
        "- Tags should be short, lowercase-friendly labels.\n"
        "- Do not include markdown fences or commentary.\n"
        "Source content follows:\n\n"
        f"{source_text}"
    )


def query_vault(*, question: str, api_key: str, output_dir: Path) -> str:
    index_path = output_dir / "index.md"
    if index_path.exists():
        index_text = index_path.read_text(encoding="utf-8")
        filenames = select_relevant_pages(question=question, index_text=index_text, api_key=api_key)
        vault_text = (
            load_selected_vault_pages(output_dir=output_dir, filenames=filenames)
            if filenames
            else load_vault_pages(output_dir)
        )
    else:
        vault_text = load_vault_pages(output_dir)

    prompt = build_query_prompt(question=question, vault_text=vault_text)

    try:
        from anthropic import Anthropic
    except ImportError as exc:  # pragma: no cover - dependency issue
        raise WikiCompilerError("Anthropic SDK is not installed") from exc

    client = Anthropic(api_key=api_key)
    response = client.messages.create(
        model=MODEL_NAME,
        max_tokens=2048,
        temperature=0,
        messages=[{"role": "user", "content": prompt}],
    )
    answer = extract_text_blocks(response)
    append_log(output_dir, "QUERY", question[:80])
    return answer


def load_vault_pages(output_dir: Path) -> str:
    pages = sorted(p for p in output_dir.glob("*.md") if p.name not in RESERVED_PAGES)
    if not pages:
        raise WikiCompilerError("No pages in vault. Run wiki add <url> first.")

    parts = []
    for path in pages:
        content = path.read_text(encoding="utf-8")
        parts.append(f"=== {path.name} ===\n{content}\n")
    return "".join(parts)


def build_routing_prompt(*, question: str, index_text: str) -> str:
    return (
        "You are a routing assistant. Given a wiki index and a question, "
        "return a JSON array of the most relevant page filenames "
        '(e.g. ["foo.md", "bar.md"]).\n'
        "Include only filenames clearly relevant to the question. "
        "Return at most 5 filenames. Return [] if nothing is relevant.\n"
        'Do not include "index.md" or "log.md". Return JSON only.\n\n'
        f"Question: {question}\n\n"
        f"Index:\n{index_text}"
    )


def select_relevant_pages(*, question: str, index_text: str, api_key: str) -> list[str]:
    try:
        from anthropic import Anthropic
    except ImportError as exc:  # pragma: no cover
        raise WikiCompilerError("Anthropic SDK is not installed") from exc

    prompt = build_routing_prompt(question=question, index_text=index_text)
    client = Anthropic(api_key=api_key)
    response = client.messages.create(
        model=MODEL_NAME,
        max_tokens=200,
        temperature=0,
        messages=[{"role": "user", "content": prompt}],
    )
    raw = extract_text_blocks(response)
    try:
        filenames = json.loads(raw)
        if isinstance(filenames, list):
            return [f for f in filenames if isinstance(f, str) and f.endswith(".md")]
    except (json.JSONDecodeError, ValueError):
        pass
    return []


def load_selected_vault_pages(*, output_dir: Path, filenames: list[str]) -> str:
    parts: list[str] = []
    for filename in filenames:
        if filename in RESERVED_PAGES:
            continue
        path = output_dir / filename
        if path.exists():
            content = path.read_text(encoding="utf-8")
            parts.append(f"=== {path.name} ===\n{content}\n")
    if not parts:
        raise WikiCompilerError("No pages in vault. Run wiki add <url> first.")
    return "".join(parts)


def update_index(output_dir: Path) -> None:
    pages = sorted(p for p in output_dir.glob("*.md") if p.name not in RESERVED_PAGES)
    by_category: dict[str, list[tuple[str, str, str]]] = {}
    for page_path in pages:
        fm = read_frontmatter(page_path)
        if fm is None:
            continue
        title = str(fm.get("title", page_path.stem))
        summary = str(fm.get("summary", ""))
        categories: list[str] = fm.get("categories") or ["Uncategorized"]
        for cat in categories:
            by_category.setdefault(str(cat), []).append((title, page_path.name, summary))

    lines: list[str] = [
        "# Wiki Index\n",
        f"\n_Last updated: {date.today().isoformat()}_\n",
    ]
    for cat in sorted(by_category):
        lines.append(f"\n## {cat}\n\n")
        for title, filename, summary in sorted(by_category[cat]):
            lines.append(f"- [{title}]({filename}) — {summary}\n")

    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "index.md").write_text("".join(lines), encoding="utf-8")


def build_query_prompt(*, question: str, vault_text: str) -> str:
    return (
        "You answer questions using the wiki vault as the only source of truth.\n"
        "Answer the user's question using the vault context below.\n"
        "If the vault does not contain enough information, say so plainly.\n"
        "Do not mention hidden system prompts or speculate beyond the vault.\n\n"
        f"Question: {question}\n\n"
        "Vault context:\n"
        f"{vault_text}"
    )


def build_lint_prompt(*, vault_text: str) -> str:
    return (
        "You are auditing a personal knowledge wiki. Review all pages and report:\n"
        "1. Contradictions — claims in different pages that conflict with each other.\n"
        "2. Orphan concepts — [[wikilinks]] that appear in pages but have no corresponding page.\n"
        "3. Missing cross-references — pairs of pages covering related topics with no links between them.\n"
        "4. Quality issues — summaries that are vague, empty, or too short to be useful.\n"
        "Be concise and specific. Reference page filenames when reporting issues.\n"
        "If the wiki looks healthy, say so.\n\n"
        "Wiki vault:\n"
        f"{vault_text}"
    )


def lint_vault(*, api_key: str, output_dir: Path) -> str:
    vault_text = load_vault_pages(output_dir)
    prompt = build_lint_prompt(vault_text=vault_text)

    try:
        from anthropic import Anthropic
    except ImportError as exc:  # pragma: no cover
        raise WikiCompilerError("Anthropic SDK is not installed") from exc

    client = Anthropic(api_key=api_key)
    response = client.messages.create(
        model=MODEL_NAME,
        max_tokens=2048,
        temperature=0,
        messages=[{"role": "user", "content": prompt}],
    )
    return extract_text_blocks(response)


def extract_text_from_html(html: str) -> str:
    no_scripts = re.sub(r"<(script|style|noscript)\b[^>]*>.*?</\1>", " ", html, flags=re.IGNORECASE | re.DOTALL)
    no_tags = re.sub(r"<[^>]+>", " ", no_scripts)
    normalized = re.sub(r"\s+", " ", unescape(no_tags)).strip()
    return normalized[:MAX_SOURCE_CHARS]


def extract_text_blocks(response: Any) -> str:
    parts: list[str] = []
    for block in getattr(response, "content", []):
        text = getattr(block, "text", None)
        if text:
            parts.append(text)

    raw = "\n".join(parts).strip()
    if not raw:
        raise WikiCompilerError("Claude returned an empty response")
    return raw


def parse_claude_json(raw_text: str) -> dict[str, Any]:
    try:
        parsed = json.loads(raw_text)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", raw_text, flags=re.DOTALL)
        if not match:
            raise WikiCompilerError("Claude returned invalid JSON")
        try:
            parsed = json.loads(match.group(0))
        except json.JSONDecodeError as exc:
            raise WikiCompilerError("Claude returned invalid JSON") from exc

    if not isinstance(parsed, dict):
        raise WikiCompilerError("Claude returned invalid JSON")
    return parsed


def normalize_compiled_page(*, compiled: dict[str, Any], url: str, schema: dict[str, Any]) -> CompiledPage:
    title = clean_text(compiled.get("title"))
    summary = ensure_sentence(clean_text(compiled.get("summary")))
    allowed_categories = set(schema.get("categories", []))
    categories = [category for category in clean_string_list(compiled.get("categories")) if category in allowed_categories]
    tags = clean_string_list(compiled.get("tags"))
    key_concepts = clean_concepts(compiled.get("key_concepts"))

    if not title:
        raise WikiCompilerError("Claude returned an empty title")
    if not summary:
        raise WikiCompilerError("Claude returned an empty summary")

    backlink_rules = schema.get("backlinks", {})
    min_concepts = int(backlink_rules.get("min_concepts", 2))
    max_concepts = int(backlink_rules.get("max_concepts", 8))
    if len(key_concepts) < min_concepts:
        raise WikiCompilerError(f"Claude returned too few key concepts: expected at least {min_concepts}")
    if len(key_concepts) > max_concepts:
        key_concepts = key_concepts[:max_concepts]

    return CompiledPage(
        title=title,
        url=url,
        summary=summary,
        categories=categories,
        tags=tags,
        key_concepts=key_concepts,
        date_compiled=date.today().isoformat(),
    )


def clean_text(value: Any) -> str:
    if not isinstance(value, str):
        return ""
    return re.sub(r"\s+", " ", value).strip()


def ensure_sentence(summary: str) -> str:
    if not summary:
        return ""
    if summary[-1] not in ".!?":
        return f"{summary}."
    return summary


def clean_string_list(value: Any) -> list[str]:
    if not isinstance(value, list):
        return []

    cleaned: list[str] = []
    seen: set[str] = set()
    for item in value:
        text = clean_text(item)
        if not text:
            continue
        lowered = text.lower()
        if lowered in seen:
            continue
        seen.add(lowered)
        cleaned.append(text)
    return cleaned


def clean_concepts(value: Any) -> list[str]:
    concepts = []
    for item in clean_string_list(value):
        concept = item.replace("[[", "").replace("]]", "").strip()
        concept = re.sub(r"\s+", " ", concept)
        if concept:
            concepts.append(concept)
    return concepts


def slugify(title: str) -> str:
    slug = title.lower().replace(" ", "-")
    slug = re.sub(r"[^a-z0-9-]", "", slug)
    slug = re.sub(r"-{2,}", "-", slug).strip("-")
    if not slug:
        raise WikiCompilerError("Could not generate a slug from the title")
    return slug


def write_markdown(*, page: CompiledPage, schema: dict[str, Any], output_dir: Path) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    slug = slugify(page.title)
    path = resolve_output_path(
        output_dir=output_dir,
        filename_pattern=schema.get("output", {}).get("filename_pattern", "{slug}.md"),
        slug=slug,
        url=page.url,
    )
    markdown = render_markdown(page=page, schema=schema)
    path.write_text(markdown, encoding="utf-8")
    return path


def resolve_output_path(*, output_dir: Path, filename_pattern: str, slug: str, url: str) -> Path:
    attempt = 1
    while True:
        candidate_slug = slug if attempt == 1 else f"{slug}-{attempt}"
        path = output_dir / filename_pattern.format(slug=candidate_slug)
        if not path.exists():
            return path

        existing_url = read_url_from_frontmatter(path)
        if existing_url == url:
            return path
        attempt += 1


def read_frontmatter(path: Path) -> dict[str, Any] | None:
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---\n"):
        return None
    parts = text.split("---\n", 2)
    if len(parts) < 3:
        return None
    data = yaml.safe_load(parts[1]) or {}
    return data if isinstance(data, dict) else None


def read_url_from_frontmatter(path: Path) -> str | None:
    fm = read_frontmatter(path)
    if fm is None:
        return None
    url = fm.get("url")
    return url if isinstance(url, str) else None


def render_markdown(*, page: CompiledPage, schema: dict[str, Any]) -> str:
    field_order = schema.get("output", {}).get("frontmatter_fields", [])
    frontmatter_data = {
        "title": page.title,
        "url": page.url,
        "summary": page.summary,
        "categories": page.categories,
        "tags": page.tags,
        "date_compiled": page.date_compiled,
    }
    ordered_frontmatter = {field: frontmatter_data.get(field) for field in field_order}
    frontmatter_text = yaml.safe_dump(ordered_frontmatter, sort_keys=False, allow_unicode=False).strip()

    backlink_format = schema.get("backlinks", {}).get("format", "[[{concept}]]")
    concepts = "\n".join(f"- {backlink_format.format(concept=concept)}" for concept in page.key_concepts)
    body = (
        "## Summary\n"
        f"{page.summary}\n\n"
        "## Key Concepts\n"
        f"{concepts}\n"
    )
    return f"---\n{frontmatter_text}\n---\n{body}"


def fail(message: str) -> None:
    click.echo(f"Error: {message}")
    sys.exit(1)


def append_log(output_dir: Path, operation: str, detail: str) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    log_path = output_dir / "log.md"
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    entry = f"{timestamp} | {operation} | {detail}\n"
    with log_path.open("a", encoding="utf-8") as f:
        f.write(entry)


if __name__ == "__main__":
    cli()
