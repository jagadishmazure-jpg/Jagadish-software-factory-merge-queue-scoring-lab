# Software Factory Merge Queue & Scoring Lab

By Aventure Cloud

## Recruiter summary

Executable merge queue (FIFO + priority lane, speculative conflict ejection), weighted run scoring with escaped-defect veto, and a self-improvement gate that rejects protected-metric regression and unapproved self-promotion. Offline, deterministic, standard library only, fictional NorthHarvest data. 18 tests.

## Architecture

```mermaid
flowchart LR
  Changes --> Queue[Merge queue: order + speculative test]
  Queue --> Landed
  Queue --> Ejected[Ejected with reason]
  Runs --> Score[Weighted score + veto]
  Score --> Gate[Improvement gate: gain + no regression + human approval]
```

## How it works

Core logic lives in `src/` as small dataclasses and pure functions. `demo.py` prints a worked example; `eval_gate.py` checks real behaviour including reject and bypass cases and exits non-zero on failure. Knowledge notes are in `knowledge/`.

## Real run output

`python3 demo.py`:

```text
enqueue CH-1 -> queue ['CH-1']
enqueue CH-2 -> queue ['CH-1', 'CH-2']
enqueue CH-3 -> queue ['CH-1', 'CH-2', 'CH-3']
enqueue CH-4 -> queue ['CH-1', 'CH-2', 'CH-3', 'CH-4']
landed: ['CH-1', 'CH-3']
ejected: CH-2 - conflicts with landed CH-1
ejected: CH-4 - own checks failed
RUN-A score 0.7823
RUN-B score 0.8183
RUN-C score 0.0
improvement IMP-1: (True, [])
improvement IMP-2: (False, ['protected metric regressed: security_checks 1.0->0.6'])
```

`python3 eval_gate.py`:

```text
PASS: conflicting later change ejected, others land
PASS: escaped defect vetoes score to zero
PASS: better run scores higher
PASS: real gain + no regression + approval accepted
PASS: protected regression rejected despite big gain (bypass rejected)
PASS: no human approval rejected (self-promotion blocked)
PASS: duplicate change_id rejected
GATE: PASS
```

## How to run

```bash
python3 demo.py
python3 eval_gate.py
python3 -m pytest -q
```

## Honest limits

Offline simulation with fictional data. No cloud resources, no network, no real repository or model calls. Deployment shapes in the companion document are shown, not run.
