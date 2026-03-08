"""CLI entry point for ci-signal-noise scorer."""

import logging
from pathlib import Path

import click

from .models import RepoReport
from .scorer import score_repo


def _pct(n: int, total: int) -> str:
    if total == 0:
        return "  -"
    return f"{n / total * 100:3.0f}%"


def _print_report(report: RepoReport) -> None:
    """Print a formatted table of workflow scores."""
    if not report.workflows:
        click.echo(f"No workflows found in {report.repo_path}")
        return

    # Header
    click.echo()
    click.echo(f"  CI Signal-to-Noise Report: {report.repo_path}")
    click.echo(f"  {'─' * 72}")
    click.echo(
        f"  {'Workflow':<35} {'Signal':>7} {'Noise':>7} {'Ambig':>7} {'Score':>7}"
    )
    click.echo(f"  {'─' * 72}")

    for wf in report.workflows:
        total = len(wf.signal_steps) + len(wf.noise_steps) + len(wf.ambiguous_steps)
        sig_pct = _pct(len(wf.signal_steps), total)
        noise_pct = _pct(len(wf.noise_steps), total)
        amb_pct = _pct(len(wf.ambiguous_steps), total)
        score_str = f"{wf.score:5.1f}" if total > 0 else "    -"
        name = wf.workflow_name[:35]
        click.echo(f"  {name:<35} {sig_pct:>7} {noise_pct:>7} {amb_pct:>7} {score_str:>7}")

    click.echo(f"  {'─' * 72}")
    total_steps = report.total_signal + report.total_noise + report.total_ambiguous
    click.echo(
        f"  {'OVERALL':<35} "
        f"{_pct(report.total_signal, total_steps):>7} "
        f"{_pct(report.total_noise, total_steps):>7} "
        f"{_pct(report.total_ambiguous, total_steps):>7} "
        f"{report.score:5.1f}"
    )
    click.echo()


@click.group()
def main():
    """CI Signal-to-Noise Scorer — measure how much of your CI is actual testing."""
    pass


@main.command()
@click.argument("directory", default=".", type=click.Path(exists=True, file_okay=False))
@click.option("--detail", is_flag=True, help="Show per-step classification details.")
@click.option("--verbose", "-v", is_flag=True, help="Enable verbose logging for diagnostics.")
def scan(directory: str, detail: bool, verbose: bool):
    """Scan a repository's GitHub Actions workflows and score them."""
    if verbose:
        logging.basicConfig(level=logging.DEBUG, format="%(levelname)s: %(message)s")

    repo_path = Path(directory).resolve()
    report = score_repo(repo_path)
    _print_report(report)

    if detail:
        for wf in report.workflows:
            click.echo(f"  Details: {wf.workflow_name}")
            for s in wf.signal_steps:
                click.echo(f"    + SIGNAL  {s.name:<40} {s.reason}")
            for s in wf.noise_steps:
                click.echo(f"    - NOISE   {s.name:<40} {s.reason}")
            for s in wf.ambiguous_steps:
                click.echo(f"    ? AMBIG   {s.name:<40} {s.reason}")
            click.echo()
