from __future__ import annotations

import sys

from mcp.server.fastmcp import FastMCP

import wiki


def startup_checks() -> tuple[dict, str]:
    schema = wiki.load_schema(wiki.SCHEMA_PATH)
    api_key = wiki.require_api_key()
    return schema, api_key


def create_server(*, schema: dict | None = None, api_key: str | None = None) -> FastMCP:
    if schema is None or api_key is None:
        schema, api_key = startup_checks()

    server = FastMCP("wiki-compiler")

    @server.tool(structured_output=False)
    def add_document(url: str) -> str:
        """Fetch and compile a URL into the wiki vault."""
        try:
            output_path = wiki.add_document(
                url=url,
                schema=schema,
                api_key=api_key,
                output_dir=wiki.OUTPUT_DIR,
            )
        except wiki.WikiCompilerError as exc:
            return f"Error: {exc}"
        return output_path.as_posix()

    @server.tool(structured_output=False)
    def search_wiki(query: str) -> str:
        """Answer a question using the local wiki vault."""
        try:
            return wiki.query_vault(
                question=query,
                api_key=api_key,
                output_dir=wiki.OUTPUT_DIR,
            )
        except wiki.WikiCompilerError as exc:
            return f"Error: {exc}"

    @server.tool(structured_output=False)
    def lint_wiki() -> str:
        """Audit the wiki vault for contradictions, orphans, and missing cross-references."""
        try:
            return wiki.lint_vault(api_key=api_key, output_dir=wiki.OUTPUT_DIR)
        except wiki.WikiCompilerError as exc:
            return f"Error: {exc}"

    return server


def main() -> None:
    try:
        server = create_server()
    except wiki.WikiCompilerError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc

    server.run("stdio")


if __name__ == "__main__":
    main()
