"""Integration test for the CLI."""

import textwrap
from pathlib import Path

from click.testing import CliRunner

from ci_signal_noise.cli import main


def _setup_repo(tmp_path: Path) -> Path:
    """Create a fake repo with a workflow."""
    wf_dir = tmp_path / ".github" / "workflows"
    wf_dir.mkdir(parents=True)
    (wf_dir / "ci.yml").write_text(
        textwrap.dedent("""\
        name: CI
        on: push
        jobs:
          test:
            runs-on: ubuntu-latest
            steps:
              - uses: actions/checkout@v4
              - uses: actions/setup-python@v5
              - run: pytest tests/ -v
              - run: ruff check .
        """)
    )
    return tmp_path


class TestCLI:
    def test_scan_exits_zero(self, tmp_path):
        repo = _setup_repo(tmp_path)
        runner = CliRunner()
        result = runner.invoke(main, ["scan", str(repo)])
        assert result.exit_code == 0, f"stderr: {result.output}"

    def test_scan_shows_workflow_name(self, tmp_path):
        repo = _setup_repo(tmp_path)
        runner = CliRunner()
        result = runner.invoke(main, ["scan", str(repo)])
        assert "CI" in result.output

    def test_scan_shows_overall(self, tmp_path):
        repo = _setup_repo(tmp_path)
        runner = CliRunner()
        result = runner.invoke(main, ["scan", str(repo)])
        assert "OVERALL" in result.output

    def test_scan_detail_flag(self, tmp_path):
        repo = _setup_repo(tmp_path)
        runner = CliRunner()
        result = runner.invoke(main, ["scan", "--detail", str(repo)])
        assert result.exit_code == 0
        assert "SIGNAL" in result.output
        assert "NOISE" in result.output

    def test_scan_no_workflows(self, tmp_path):
        runner = CliRunner()
        result = runner.invoke(main, ["scan", str(tmp_path)])
        assert result.exit_code == 0
        assert "No workflows found" in result.output

    def test_scan_verbose_flag(self, tmp_path):
        repo = _setup_repo(tmp_path)
        runner = CliRunner()
        result = runner.invoke(main, ["scan", "--verbose", str(repo)])
        assert result.exit_code == 0
