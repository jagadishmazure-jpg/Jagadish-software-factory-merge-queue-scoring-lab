import pytest
from software_factory_merge_queue import (Change, MergeQueue, RunResult, score_run,
                    ImprovementProposal, evaluate_improvement)

def test_fifo_order():
    q = MergeQueue()
    for i in "ABC": q.enqueue(Change(i, i, "agent", True))
    assert q.order() == ["A", "B", "C"]

def test_priority_jumps_ahead_stably():
    q = MergeQueue()
    q.enqueue(Change("A", "a", "agent", True))
    q.enqueue(Change("HOT", "hotfix", "human", True, priority=10))
    q.enqueue(Change("B", "b", "agent", True))
    assert q.order() == ["HOT", "A", "B"]

def test_conflict_ejected_rest_land():
    q = MergeQueue()
    q.enqueue(Change("A", "a", "agent", True))
    q.enqueue(Change("B", "b", "agent", True, conflicts_with=("A",)))
    q.enqueue(Change("C", "c", "agent", True))
    landed, ejected = q.process()
    assert landed == ["A", "C"] and ejected[0][0] == "B"

def test_own_checks_fail_ejected():
    q = MergeQueue(); q.enqueue(Change("A", "a", "agent", False))
    landed, ejected = q.process()
    assert landed == [] and "own checks" in ejected[0][1]

def test_duplicate_rejected():
    q = MergeQueue(); q.enqueue(Change("A", "a", "agent", True))
    with pytest.raises(ValueError): q.enqueue(Change("A", "a2", "human", True))

def test_bad_author_kind_rejected():
    q = MergeQueue()
    with pytest.raises(ValueError): q.enqueue(Change("A", "a", "robot", True))

def test_self_conflict_rejected():
    q = MergeQueue()
    with pytest.raises(ValueError):
        q.enqueue(Change("A", "a", "agent", True, conflicts_with=("A",)))

def test_score_perfect_run():
    assert score_run(RunResult("R", 100, 100, 0, 0, 0)) == 1.0

def test_escaped_defect_veto():
    assert score_run(RunResult("R", 100, 100, 0, 0, 0, True)) == 0.0

def test_score_ordering():
    assert score_run(RunResult("G", 99, 100, 0, 20, 10)) > \
           score_run(RunResult("B", 70, 100, 4, 95, 58))

def test_score_validation():
    with pytest.raises(ValueError): score_run(RunResult("R", 5, 0, 0, 0, 0))
    with pytest.raises(ValueError): score_run(RunResult("R", 11, 10, 0, 0, 0))
    with pytest.raises(ValueError): score_run(RunResult("R", 5, 10, -1, 0, 0))

def test_over_budget_components_floor_at_zero():
    assert score_run(RunResult("R", 100, 100, 0, 500, 500)) == 0.8

def _p(**kw):
    base = dict(proposal_id="I", description="x", baseline_score=0.80,
                candidate_score=0.86, protected_before={"sec": 1.0},
                protected_after={"sec": 1.0}, human_approved=True)
    base.update(kw); return ImprovementProposal(**base)

def test_improvement_accepted():
    ok, reasons = evaluate_improvement(_p()); assert ok and reasons == []

def test_small_gain_rejected():
    ok, r = evaluate_improvement(_p(candidate_score=0.805))
    assert not ok and any("below" in x for x in r)

def test_protected_regression_rejected():
    ok, r = evaluate_improvement(_p(candidate_score=0.99,
                                    protected_after={"sec": 0.9}))
    assert not ok and any("regressed" in x for x in r)

def test_missing_protected_metric_rejected():
    ok, r = evaluate_improvement(_p(protected_after={}))
    assert not ok and any("missing" in x for x in r)

def test_no_human_approval_rejected():
    ok, r = evaluate_improvement(_p(human_approved=False))
    assert not ok and any("human" in x for x in r)

def test_empty_queue_process():
    assert MergeQueue().process() == ([], [])
