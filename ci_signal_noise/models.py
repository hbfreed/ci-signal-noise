from dataclasses import dataclass, field
from enum import Enum


class Category(Enum):
    SIGNAL = "signal"
    NOISE = "noise"
    AMBIGUOUS = "ambiguous"


@dataclass
class StepClassification:
    name: str
    category: Category
    reason: str


@dataclass
class WorkflowReport:
    workflow_name: str
    file_path: str
    signal_steps: list[StepClassification] = field(default_factory=list)
    noise_steps: list[StepClassification] = field(default_factory=list)
    ambiguous_steps: list[StepClassification] = field(default_factory=list)
    matrix_combinations: int = 0

    @property
    def total_classified(self) -> int:
        return len(self.signal_steps) + len(self.noise_steps)

    @property
    def score(self) -> float:
        """Signal-to-noise score: signal/(signal+noise)*100. Ambiguous steps excluded."""
        if self.total_classified == 0:
            return 0.0
        return len(self.signal_steps) / self.total_classified * 100


@dataclass
class RepoReport:
    repo_path: str
    workflows: list[WorkflowReport] = field(default_factory=list)

    @property
    def total_signal(self) -> int:
        return sum(len(w.signal_steps) for w in self.workflows)

    @property
    def total_noise(self) -> int:
        return sum(len(w.noise_steps) for w in self.workflows)

    @property
    def total_ambiguous(self) -> int:
        return sum(len(w.ambiguous_steps) for w in self.workflows)

    @property
    def total_classified(self) -> int:
        return self.total_signal + self.total_noise

    @property
    def score(self) -> float:
        if self.total_classified == 0:
            return 0.0
        base = self.total_signal / self.total_classified * 100
        # Matrix diversity bonus: only from jobs that actually define a matrix strategy.
        # _count_matrix_combinations returns 0 for non-matrix jobs, so only real matrix
        # diversity contributes to the bonus.
        total_matrix = sum(w.matrix_combinations for w in self.workflows)
        if total_matrix > 1:
            bonus = min(10, (total_matrix - 1) * 2)
            return min(100.0, base + bonus)
        return base
