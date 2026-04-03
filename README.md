# Wiki Compiler MVP

`wiki add <url>` fetches a page, asks Claude Sonnet 4.6 to compile it into structured JSON, and writes an Obsidian-compatible markdown file to `vault/agent/{slug}.md`.
`wiki query "<question>"` asks Claude a question using the markdown files in `vault/agent/` as its only context.

## Requirements

- Python 3.11+
- `ANTHROPIC_API_KEY` set in the environment

## Install

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Usage

```bash
export ANTHROPIC_API_KEY=your-key
python wiki.py add https://example.com/article
python wiki.py query "What does the vault say about Example Article?"
```

Successful runs print:

```text
Written: vault/agent/<slug>.md
```

Query runs print Claude's answer to stdout. If the vault is empty, the command exits non-zero with an error mentioning `vault`.

## MCP Server

Run the MCP server over stdio:

```bash
export ANTHROPIC_API_KEY=your-key
python mcp_server.py
```

The server exposes exactly two tools:

- `add_document(url: str)`
- `search_wiki(query: str)`

Example Claude Desktop config:

```json
{
  "mcpServers": {
    "wiki-compiler": {
      "command": "/Users/ray/Documents/ray/wiki-compiler/.venv/bin/python",
      "args": ["/Users/ray/Documents/ray/wiki-compiler/mcp_server.py"],
      "cwd": "/Users/ray/Documents/ray/wiki-compiler",
      "env": {
        "ANTHROPIC_API_KEY": "your-key"
      }
    }
  }
}
```

## Notes

- `schema.yaml` is loaded on every run, so category and backlink edits apply immediately.
- The tool only writes inside `vault/agent/`.
- Output markdown includes YAML frontmatter and a `## Key Concepts` section with Obsidian wikilinks.
