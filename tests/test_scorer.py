"""Tests for scoring logic with fixture workflows."""

import textwrap
from pathlib import Path

from ci_signal_noise.scorer import _count_matrix_combinations, score_workflow


def _write_workflow(tmp_path: Path, content: str) -> Path:
    wf = tmp_path / "test.yml"
    wf.write_text(textwrap.dedent(content))
    return wf


class TestScoring:
    def test_signal_heavy_workflow_scores_above_70(self, tmp_path):
        wf = _write_workflow(
            tmp_path,
            """\
            name: Tests
            on: push
            jobs:
              test:
                runs-on: ubuntu-latest
                steps:
                  - uses: actions/checkout@v4
                  - uses: actions/setup-python@v5
                  - run: pytest tests/
                  - run: ruff check .
                  - run: mypy src/
                  - run: bandit -r src/
                  - run: cargo test --workspace
            """,
        )
        report = score_workflow(wf)
        assert report.score > 70, f"Expected >70, got {report.score}"
        assert len(report.signal_steps) == 5
        assert len(report.noise_steps) == 2

    def test_noise_heavy_workflow_scores_below_30(self, tmp_path):
        wf = _write_workflow(
            tmp_path,
            """\
            name: Setup Heavy
            on: push
            jobs:
              setup:
                runs-on: ubuntu-latest
                steps:
                  - uses: actions/checkout@v4
                  - uses: actions/setup-python@v5
                  - uses: actions/setup-node@v4
                  - uses: actions/cache@v4
                  - run: pip install -r requirements.txt
                  - run: npm ci
                  - run: sudo apt-get install -y libfoo
                  - uses: actions/upload-artifact@v4
                  - run: pytest tests/
            """,
        )
        report = score_workflow(wf)
        assert report.score < 30, f"Expected <30, got {report.score}"
        assert len(report.noise_steps) == 8
        assert len(report.signal_steps) == 1

    def test_empty_workflow_scores_zero(self, tmp_path):
        wf = _write_workflow(
            tmp_path,
            """\
            name: Empty
            on: push
            jobs: {}
            """,
        )
        report = score_workflow(wf)
        assert report.score == 0.0

    def test_matrix_combinations_counted(self, tmp_path):
        wf = _write_workflow(
            tmp_path,
            """\
            name: Matrix CI
            on: push
            jobs:
              test:
                strategy:
                  matrix:
                    os: [ubuntu-latest, macos-latest]
                    python-version: ["3.10", "3.11", "3.12"]
                runs-on: ${{ matrix.os }}
                steps:
                  - uses: actions/checkout@v4
                  - run: pytest
            """,
        )
        report = score_workflow(wf)
        assert report.matrix_combinations == 6

    def test_all_ambiguous_scores_zero(self, tmp_path):
        wf = _write_workflow(
            tmp_path,
            """\
            name: Mystery
            on: push
            jobs:
              x:
                runs-on: ubuntu-latest
                steps:
                  - uses: some-org/custom@v1
                  - run: python deploy.py
            """,
        )
        report = score_workflow(wf)
        assert report.score == 0.0
        assert len(report.ambiguous_steps) == 2


class TestMatrixCombinations:
    def test_non_matrix_job_returns_zero(self):
        """Non-matrix jobs must return 0, not 1, to avoid spurious bonus points."""
        job = {"runs-on": "ubuntu-latest", "steps": []}
        assert _count_matrix_combinations(job) == 0

    def test_empty_matrix_returns_zero(self):
        job = {"strategy": {"matrix": {}}, "steps": []}
        assert _count_matrix_combinations(job) == 0

    def test_single_axis_matrix(self):
        job = {"strategy": {"matrix": {"python-version": ["3.10", "3.11"]}}}
        assert _count_matrix_combinations(job) == 2

    def test_multi_axis_matrix(self):
        job = {
            "strategy": {
                "matrix": {
                    "os": ["ubuntu-latest", "macos-latest"],
                    "python-version": ["3.10", "3.11", "3.12"],
                }
            }
        }
        assert _count_matrix_combinations(job) == 6

    def test_matrix_with_includes(self):
        job = {
            "strategy": {
                "matrix": {
                    "os": ["ubuntu-latest"],
                    "include": [
                        {"os": "windows-latest", "python-version": "3.12"},
                    ],
                }
            }
        }
        assert _count_matrix_combinations(job) == 2  # 1 axis + 1 include
