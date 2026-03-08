"""Unit tests for step classification rules."""

from ci_signal_noise.classifier import classify_step
from ci_signal_noise.models import Category


class TestSignalClassification:
    def test_pytest_run_is_signal(self):
        step = {"name": "Run tests", "run": "pytest tests/ -v"}
        result = classify_step(step)
        assert result.category == Category.SIGNAL
        assert "pytest" in result.reason

    def test_ruff_check_is_signal(self):
        step = {"name": "Lint", "run": "ruff check ."}
        result = classify_step(step)
        assert result.category == Category.SIGNAL

    def test_ruff_bare_is_signal(self):
        step = {"run": "ruff ."}
        result = classify_step(step)
        assert result.category == Category.SIGNAL

    def test_mypy_is_signal(self):
        step = {"run": "mypy src/"}
        result = classify_step(step)
        assert result.category == Category.SIGNAL

    def test_npm_test_is_signal(self):
        step = {"run": "npm test"}
        result = classify_step(step)
        assert result.category == Category.SIGNAL

    def test_cargo_test_is_signal(self):
        step = {"run": "cargo test --workspace"}
        result = classify_step(step)
        assert result.category == Category.SIGNAL

    def test_go_test_is_signal(self):
        step = {"run": "go test ./..."}
        result = classify_step(step)
        assert result.category == Category.SIGNAL

    def test_codecov_action_is_signal(self):
        step = {"uses": "codecov/codecov-action@v4"}
        result = classify_step(step)
        assert result.category == Category.SIGNAL

    def test_codeql_is_signal(self):
        step = {"uses": "github/codeql-action/analyze@v3"}
        result = classify_step(step)
        assert result.category == Category.SIGNAL

    def test_docker_build_run_is_signal(self):
        step = {"run": "docker build -t myapp ."}
        result = classify_step(step)
        assert result.category == Category.SIGNAL

    def test_bandit_is_signal(self):
        step = {"run": "bandit -r src/"}
        result = classify_step(step)
        assert result.category == Category.SIGNAL

    def test_eslint_is_signal(self):
        step = {"run": "eslint src/"}
        result = classify_step(step)
        assert result.category == Category.SIGNAL

    def test_npm_build_is_signal(self):
        step = {"run": "npm run build"}
        result = classify_step(step)
        assert result.category == Category.SIGNAL

    def test_pip_install_editable_is_signal(self):
        step = {"run": "pip install -e ."}
        result = classify_step(step)
        assert result.category == Category.SIGNAL


class TestNoiseClassification:
    def test_checkout_is_noise(self):
        step = {"uses": "actions/checkout@v4"}
        result = classify_step(step)
        assert result.category == Category.NOISE
        assert "checkout" in result.reason

    def test_setup_python_is_noise(self):
        step = {"uses": "actions/setup-python@v5", "with": {"python-version": "3.12"}}
        result = classify_step(step)
        assert result.category == Category.NOISE

    def test_setup_node_is_noise(self):
        step = {"uses": "actions/setup-node@v4"}
        result = classify_step(step)
        assert result.category == Category.NOISE

    def test_cache_is_noise(self):
        step = {"uses": "actions/cache@v4"}
        result = classify_step(step)
        assert result.category == Category.NOISE

    def test_pip_install_is_noise(self):
        step = {"run": "pip install -r requirements.txt"}
        result = classify_step(step)
        assert result.category == Category.NOISE

    def test_npm_install_is_noise(self):
        step = {"run": "npm ci"}
        result = classify_step(step)
        assert result.category == Category.NOISE

    def test_apt_get_is_noise(self):
        step = {"run": "sudo apt-get install -y libfoo-dev"}
        result = classify_step(step)
        assert result.category == Category.NOISE

    def test_upload_artifact_is_noise(self):
        step = {"uses": "actions/upload-artifact@v4"}
        result = classify_step(step)
        assert result.category == Category.NOISE

    def test_stale_bot_is_noise(self):
        step = {"uses": "actions/stale@v9"}
        result = classify_step(step)
        assert result.category == Category.NOISE

    def test_echo_is_noise(self):
        step = {"run": "echo 'Hello world'"}
        result = classify_step(step)
        assert result.category == Category.NOISE


class TestAmbiguousClassification:
    def test_unknown_action_is_ambiguous(self):
        step = {"uses": "some-org/custom-action@v1"}
        result = classify_step(step)
        assert result.category == Category.AMBIGUOUS

    def test_unknown_run_is_ambiguous(self):
        step = {"run": "python scripts/deploy.py"}
        result = classify_step(step)
        assert result.category == Category.AMBIGUOUS

    def test_empty_step_is_ambiguous(self):
        step = {"name": "Do something"}
        result = classify_step(step)
        assert result.category == Category.AMBIGUOUS
