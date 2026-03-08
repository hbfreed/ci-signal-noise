"""Parse workflow YAML files and compute signal-to-noise scores."""

import logging
from pathlib import Path

import yaml

from .classifier import classify_step
from .models import Category, RepoReport, WorkflowReport

logger = logging.getLogger(__name__)


def _count_matrix_combinations(job: dict) -> int:
    """Count unique matrix combinations (OS × version, etc.).

    Returns 0 for jobs without a matrix strategy, so only real matrix diversity
    contributes to the bonus score.
    """
    strategy = job.get("strategy", {}) or {}
    matrix = strategy.get("matrix", {}) or {}
    if not matrix:
        return 0
    # Exclude 'include' and 'exclude' keys
    axes = {
        k: v for k, v in matrix.items()
        if k not in ("include", "exclude") and isinstance(v, list)
    }
    if not axes:
        return 0
    combos = 1
    for values in axes.values():
        combos *= len(values)
    # Add explicit includes
    includes = matrix.get("include", [])
    if isinstance(includes, list):
        combos += len(includes)
    return combos


def score_workflow(file_path: Path) -> WorkflowReport:
    """Parse a single workflow YAML and classify all steps."""
    text = file_path.read_text(encoding="utf-8")
    data = yaml.safe_load(text)

    if not isinstance(data, dict):
        return WorkflowReport(
            workflow_name=file_path.stem,
            file_path=str(file_path),
        )

    wf_name = data.get("name", file_path.stem) or file_path.stem
    report = WorkflowReport(workflow_name=wf_name, file_path=str(file_path))

    jobs = data.get("jobs", {}) or {}
    total_matrix = 0

    for job_name, job_def in jobs.items():
        if not isinstance(job_def, dict):
            continue
        total_matrix += _count_matrix_combinations(job_def)
        steps = job_def.get("steps", []) or []
        for step in steps:
            if not isinstance(step, dict):
                continue
            classification = classify_step(step)
            if classification.category == Category.SIGNAL:
                report.signal_steps.append(classification)
            elif classification.category == Category.NOISE:
                report.noise_steps.append(classification)
            else:
                report.ambiguous_steps.append(classification)

    report.matrix_combinations = total_matrix
    return report


def find_workflows(repo_path: Path) -> list[Path]:
    """Find all GitHub Actions workflow YAML files in a repo."""
    wf_dir = repo_path / ".github" / "workflows"
    if not wf_dir.is_dir():
        return []
    return sorted(
        p for p in wf_dir.iterdir() if p.suffix in (".yml", ".yaml") and p.is_file()
    )


def score_repo(repo_path: Path) -> RepoReport:
    """Score an entire repository's CI workflows."""
    report = RepoReport(repo_path=str(repo_path))
    for wf_path in find_workflows(repo_path):
        try:
            wf_report = score_workflow(wf_path)
            report.workflows.append(wf_report)
        except Exception as e:
            logger.warning("Failed to parse %s: %s", wf_path, e)
            report.workflows.append(
                WorkflowReport(
                    workflow_name=f"{wf_path.stem} (parse error: {e})",
                    file_path=str(wf_path),
                )
            )
    return report
