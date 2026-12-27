# HORUS AI — Intelligent Physical Engineering & Simulation

Agent harness for Kaggle's **Physical-Engineering's Last Exam**
(Agent Harness Development track), by Diana López Aguilar
(Kaggle `anuryxsistem`, GitHub `dyann1984`).

Rebuilt from scratch on 2026-12-27 after the author's machine was
formatted. Recovered from Kaggle: the writeup draft (5/6, Links pending),
20 notebooks (incl. HERMES V25, HERMES V17 ANUBIS EVAL) and 32 datasets.
Large datasets were intentionally **not** downloaded into this repo.

## Design

`plan -> calculate -> verify -> answer with evidence`

- **harness.py** — deterministic core. Takes a structured problem
  (expression + variables with units + expected unit), converts to SI,
  evaluates symbolically with sympy (plain Python fallback), and runs
  full dimensional analysis over the 7 SI base dimensions. A result is
  only returned as an answer when dimensions match; mismatches and
  incompatible additions are rejected with an explicit limitation.
  Free-text translation into structured form is done upstream by the
  model declared in `submission.yaml`, so every numeric claim here is
  reproducible without a model call.
- **serve.py** — JSON-lines stdin/stdout entry point, no network.
- **artifacts/** — real local evidence only: `test_log.txt`,
  `sample_runs.jsonl`, `demo_run.json`. No metrics are claimed beyond
  these logs.

## Run

```bash
pip install -r requirements.txt
python3 tests/test_harness.py
echo '{"problem":"KE","expression":"0.5*m*v**2","variables":{"m":[2,"kg"],"v":[3,"m/s"]},"expected_unit":"J"}' | python3 serve.py
```

## Models (disclosure)

- Final evaluation: a `google-cloud/*` model, declared in
  `submission.yaml` (exact identifier to confirm before submitting).
- Development: local open-weight model / author's own API key with
  training and data sharing disabled, per organizer guidance
  (2026-12-22). No Vertex AI credits were used.

## Status / TODO before 2027-01-05 17:59 CST

- [ ] Confirm exact `google-cloud/*` model id and name development model(s)
- [ ] Push to GitHub `dyann1984` (awaiting author's approval) and paste
      repo URL + commit SHA into the Kaggle writeup Links (5/6 -> 6/6)
- [ ] Rewrite writeup description (<=2000 words, results not future tense)
- [ ] Add cover + 3 figures (architecture, verification flow, results)
- [ ] Submit writeup
