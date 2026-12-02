# Project summary

Last updated **November 30, 2026**.

## Goal and implementation

Translate selected Java library behavior into Python using an LLM, then verify and repair it against the original Java implementation. The LLM proposes code; the harness controls acceptance.

- Live Gemini API integration and Docker execution are working. Generated Python is checked in **CPython and Java-embedded GraalPy** against a pinned Java reference.
- Frozen visible tests guide repairs; separate holdout tests evaluate final selected candidates. Paired experiment arms share the same initial translation.
- Guardrails include dependency checks, spending budgets, time and token limits, and best-checkpoint retention. Recent studies allow up to **three repairs**.
- Pruned error feedback and optional per-arm retry history (`TRANSLATION_FAILURES.md`) are implemented. The history is **not model training or cross-trial learning**. Only standard-library dependencies are approved.
- Evidence includes prompts, responses, candidates, execution results, usage, and checksums. Live experiments and synthetic harness tests are reported separately.

## Important experiment results

- **Early pilot:** live Levenshtein translations passed all checks in 3/3 one-shot trials.
- **Commons CLI v3:** 32 methods across five classes; 44 visible and 28 holdout scenarios. In the main study all three initial translations passed. In the memory study, full-task success went from **1/3 one-shot to 3/3 with either repair arm**, with one retry per failure. **Memory added no measured benefit.**
- **CLI v4:** the new holdout detected the archived nullable lookup defect. Full-suite passes were 1/3 with full context and 2/3 with compact guided context. The compact arm used 60.6% fewer input tokens. [Study details](midpoint/CLI_V4_CONTEXT_OBSERVATIONS.md).
- **Commons CSV parser/printer:** v2 uses a 65% smaller source prompt with Java semantic guidance, and 101 development and 59 holdout cases. Full-suite passes improved from **0/3 one-shot to 3/3 in each repair arm**, after one retry each. Headers and broader APIs are out of scope.
- **Commons Codec Hex:** the live v2 continuation reached 110/110 CPython and 108/110 GraalPy holdout cases. An assisted Unicode fix passed 131/131 API cases and all 65,536 Java character digit checks per runtime. [Evidence](midpoint/CODEC_V2_OBSERVATIONS.md).

- **Commons Validator Luhn:** the pilot selected 126/130 holdout cases per runtime. An assisted fix later passed 160/160 regression cases per runtime. [Evidence](midpoint/VALIDATOR_OBSERVATIONS.md).

- **Fresh paired Validator study:** diagnosis and semantic guidance achieved **2/3** full passes versus **0/3** with ordinary repair. The remaining failure involved isolated surrogate inputs in GraalPy. A subsequent factorial study stopped on truncated output before completing any paired comparison. [Paired study](midpoint/PAIRED_DIAGNOSIS_OBSERVATIONS.md) · [Factorial attempt](midpoint/FACTORIAL_DIAGNOSIS_PROTOCOL.md).

- **AlphaTrans comparison:** The four-arm comparison on common JUnit tests is pending. [Published metrics and experiment scope](midpoint/ALPHATRANS_BASELINE_RESULTS.md).

CLI v3 used 11 live calls (~**$0.76**), CSV v1 used 32 (~**$2.59**), and CSV v2 used nine (~**$0.43**). Costs use declared accounting rates. After integrating CSV, Codec and Validator, **145 Python tests passed**. The existing CSV Java qualification passed **10 tests**.

## What the evidence supports—and what remains

Execution-guided repair helped failing translations in these small studies. Retry memory has **not shown an accuracy advantage**. Three trials and correlated checks in two runtimes do not establish broad statistical superiority, and passing these suites does not prove full semantic equivalence.

**Next:** replicate the CLI context comparison across more trials and subjects, and revise the Validator factorial output budget before rerunning. Also open: a same-model AlphaTrans comparison, broader dependency handling, and repository-level translation.

## Details only when needed

- [Complete experiment history](midpoint/EXPERIMENT_RESULTS.md)
- [CLI results](midpoint/CLI_V3_LIVE_OBSERVATIONS.md) · [CSV v2 results and verified translation](midpoint/CSV_V2_OBSERVATIONS.md)
- [Codec completion and provenance](midpoint/CODEC_V2_OBSERVATIONS.md)
- [Retry memory and dependency changes](midpoint/RETRY_MEMORY_OBSERVATIONS.md)
- [Architecture and roadmap](IMPLEMENTATION_PLAN.md) · [Professor feedback response](midpoint/REVIEWER_RESPONSE.md)

**Maintenance:** update after meaningful changes, replacing outdated status. Updating the date does not imply new experiments ran.

[Failure taxonomy and evidence](midpoint/FAILURE_TAXONOMY.md).

## Submission report integration

The updated [five-page report](midpoint/FINAL_REPORT.md) incorporates the CLI v4 results and distinguishes full-task success from case accuracy. [Report comparison](midpoint/REPORT_COMPARISON.md) records agreement and additions. See the [submission checklist](midpoint/SUBMISSION_CHECKLIST.md) for validation scope and remaining format decisions.
