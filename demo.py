"""Worked example: NorthHarvest fictional changes through queue + scoring."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))
from software_factory_merge_queue import (Change, MergeQueue, RunResult, score_run,
                    ImprovementProposal, evaluate_improvement)

q = MergeQueue()
for c in [Change("CH-1", "Add order tracking page", "agent", True),
          Change("CH-2", "Change order status codes", "agent", True,
                 conflicts_with=("CH-1",)),
          Change("CH-3", "Fix refund email wording", "human", True),
          Change("CH-4", "Experimental search rewrite", "agent", False)]:
    print("enqueue", c.change_id, "-> queue", q.enqueue(c))
landed, ejected = q.process()
print("landed:", landed)
for cid, reason in ejected:
    print("ejected:", cid, "-", reason)

for r in [RunResult("RUN-A", 98, 100, 1, 40, 25),
          RunResult("RUN-B", 100, 100, 0, 90, 55),
          RunResult("RUN-C", 100, 100, 0, 10, 5, escaped_defect=True)]:
    print(r.run_id, "score", score_run(r))

p = ImprovementProposal("IMP-1", "Add contract-test step to runner template",
                        0.81, 0.86, {"security_checks": 1.0},
                        {"security_checks": 1.0}, human_approved=True)
print("improvement IMP-1:", evaluate_improvement(p))
p2 = ImprovementProposal("IMP-2", "Skip review step to go faster",
                         0.81, 0.90, {"security_checks": 1.0},
                         {"security_checks": 0.6}, human_approved=True)
print("improvement IMP-2:", evaluate_improvement(p2))
