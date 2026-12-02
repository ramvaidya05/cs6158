# State-comparison study

Method-level comparison of Java and Python intermediate states for translation
debugging. Results and their interpretation are in [RESULTS.md](RESULTS.md).

| File | Role |
|---|---|
| `java/StateTracer.java` | JDI tracer for the Java reference library (arguments, receiver fields, results, exceptions) |
| `pytracer.py` | `sys.monitoring` tracer, run inside the pinned CPython container |
| `runner.py` | Runs both tracers and caches traces under `cache/` |
| `align.py` | Call matching, value normalization, divergence localization (frozen: `results/matcher_frozen.sha256`) |
| `subjects.py` | Validator, Codec and CLI suites and prompts, taken from the project's existing generators |
| `mutate.py`, `build_bugs.py` | Injected and natural bug sets |
| `rq2_alignment.py` | RQ2: false divergences and coverage on correct translations, with matcher ablation |
| `rq3_localize.py` | RQ3/RQ4: localization accuracy against stack-trace, test-entry, Ochiai and random baselines |
| `feedback.py`, `rq1_repair.py`, `llm.py` | RQ1: five-arm repair experiment (needs a working `GEMINI_API_KEY`) |
| `summarize.py` | Aggregates everything into `results/summary.json` |

## Reproduce

From `midpoint/`. Requires the bootstrapped Java harness, Docker with the pinned
`migration-lab-cpython:v1` image, and Python 3.12.

```sh
python3.12 -m state_study.build_bugs natural
python3.12 -m state_study.build_bugs mutants --subject validator --base translations/commons_validator_luhn.py --screen 70 --keep 25
python3.12 -m state_study.build_bugs mutants --subject codec --base translations/commons_codec_hex.py --screen 45 --keep 20
python3.12 -m state_study.build_bugs mutants --subject cli --base state_study/results/correct/cli/nat-8c3c097458.py --screen 45 --keep 13 --seed 11
python3.12 -m state_study.rq2_alignment
python3.12 -m state_study.rq3_localize validator codec cli
python3.12 -m state_study.summarize
```

To run the repair experiment once a valid key is configured (`scripts/configure_key.py --provider gemini`):

```sh
python3.12 -m state_study.rq1_repair --dry-run
python3.12 -m state_study.rq1_repair --subjects validator codec cli --limit 15
```

The Java trace of a full suite takes about 20 s (Validator) to 60 s (CLI).
Python traces take 1–60 s per candidate. Both are cached by content hash.
