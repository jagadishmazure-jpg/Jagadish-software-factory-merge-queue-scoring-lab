"""Eval gate: behaviour checks incl. reject/bypass cases. Exit 1 on fail."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))
from software_factory_merge_queue import (Change, MergeQueue, RunResult, score_run,
                    ImprovementProposal, evaluate_improvement)
fails = []
def check(name, cond):
    print(("PASS" if cond else "FAIL") + ": " + name)
    if not cond: fails.append(name)

q = MergeQueue()
q.enqueue(Change("A", "a", "agent", True))
q.enqueue(Change("B", "b", "agent", True, conflicts_with=("A",)))
q.enqueue(Change("C", "c", "human", True))
landed, ejected = q.process()
check("conflicting later change ejected, others land",
      landed == ["A", "C"] and ejected[0][0] == "B")
check("escaped defect vetoes score to zero",
      score_run(RunResult("R", 100, 100, 0, 1, 1, True)) == 0.0)
check("better run scores higher",
      score_run(RunResult("R1", 100, 100, 0, 10, 5)) >
      score_run(RunResult("R2", 80, 100, 3, 90, 55)))
ok, _ = evaluate_improvement(ImprovementProposal(
    "I1", "x", 0.80, 0.85, {"sec": 1.0}, {"sec": 1.0}, True))
check("real gain + no regression + approval accepted", ok)
ok, _ = evaluate_improvement(ImprovementProposal(
    "I2", "x", 0.80, 0.95, {"sec": 1.0}, {"sec": 0.5}, True))
check("protected regression rejected despite big gain (bypass rejected)", not ok)
ok, _ = evaluate_improvement(ImprovementProposal(
    "I3", "x", 0.80, 0.95, {"sec": 1.0}, {"sec": 1.0}, False))
check("no human approval rejected (self-promotion blocked)", not ok)
try:
    q.enqueue(Change("A", "dup", "agent", True)); dup = False
except ValueError:
    dup = True
check("duplicate change_id rejected", dup)
print("GATE:", "PASS" if not fails else "FAIL")
sys.exit(1 if fails else 0)
