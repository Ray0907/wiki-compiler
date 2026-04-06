import os
import sys
import tempfile
import textwrap
import unittest
from contextlib import redirect_stderr
from io import StringIO
from pathlib import Path
from unittest import mock

import anyio
import yaml
from click.testing import CliRunner

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import wiki


SCHEMA = textwrap.dedent(
    """\
    categories:
      - Technology
      - Science
      - History
      - Business
      - Culture
      - Research
      - AI
      - Tools
    backlinks:
      min_concepts: 2
      max_concepts: 8
      format: '[[{concept}]]'
    output:
      filename_pattern: '{slug}.md'
      frontmatter_fields:
        - title
        - url
        - summary
        - categories
        - tags
        - date_compiled
    """
)


class WikiCliTests(unittest.TestCase):
    def setUp(self) -> None:
        self.runner = CliRunner()

    def _write_schema(self, root: Path, content: str = SCHEMA) -> None:
        (root / "schema.yaml").write_text(content, encoding="utf-8")

    def _parse_markdown(self, path: Path) -> tuple[dict, str]:
        raw = path.read_text(encoding="utf-8")
        self.assertTrue(raw.startswith("---\n"))
        _, frontmatter_text, body = raw.split("---\n", 2)
        return yaml.safe_load(frontmatter_text), body

    def _write_vault_page(self, root: Path, name: str, content: str) -> Path:
        page_path = root / "vault" / "agent" / name
        page_path.parent.mkdir(parents=True, exist_ok=True)
        page_path.write_text(content, encoding="utf-8")
        return page_path

    def _mock_claude_text_response(self, text: str):
        return type(
            "ClaudeResponse",
            (),
            {"content": [type("TextBlock", (), {"text": text})()]},
        )()

    @mock.patch("wiki.compile_with_claude")
    @mock.patch("wiki.fetch_url")
    def test_add_writes_markdown_and_prints_path(self, fetch_url, compile_with_claude) -> None:
        fetch_url.return_value = "<html><title>Example</title><body>Example article</body></html>"
        compile_with_claude.return_value = {
            "title": "Example Article",
            "summary": "This is a useful summary sentence.",
            "key_concepts": ["Concept One", "Concept Two", "Concept Three"],
            "categories": ["Technology", "AI"],
            "tags": ["example", "demo"],
        }

        with tempfile.TemporaryDirectory() as tmpdir:
            with self.runner.isolated_filesystem(temp_dir=tmpdir):
                self._write_schema(Path.cwd())
                result = self.runner.invoke(
                    wiki.cli,
                    ["add", "https://example.com/article"],
                    env={"ANTHROPIC_API_KEY": "test-key"},
                )

                self.assertEqual(result.exit_code, 0, result.output)
                output_path = Path("vault/agent/example-article.md")
                self.assertIn("Written: vault/agent/example-article.md", result.output)
                self.assertTrue(output_path.exists())
                frontmatter, body = self._parse_markdown(output_path)

                self.assertEqual(frontmatter["title"], "Example Article")
                self.assertEqual(frontmatter["url"], "https://example.com/article")
                self.assertEqual(frontmatter["summary"], "This is a useful summary sentence.")
                self.assertEqual(frontmatter["categories"], ["Technology", "AI"])
                self.assertEqual(frontmatter["tags"], ["example", "demo"])
                self.assertTrue(frontmatter["date_compiled"])
                self.assertIn("## Key Concepts", body)
                self.assertIn("[[Concept One]]", body)
                self.assertGreaterEqual(body.count("[["), 2)
                self.assertLessEqual(body.count("[["), 8)
                self.assertFalse(Path("vault/personal").exists())

    @mock.patch("wiki.fetch_url")
    def test_missing_api_key_exits_before_http(self, fetch_url) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            with self.runner.isolated_filesystem(temp_dir=tmpdir):
                self._write_schema(Path.cwd())
                result = self.runner.invoke(wiki.cli, ["add", "https://example.com/article"], env={})

                self.assertNotEqual(result.exit_code, 0)
                self.assertIn("Error: ANTHROPIC_API_KEY not set", result.output)
                fetch_url.assert_not_called()

    def test_bad_url_exits_with_human_readable_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            with self.runner.isolated_filesystem(temp_dir=tmpdir):
                self._write_schema(Path.cwd())
                result = self.runner.invoke(
                    wiki.cli,
                    ["add", "not-a-url"],
                    env={"ANTHROPIC_API_KEY": "test-key"},
                )

                self.assertNotEqual(result.exit_code, 0)
                self.assertIn("Error: Failed to fetch URL:", result.output)

    @mock.patch("wiki.compile_with_claude")
    @mock.patch("wiki.fetch_url")
    def test_schema_edits_are_picked_up_on_next_run(self, fetch_url, compile_with_claude) -> None:
        fetch_url.return_value = "<html><body>Custom content</body></html>"
        compile_with_claude.return_value = {
            "title": "Custom Page",
            "summary": "This is a custom summary sentence.",
            "key_concepts": ["Alpha", "Beta"],
            "categories": ["Custom"],
            "tags": ["custom"],
        }
        custom_schema = SCHEMA.replace("  - Tools\n", "  - Tools\n  - Custom\n")

        with tempfile.TemporaryDirectory() as tmpdir:
            with self.runner.isolated_filesystem(temp_dir=tmpdir):
                self._write_schema(Path.cwd(), custom_schema)
                result = self.runner.invoke(
                    wiki.cli,
                    ["add", "https://example.com/custom"],
                    env={"ANTHROPIC_API_KEY": "test-key"},
                )

                self.assertEqual(result.exit_code, 0, result.output)
                frontmatter, _ = self._parse_markdown(Path("vault/agent/custom-page.md"))
                self.assertEqual(frontmatter["categories"], ["Custom"])

    @mock.patch("wiki.compile_with_claude")
    @mock.patch("wiki.fetch_url")
    def test_different_urls_can_produce_different_slugs(self, fetch_url, compile_with_claude) -> None:
        fetch_url.return_value = "<html><body>Example content</body></html>"
        compile_with_claude.side_effect = [
            {
                "title": "Shared Title",
                "summary": "This is the first summary sentence.",
                "key_concepts": ["Alpha", "Beta"],
                "categories": ["Technology"],
                "tags": ["first"],
            },
            {
                "title": "Shared Title",
                "summary": "This is the second summary sentence.",
                "key_concepts": ["Gamma", "Delta"],
                "categories": ["Tools"],
                "tags": ["second"],
            },
        ]

        with tempfile.TemporaryDirectory() as tmpdir:
            with self.runner.isolated_filesystem(temp_dir=tmpdir):
                self._write_schema(Path.cwd())
                first = self.runner.invoke(
                    wiki.cli,
                    ["add", "https://example.com/one"],
                    env={"ANTHROPIC_API_KEY": "test-key"},
                )
                second = self.runner.invoke(
                    wiki.cli,
                    ["add", "https://example.com/two"],
                    env={"ANTHROPIC_API_KEY": "test-key"},
                )

                self.assertEqual(first.exit_code, 0, first.output)
                self.assertEqual(second.exit_code, 0, second.output)
                self.assertTrue(Path("vault/agent/shared-title.md").exists())
                self.assertTrue(Path("vault/agent/shared-title-2.md").exists())

    def test_read_frontmatter_returns_dict_for_valid_page(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "page.md"
            path.write_text("---\ntitle: Test\nurl: https://example.com\n---\n## Body\n", encoding="utf-8")
            fm = wiki.read_frontmatter(path)
            self.assertIsNotNone(fm)
            self.assertEqual(fm["title"], "Test")
            self.assertEqual(fm["url"], "https://example.com")

    def test_read_frontmatter_returns_none_for_page_without_frontmatter(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "page.md"
            path.write_text("# Just a heading\nNo frontmatter here.\n", encoding="utf-8")
            self.assertIsNone(wiki.read_frontmatter(path))

    def test_query_help_shows_question_argument(self) -> None:
        result = self.runner.invoke(wiki.cli, ["query", "--help"])

        self.assertEqual(result.exit_code, 0, result.output)
        self.assertIn("QUESTION", result.output)

    @mock.patch("anthropic.Anthropic")
    def test_query_prints_answer_from_vault_content(self, anthropic_client) -> None:
        anthropic_client.return_value.messages.create.return_value = self._mock_claude_text_response(
            "Alpha page says the capital is Example City."
        )

        with tempfile.TemporaryDirectory() as tmpdir:
            with self.runner.isolated_filesystem(temp_dir=tmpdir):
                root = Path.cwd()
                self._write_schema(root)
                original_page = self._write_vault_page(
                    root,
                    "alpha.md",
                    "# Alpha\n\nThe capital is Example City.\n",
                ).read_text(encoding="utf-8")

                result = self.runner.invoke(
                    wiki.cli,
                    ["query", "What is the capital?"],
                    env={"ANTHROPIC_API_KEY": "test-key"},
                )

                self.assertEqual(result.exit_code, 0, result.output)
                self.assertIn("Example City", result.output)
                self.assertEqual(
                    Path("vault/agent/alpha.md").read_text(encoding="utf-8"),
                    original_page,
                )

    @mock.patch("wiki.select_relevant_pages")
    @mock.patch("anthropic.Anthropic")
    def test_query_uses_routing_when_index_exists(self, anthropic_client, select_relevant_pages) -> None:
        select_relevant_pages.return_value = ["alpha.md"]
        anthropic_client.return_value.messages.create.return_value = self._mock_claude_text_response(
            "The answer is 42."
        )
        with tempfile.TemporaryDirectory() as tmpdir:
            with self.runner.isolated_filesystem(temp_dir=tmpdir):
                self._write_schema(Path.cwd())
                self._write_vault_page(Path.cwd(), "alpha.md", "# Alpha\nThe answer is 42.\n")
                self._write_vault_page(Path.cwd(), "beta.md", "# Beta\nUnrelated content.\n")
                (Path.cwd() / "vault" / "agent" / "index.md").write_text(
                    "# Wiki Index\n\n## AI\n\n- [Alpha](alpha.md) — The answer is 42.\n",
                    encoding="utf-8",
                )
                result = self.runner.invoke(
                    wiki.cli,
                    ["query", "What is the answer?"],
                    env={"ANTHROPIC_API_KEY": "test-key"},
                )
                self.assertEqual(result.exit_code, 0, result.output)
                select_relevant_pages.assert_called_once()
                call_kwargs = select_relevant_pages.call_args
                self.assertIn("What is the answer?", str(call_kwargs))

    @mock.patch("wiki.select_relevant_pages")
    @mock.patch("anthropic.Anthropic")
    def test_query_falls_back_to_all_pages_when_routing_returns_empty(
        self, anthropic_client, select_relevant_pages
    ) -> None:
        select_relevant_pages.return_value = []
        anthropic_client.return_value.messages.create.return_value = self._mock_claude_text_response(
            "Some answer."
        )
        with tempfile.TemporaryDirectory() as tmpdir:
            with self.runner.isolated_filesystem(temp_dir=tmpdir):
                self._write_schema(Path.cwd())
                self._write_vault_page(Path.cwd(), "alpha.md", "# Alpha\nContent.\n")
                (Path.cwd() / "vault" / "agent" / "index.md").write_text(
                    "# Wiki Index\n", encoding="utf-8"
                )
                result = self.runner.invoke(
                    wiki.cli,
                    ["query", "Anything?"],
                    env={"ANTHROPIC_API_KEY": "test-key"},
                )
                self.assertEqual(result.exit_code, 0, result.output)
                call_args = anthropic_client.return_value.messages.create.call_args
                prompt_content = call_args[1]["messages"][0]["content"]
                self.assertIn("alpha.md", prompt_content)

    def test_query_empty_vault_exits_non_zero(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            with self.runner.isolated_filesystem(temp_dir=tmpdir):
                self._write_schema(Path.cwd())

                result = self.runner.invoke(
                    wiki.cli,
                    ["query", "Anything there?"],
                    env={"ANTHROPIC_API_KEY": "test-key"},
                )

                self.assertNotEqual(result.exit_code, 0)
                self.assertIn("vault", result.output.lower())

    @mock.patch("wiki.Path.glob", side_effect=AssertionError("glob should not run"))
    def test_query_missing_api_key_exits_before_vault_io(self, _) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            with self.runner.isolated_filesystem(temp_dir=tmpdir):
                self._write_schema(Path.cwd())

                result = self.runner.invoke(wiki.cli, ["query", "Anything there?"], env={})

                self.assertNotEqual(result.exit_code, 0)
                self.assertIn("ANTHROPIC_API_KEY", result.output)

    @mock.patch("anthropic.Anthropic")
    def test_lint_prints_report_from_vault(self, anthropic_client) -> None:
        anthropic_client.return_value.messages.create.return_value = self._mock_claude_text_response(
            "No issues found. Wiki looks healthy."
        )
        with tempfile.TemporaryDirectory() as tmpdir:
            with self.runner.isolated_filesystem(temp_dir=tmpdir):
                self._write_schema(Path.cwd())
                self._write_vault_page(
                    Path.cwd(),
                    "alpha.md",
                    "---\ntitle: Alpha\nurl: https://a.com\nsummary: A page.\n"
                    "categories:\n  - AI\ntags: []\ndate_compiled: '2026-04-06'\n---\n# Alpha\n",
                )
                result = self.runner.invoke(
                    wiki.cli, ["lint"], env={"ANTHROPIC_API_KEY": "test-key"}
                )
                self.assertEqual(result.exit_code, 0, result.output)
                self.assertIn("No issues found", result.output)

    def test_lint_empty_vault_exits_non_zero(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            with self.runner.isolated_filesystem(temp_dir=tmpdir):
                self._write_schema(Path.cwd())
                result = self.runner.invoke(
                    wiki.cli, ["lint"], env={"ANTHROPIC_API_KEY": "test-key"}
                )
                self.assertNotEqual(result.exit_code, 0)
                self.assertIn("vault", result.output.lower())

    def test_lint_missing_api_key_exits_non_zero(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            with self.runner.isolated_filesystem(temp_dir=tmpdir):
                self._write_schema(Path.cwd())
                result = self.runner.invoke(wiki.cli, ["lint"], env={})
                self.assertNotEqual(result.exit_code, 0)
                self.assertIn("ANTHROPIC_API_KEY", result.output)

    def test_append_log_creates_log_file_with_entry(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            output_dir = Path(tmpdir) / "vault" / "agent"
            wiki.append_log(output_dir, "ADD", "https://example.com → example.md")
            log_path = output_dir / "log.md"
            self.assertTrue(log_path.exists())
            content = log_path.read_text(encoding="utf-8")
            self.assertIn("ADD", content)
            self.assertIn("https://example.com → example.md", content)

    def test_append_log_appends_multiple_entries(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            output_dir = Path(tmpdir) / "vault" / "agent"
            wiki.append_log(output_dir, "ADD", "entry one")
            wiki.append_log(output_dir, "QUERY", "entry two")
            content = (output_dir / "log.md").read_text(encoding="utf-8")
            self.assertIn("ADD", content)
            self.assertIn("QUERY", content)
            self.assertEqual(content.count("\n"), 2)

    def test_update_index_creates_index_md_organized_by_category(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            output_dir = Path(tmpdir) / "vault" / "agent"
            output_dir.mkdir(parents=True)
            page = output_dir / "example-article.md"
            page.write_text(
                "---\ntitle: Example Article\nurl: https://example.com\n"
                "summary: A useful summary.\ncategories:\n  - AI\ntags: []\n"
                "date_compiled: '2026-04-06'\n---\n## Summary\nA useful summary.\n",
                encoding="utf-8",
            )
            wiki.update_index(output_dir)
            index_path = output_dir / "index.md"
            self.assertTrue(index_path.exists())
            content = index_path.read_text(encoding="utf-8")
            self.assertIn("## AI", content)
            self.assertIn("Example Article", content)
            self.assertIn("example-article.md", content)
            self.assertIn("A useful summary.", content)

    def test_load_vault_pages_excludes_reserved_pages(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            output_dir = Path(tmpdir) / "vault" / "agent"
            output_dir.mkdir(parents=True)
            (output_dir / "real-page.md").write_text("# Real page\n", encoding="utf-8")
            (output_dir / "index.md").write_text("# Wiki Index\n", encoding="utf-8")
            (output_dir / "log.md").write_text("2026-04-06 | ADD | something\n", encoding="utf-8")
            vault_text = wiki.load_vault_pages(output_dir)
            self.assertIn("real-page.md", vault_text)
            self.assertNotIn("index.md", vault_text)
            self.assertNotIn("log.md", vault_text)


class McpServerTests(unittest.TestCase):
    def _import_server(self):
        import importlib

        return importlib.import_module("mcp_server")

    def _write_schema(self, root: Path, content: str = SCHEMA) -> None:
        (root / "schema.yaml").write_text(content, encoding="utf-8")

    def _write_vault_page(self, root: Path, name: str, content: str) -> Path:
        page_path = root / "vault" / "agent" / name
        page_path.parent.mkdir(parents=True, exist_ok=True)
        page_path.write_text(content, encoding="utf-8")
        return page_path

    def _tool_text(self, result) -> str:
        self.assertTrue(result)
        return result[0].text

    def test_main_exits_non_zero_when_api_key_missing(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            with mock.patch.dict("os.environ", {}, clear=True):
                cwd = Path.cwd()
                try:
                    os.chdir(tmpdir)
                    self._write_schema(Path.cwd())
                    server = self._import_server()
                    stderr = StringIO()
                    with redirect_stderr(stderr):
                        with self.assertRaises(SystemExit) as exc:
                            server.main()
                finally:
                    os.chdir(cwd)

        self.assertNotEqual(exc.exception.code, 0)
        self.assertIn("ANTHROPIC_API_KEY", stderr.getvalue())

    def test_main_runs_stdio_when_startup_checks_pass(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            with mock.patch.dict("os.environ", {"ANTHROPIC_API_KEY": "test-key"}, clear=True):
                cwd = Path.cwd()
                try:
                    os.chdir(tmpdir)
                    self._write_schema(Path.cwd())
                    server = self._import_server()
                    with mock.patch.object(server.FastMCP, "run") as run:
                        server.main()
                finally:
                    os.chdir(cwd)

        run.assert_called_once_with("stdio")

    def test_server_lists_exactly_three_tools_with_expected_params(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            with mock.patch.dict("os.environ", {"ANTHROPIC_API_KEY": "test-key"}, clear=True):
                cwd = Path.cwd()
                try:
                    os.chdir(tmpdir)
                    self._write_schema(Path.cwd())
                    server = self._import_server()
                    tool_list = anyio.run(server.create_server().list_tools)
                finally:
                    os.chdir(cwd)

        self.assertEqual(
            [tool.name for tool in tool_list],
            ["add_document", "search_wiki", "lint_wiki"],
        )
        self.assertEqual(
            list(tool_list[0].inputSchema["properties"].keys()),
            ["url"],
        )
        self.assertEqual(
            list(tool_list[1].inputSchema["properties"].keys()),
            ["query"],
        )
        self.assertEqual(tool_list[2].inputSchema.get("properties", {}), {})

    @mock.patch("wiki.compile_with_claude")
    @mock.patch("wiki.fetch_url")
    def test_add_document_tool_returns_written_path(self, fetch_url, compile_with_claude) -> None:
        fetch_url.return_value = "<html><body>Example article</body></html>"
        compile_with_claude.return_value = {
            "title": "MCP Example",
            "summary": "This is a useful summary sentence.",
            "key_concepts": ["Concept One", "Concept Two"],
            "categories": ["Technology"],
            "tags": ["example"],
        }

        with tempfile.TemporaryDirectory() as tmpdir:
            with mock.patch.dict("os.environ", {"ANTHROPIC_API_KEY": "test-key"}, clear=True):
                cwd = Path.cwd()
                try:
                    os.chdir(tmpdir)
                    self._write_schema(Path.cwd())
                    server = self._import_server().create_server()
                    result = anyio.run(server.call_tool, "add_document", {"url": "https://example.com"})
                    self.assertTrue(Path("vault/agent/mcp-example.md").exists())
                finally:
                    os.chdir(cwd)

        self.assertEqual(self._tool_text(result), "vault/agent/mcp-example.md")

    def test_add_document_tool_returns_error_string_on_failure(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            with mock.patch.dict("os.environ", {"ANTHROPIC_API_KEY": "test-key"}, clear=True):
                cwd = Path.cwd()
                try:
                    os.chdir(tmpdir)
                    self._write_schema(Path.cwd())
                    server = self._import_server().create_server()
                    result = anyio.run(server.call_tool, "add_document", {"url": "not-a-url"})
                    tool_list = anyio.run(server.list_tools)
                finally:
                    os.chdir(cwd)

        self.assertIn("Error:", self._tool_text(result))
        self.assertEqual([tool.name for tool in tool_list], ["add_document", "search_wiki", "lint_wiki"])

    @mock.patch("anthropic.Anthropic")
    def test_search_wiki_tool_returns_answer_string(self, anthropic_client) -> None:
        anthropic_client.return_value.messages.create.return_value = WikiCliTests()._mock_claude_text_response(
            "The answer is Example City."
        )

        with tempfile.TemporaryDirectory() as tmpdir:
            with mock.patch.dict("os.environ", {"ANTHROPIC_API_KEY": "test-key"}, clear=True):
                cwd = Path.cwd()
                try:
                    os.chdir(tmpdir)
                    self._write_schema(Path.cwd())
                    self._write_vault_page(Path.cwd(), "alpha.md", "# Alpha\n\nThe capital is Example City.\n")
                    server = self._import_server().create_server()
                    result = anyio.run(server.call_tool, "search_wiki", {"query": "What is the capital?"})
                finally:
                    os.chdir(cwd)

        self.assertIn("Example City", self._tool_text(result))

    def test_search_wiki_tool_returns_error_string_for_empty_vault(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            with mock.patch.dict("os.environ", {"ANTHROPIC_API_KEY": "test-key"}, clear=True):
                cwd = Path.cwd()
                try:
                    os.chdir(tmpdir)
                    self._write_schema(Path.cwd())
                    server = self._import_server().create_server()
                    result = anyio.run(server.call_tool, "search_wiki", {"query": "Anything there?"})
                    tool_list = anyio.run(server.list_tools)
                finally:
                    os.chdir(cwd)

        self.assertIn("vault", self._tool_text(result).lower())
        self.assertEqual([tool.name for tool in tool_list], ["add_document", "search_wiki", "lint_wiki"])

    @mock.patch("anthropic.Anthropic")
    def test_lint_wiki_tool_returns_report_string(self, anthropic_client) -> None:
        anthropic_client.return_value.messages.create.return_value = WikiCliTests()._mock_claude_text_response(
            "No issues found."
        )
        with tempfile.TemporaryDirectory() as tmpdir:
            with mock.patch.dict("os.environ", {"ANTHROPIC_API_KEY": "test-key"}, clear=True):
                cwd = Path.cwd()
                try:
                    os.chdir(tmpdir)
                    self._write_schema(Path.cwd())
                    self._write_vault_page(
                        Path.cwd(),
                        "alpha.md",
                        "---\ntitle: Alpha\nurl: https://a.com\nsummary: A page.\n"
                        "categories:\n  - AI\ntags: []\ndate_compiled: '2026-04-06'\n---\n# Alpha\n",
                    )
                    server = self._import_server().create_server()
                    result = anyio.run(server.call_tool, "lint_wiki", {})
                finally:
                    os.chdir(cwd)

        self.assertIn("No issues found", self._tool_text(result))

    def test_lint_wiki_tool_returns_error_string_for_empty_vault(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            with mock.patch.dict("os.environ", {"ANTHROPIC_API_KEY": "test-key"}, clear=True):
                cwd = Path.cwd()
                try:
                    os.chdir(tmpdir)
                    self._write_schema(Path.cwd())
                    server = self._import_server().create_server()
                    result = anyio.run(server.call_tool, "lint_wiki", {})
                finally:
                    os.chdir(cwd)

        self.assertIn("Error:", self._tool_text(result))


if __name__ == "__main__":
    unittest.main()
