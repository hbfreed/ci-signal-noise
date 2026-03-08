"""Rule-based classifier for GitHub Actions workflow steps."""

import re

from .models import Category, StepClassification

# ── Signal patterns ──────────────────────────────────────────────────────────

# Action uses that indicate signal
SIGNAL_ACTIONS: list[tuple[re.Pattern, str]] = [
    (re.compile(r"codecov/"), "coverage upload"),
    (re.compile(r"coverallsapp/"), "coverage upload"),
    (re.compile(r"github/codeql-action"), "security scan (CodeQL)"),
    (re.compile(r"aquasecurity/trivy"), "security scan (Trivy)"),
    (re.compile(r"pypa/gh-action-pypi-publish"), "package publish"),
    (re.compile(r"docker/(build-push|login)-action"), "docker build/push"),
    (re.compile(r"softprops/action-gh-release"), "release creation"),
    (re.compile(r"EndBug/add-and-commit"), "auto-commit (signal)"),
]

# Run command substrings that indicate signal
SIGNAL_RUN_PATTERNS: list[tuple[re.Pattern, str]] = [
    (re.compile(r"\bpytest\b"), "test runner (pytest)"),
    (re.compile(r"\bjest\b"), "test runner (jest)"),
    (re.compile(r"\bvitest\b"), "test runner (vitest)"),
    (re.compile(r"\bmocha\b"), "test runner (mocha)"),
    (re.compile(r"\bcargo\s+test\b"), "test runner (cargo test)"),
    (re.compile(r"\bgo\s+test\b"), "test runner (go test)"),
    (re.compile(r"\bnpm\s+test\b"), "test runner (npm test)"),
    (re.compile(r"\byarn\s+test\b"), "test runner (yarn test)"),
    (re.compile(r"\bpnpm\s+test\b"), "test runner (pnpm test)"),
    (re.compile(r"\bmake\s+test\b"), "test runner (make test)"),
    (re.compile(r"\brunittest\b"), "test runner (unittest)"),
    (re.compile(r"\bnox\b"), "test runner (nox)"),
    (re.compile(r"\btox\b"), "test runner (tox)"),
    (re.compile(r"\bruff\s+(check|format)"), "linter (ruff)"),
    (re.compile(r"\bruff\b(?!.*install)"), "linter (ruff)"),
    (re.compile(r"\bflake8\b"), "linter (flake8)"),
    (re.compile(r"\bpylint\b"), "linter (pylint)"),
    (re.compile(r"\bmypy\b"), "type checker (mypy)"),
    (re.compile(r"\bpyright\b"), "type checker (pyright)"),
    (re.compile(r"\bblack\s+--check\b"), "formatter check (black)"),
    (re.compile(r"\bisort\s+--check\b"), "import sort check (isort)"),
    (re.compile(r"\beslint\b"), "linter (eslint)"),
    (re.compile(r"\bprettier\s+--check\b"), "formatter check (prettier)"),
    (re.compile(r"\bbandit\b"), "security scan (bandit)"),
    (re.compile(r"\bsafety\s+check\b"), "dependency audit (safety)"),
    (re.compile(r"\bnpm\s+audit\b"), "dependency audit (npm)"),
    (re.compile(r"\bcargo\s+build\b"), "build (cargo)"),
    (re.compile(r"\bgo\s+build\b"), "build (go)"),
    (re.compile(r"\bmake\s+build\b"), "build (make)"),
    (re.compile(r"\bcmake\b"), "build (cmake)"),
    (re.compile(r"\bnpm\s+run\s+build\b"), "build (npm)"),
    (re.compile(r"\byarn\s+build\b"), "build (yarn)"),
    (re.compile(r"\bpip\s+install\s+(-e\s+)?\.(\s|$|\[)"), "package build (pip install .)"),
    (re.compile(r"\bpython\s+setup\.py\b"), "build (setup.py)"),
    (re.compile(r"\bcargo\s+clippy\b"), "linter (clippy)"),
    (re.compile(r"\bgolangci-lint\b"), "linter (golangci-lint)"),
    (re.compile(r"\bdocker\s+build\b"), "docker build"),
    (re.compile(r"\bcoverage\b"), "coverage"),
]

