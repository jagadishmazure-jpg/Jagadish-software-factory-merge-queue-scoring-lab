"""Core logic: merge-queue ordering, weighted run scoring, improvement gate.

Deterministic and offline. A merge queue tests each change against the
result of the changes ahead of it, so two green branches cannot land a red
main. A run score turns many signals into one comparable number with hard
vetoes. The improvement gate only accepts a proposed change to the factory
itself when it measurably helps and breaks nothing protected.
"""
from dataclasses import dataclass, field

@dataclass(frozen=True)
class Change:
    change_id: str
    title: str
    author_kind: str          # "human" or "agent"
    checks_pass: bool         # checks on the branch alone
    conflicts_with: tuple = ()  # change_ids this breaks when combined
    priority: int = 0         # higher jumps ahead; ties keep arrival order

    def validate(self):
        if not self.change_id.strip():
            raise ValueError("change_id must not be empty")
        if self.author_kind not in ("human", "agent"):
            raise ValueError("author_kind must be human or agent")
        if self.change_id in self.conflicts_with:
            raise ValueError("a change cannot conflict with itself")

@dataclass
class MergeQueue:
    """FIFO queue with speculative testing against everything ahead."""
    _queue: list = field(default_factory=list)
    _landed: list = field(default_factory=list)

    def enqueue(self, change):
        change.validate()
        if any(c.change_id == change.change_id for c in self._queue + self._landed):
            raise ValueError(f"duplicate change_id: {change.change_id}")
        self._queue.append(change)
        self._queue.sort(key=lambda c: -c.priority)  # stable: FIFO within priority
        return [c.change_id for c in self._queue]

    def order(self):
        return [c.change_id for c in self._queue]

    def process(self):
        """Test each change on top of landed changes, in queue order.

        Returns (landed_ids, ejected) with ejected as [(id, reason)].
        A change whose own checks fail, or which conflicts with anything
        already landed, is ejected and the queue continues: one bad change
        never blocks the rest forever.
        """
        ejected = []
        for change in list(self._queue):
            landed_ids = [c.change_id for c in self._landed]
            blockers = [b for b in change.conflicts_with if b in landed_ids]
            if not change.checks_pass:
                ejected.append((change.change_id, "own checks failed"))
            elif blockers:
                ejected.append((change.change_id,
                                f"conflicts with landed {','.join(blockers)}"))
            else:
                self._landed.append(change)
            self._queue.remove(change)
        return [c.change_id for c in self._landed], ejected

@dataclass(frozen=True)
class RunResult:
    run_id: str
    tests_passed: int
    tests_total: int
    review_findings: int      # unresolved serious findings
    cost_units: float         # abstract compute/token cost
    minutes: float
    escaped_defect: bool = False   # defect reached users: hard veto

WEIGHTS = {"tests": 0.55, "review": 0.25, "cost": 0.10, "speed": 0.10}

def score_run(run, cost_budget=100.0, minute_budget=60.0):
    """Weighted 0..1 score. An escaped defect vetoes the score to 0."""
    if run.tests_total <= 0:
        raise ValueError("tests_total must be positive")
    if not 0 <= run.tests_passed <= run.tests_total:
        raise ValueError("tests_passed out of range")
    if run.review_findings < 0 or run.cost_units < 0 or run.minutes < 0:
        raise ValueError("findings, cost and minutes must be >= 0")
    if run.escaped_defect:
        return 0.0
    parts = {
        "tests": run.tests_passed / run.tests_total,
        "review": 1.0 / (1.0 + run.review_findings),
        "cost": max(0.0, 1.0 - run.cost_units / cost_budget) if cost_budget else 0.0,
        "speed": max(0.0, 1.0 - run.minutes / minute_budget) if minute_budget else 0.0,
    }
    return round(sum(WEIGHTS[k] * parts[k] for k in WEIGHTS), 4)

@dataclass(frozen=True)
class ImprovementProposal:
    proposal_id: str
    description: str
    baseline_score: float
    candidate_score: float
    protected_before: dict    # e.g. {"security_checks": 1.0}
    protected_after: dict
    human_approved: bool = False

def evaluate_improvement(p, min_gain=0.02):
    """Self-improvement gate. Returns (accepted, reasons).

    Accept only when the score gain clears min_gain, no protected metric
    regresses at all, and a human approved. The factory may propose;
    it may never silently promote its own change.
    """
    reasons = []
    gain = round(p.candidate_score - p.baseline_score, 4)
    if gain < min_gain:
        reasons.append(f"gain {gain} below required {min_gain}")
    for name, before in p.protected_before.items():
        after = p.protected_after.get(name)
        if after is None:
            reasons.append(f"protected metric missing after: {name}")
        elif after < before:
            reasons.append(f"protected metric regressed: {name} {before}->{after}")
    if not p.human_approved:
        reasons.append("human approval required before promotion")
    return (not reasons), reasons