# ── Noise patterns ───────────────────────────────────────────────────────────

NOISE_ACTIONS: list[tuple[re.Pattern, str]] = [
    (re.compile(r"actions/checkout"), "repo checkout"),
    (re.compile(r"actions/setup-"), "environment setup"),
    (re.compile(r"actions/cache"), "cache"),
    (re.compile(r"actions/upload-artifact"), "artifact upload"),
    (re.compile(r"actions/download-artifact"), "artifact download"),
    (re.compile(r"actions/stale"), "stale issue bot"),
    (re.compile(r"actions/labeler"), "label bot"),
    (re.compile(r"peter-evans/create-pull-request"), "automated PR"),
    (re.compile(r"peter-evans/create-or-update-comment"), "PR comment bot"),
    (re.compile(r"marocchino/sticky-pull-request-comment"), "PR comment bot"),
    (re.compile(r"8398a7/action-slack"), "slack notification"),
    (re.compile(r"slackapi/"), "slack notification"),
    (re.compile(r"rtCamp/action-slack-notify"), "slack notification"),
    (re.compile(r"crazy-max/ghaction-import-gpg"), "GPG import"),
    (re.compile(r"google-github-actions/auth"), "GCP auth"),
    (re.compile(r"aws-actions/configure-aws-credentials"), "AWS auth"),
    (re.compile(r"azure/login"), "Azure auth"),
    (re.compile(r"dorny/paths-filter"), "path filter"),
    (re.compile(r"tj-actions/changed-files"), "changed files detection"),
    (re.compile(r"hmarr/auto-approve-action"), "auto-approve bot"),
    (re.compile(r"mshick/add-pr-comment"), "PR comment bot"),
    (re.compile(r"actions/github-script"), "github script utility"),
]

NOISE_RUN_PATTERNS: list[tuple[re.Pattern, str]] = [
    (re.compile(r"\bpip\s+install\b(?!.*-e\s+\.)"), "dependency install (pip)"),
    (re.compile(r"\bnpm\s+(ci|install)\b"), "dependency install (npm)"),
    (re.compile(r"\byarn\s+install\b"), "dependency install (yarn)"),
    (re.compile(r"\bpnpm\s+install\b"), "dependency install (pnpm)"),
    (re.compile(r"\bapt-get\s+(install|update)\b"), "system package install"),
    (re.compile(r"\bbrew\s+install\b"), "system package install (brew)"),
    (re.compile(r"\bgit\s+(config|fetch|clone)\b"), "git housekeeping"),
    (re.compile(r"\becho\s+"), "echo/print"),
    (re.compile(r"\bmkdir\s+"), "directory creation"),
    (re.compile(r"GITHUB_OUTPUT|GITHUB_ENV"), "github env setup"),
    (re.compile(r"\bwhoami\b|\bid\b"), "identity check"),
]


def classify_step(step: dict) -> StepClassification:
    """Classify a single GitHub Actions workflow step."""
    name = step.get("name", "") or ""
    uses = step.get("uses", "") or ""
    run = step.get("run", "") or ""

    step_label = name or uses or (run[:60] + "..." if len(run) > 60 else run) or "(unnamed)"

    # Check 'uses' field first
    if uses:
        for pattern, reason in SIGNAL_ACTIONS:
            if pattern.search(uses):
                return StepClassification(step_label, Category.SIGNAL, reason)
        for pattern, reason in NOISE_ACTIONS:
            if pattern.search(uses):
                return StepClassification(step_label, Category.NOISE, reason)

    # Check 'run' field
    if run:
        for pattern, reason in SIGNAL_RUN_PATTERNS:
            if pattern.search(run):
                return StepClassification(step_label, Category.SIGNAL, reason)
        for pattern, reason in NOISE_RUN_PATTERNS:
            if pattern.search(run):
                return StepClassification(step_label, Category.NOISE, reason)

    # Fallback: ambiguous
    return StepClassification(step_label, Category.AMBIGUOUS, "unknown step")
