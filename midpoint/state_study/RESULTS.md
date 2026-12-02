# Cross-language state comparison: evidence (Nov 30 – Dec 1, 2026)

This study tests one idea: when a Java-to-Python translation is wrong, compare
the **intermediate program states** of the Java original and the Python
translation, method call by method call, and use the first disagreement to say
where the bug is. All numbers below come from files in `state_study/results/`
and can be regenerated with the commands in [README.md](README.md).

**What ran.** RQ2, RQ3 and RQ4 need no model calls and ran in full. RQ1 (does
state feedback make LLM repair better?) ran on free-tier Gemini models. 77 bugs
were repaired under all five feedback arms, 74 of them with
`gemini-3.5-flash-lite`.

## How states are recorded and matched

1. **Java side.** A small JDI debugger (`java/StateTracer.java`) runs the
   pinned Commons library on every test case. For every call into
   `org.apache.commons.*` it records the arguments, the receiver object's fields
   before and after the call, and the return value or thrown exception.
2. **Python side.** `pytracer.py` runs the candidate in the project's
   network-less CPython 3.12 container. It uses `sys.monitoring` to record the
   same information for every function defined in the candidate.
3. **Matching calls** (`align.py`). Calls are paired by method name after
   normalization: `calculateModulus` matches `calculate_modulus`, and `<init>`
   matches `__init__`. A call that has no counterpart in the other language is
   made transparent. Examples are a Python-only helper or the test adapter
   `run`. Its children take its place, so inlined or split helpers still align.
   Sibling calls are aligned with a longest common subsequence.
4. **Comparing values.** Each pair of values is judged *match*, *mismatch* or
   *unknown*, and *unknown* never counts as a divergence. Values are first put
   into a common form: Java `int`/`long` vs. Python `int`, `char` vs.
   one-character `str`, signed `byte[]` vs. unsigned `bytes`, `null` vs. `None`,
   and strings compared as UTF-16 code units. Objects are compared field by
   field, on the fields whose normalized names exist on both sides.
5. **Localizing.** Walk the matched calls in execution order. If a call
   receives different inputs, blame the Python function that made the call. If
   inputs agree but outputs differ, step into that call. If no call inside it
   disagrees, blame it. Python-only helpers under the blamed call are ranked
   right after it.

### Matching rules added during development (all disclosed)

| # | Rule | Why | Tuned on |
|---|------|-----|----------|
| 1 | Compare strings as UTF-16 code units | Java `String` is UTF-16; Python `str` is code points (`𝟙` is 2 Java chars, 1 Python char) | Validator, `translations/commons_validator_luhn.py` |
| 2 | Ignore calls made from Java static initializers | Class loading inside a test runs unrelated `isBlankOrNull` calls | same |
| 3 | A Python programming error (`IndexError`, `TypeError`, ...) only matches its Java analogue | `CheckDigitException` vs `IndexError` was being counted as "both raised" | a Validator mutant's rendered feedback |
| 4 | In object fields, `null` on one side only is *unknown* | Java creates fields lazily; Python creates them in `__init__` | `fixtures/commons_cli_v3.py` |
| 5 | In arguments, `null` vs an empty collection is *unknown* | Python's `def f(x=None)` mutable-default idiom | CLI correct translation `nat-8c3c097458` |
| 6 | Collapse Java overload delegation (`parse(a,b)` calling `parse(a,b,null)`) when only one side has it | The extra same-name level hid every call below `parse` | **added after seeing CLI mutant results** |

Rule 6 was motivated by the development bug set. To check that it does not just
fit those bugs, we froze the matcher (`results/matcher_frozen.sha256`) and
built **new mutants from a CLI translation that had not been looked at**
(`nat-c92643d270`). Those results are reported separately as "held-out".

## Data

* **Subjects:** Commons Validator 1.9.0 Luhn (30 development / 130 held-out
  test cases), Commons Codec 1.22.1 Hex (21 / 110), and Commons CLI 1.9.0
  stateful API sequences (75 / 12). These are the project's existing frozen
  suites.
* **Correct translations (RQ2):** 19 translations that pass every case. 16
  are LLM outputs archived by earlier project runs, plus 3 project files
  (`translations/commons_validator_luhn.py`, `translations/commons_codec_hex.py`,
  and `fixtures/commons_cli_v3.py`).
* **Injected bugs (RQ3/RQ4):** single-site mutants of correct translations
  that fail at least one development test. The operators imitate translation
  slips: boundary `<`/`<=`, negated condition, dropped statement, off-by-one
  constant, `is None` written as `not x`, dropped defensive copy, and others.
  * Development set: 71 bugs. Validator 25, Codec 20, and CLI 26 from two
    different translations.
  * Held-out set: 15 CLI bugs from a third translation.
  * Screening (Codec and CLI; the Validator screening log was not kept
    because that job was stopped early): of 180 mutants run, 114 failed a
    development test and 66 survived. One kept mutant changes a class-level
    constant, so it has no faulty *function*. It is kept and counts as a miss
    for every technique.
* **Natural bugs:** 12 failing LLM translations from earlier runs (after
  dropping 15 that never load because they target an older contract, plus a
  planted replay fixture). For 5 of them a later attempt in the same trial
  passes every case. The functions that repair changed serve as approximate
  ground truth.

## RQ2. Can intermediate states be matched across Java and Python?

On a translation that passes every test, a perfect matcher reports nothing.
Every reported divergence is either a false alarm or a real internal difference
that the tests cannot observe.

**Matcher ablation, all 19 correct translations, 1,916 test cases** (`results/rq2_alignment.json`)

| Matcher | Cases with a reported divergence | Java calls matched | Python calls matched |
|---|---:|---:|---:|
| **Full matcher** | 290 (15.1%) | 83% | 87% |
| without receiver-object fields | 176 (9.2%) | 83% | 87% |
| without lifting one-sided helpers | 140 (7.3%) | 25% | 26% |
| exact names (no camelCase↔snake_case) | 296 (15.4%) | 53% | 55% |
| raw value equality (no type normalization) | 1,898 (99.1%) | 83% | 87% |
| naive (exact names, no lifting, raw values) | 1,305 (68.1%) | 21% | 22% |

**What the 290 remaining divergences are.** We inspected every divergence site:

* **158 cases are real but unobservable differences.** The two programs
  genuinely compute different internal state, and the tests cannot see it:
  * In two CLI translations, the parser's private `cmd` field after `parse()`
    holds a fresh empty `CommandLine` instead of the one it returned (140
    cases).
  * `MissingOptionException` messages print a Python object address where
    Java prints `[-j JSON, -x XML]` (12 cases). Messages are not scored by the
    tests.
  * One Validator translation trims `' '` as blank and walks code points
    instead of UTF-16 units (6 cases). Final outputs still agree.
* **132 cases are matcher artifacts.** 97 come from `getOptionValues`
  overloads whose inner call takes an `Option` in Java but a `String` in
  Python. 35 come from repeated `hasLongOption` calls that we did not resolve.

**Findings.**
* Value normalization is essential. With raw equality, 99% of cases report a
  bogus divergence.
* Lifting one-sided helpers and normalizing names are what make matching
  possible at all: without them, only about a quarter of calls are paired.
* Values passed in and out of calls match reliably. Object state is the hard
  part: comparing receiver fields adds most of the remaining noise on CLI.
* Matching needs translations that keep Java's method structure. Before
  overload collapsing (rule 6), the matcher paired only **5%** of Codec's Java
  calls, because that translation reorganized `Hex` into differently named
  helpers. Rule 6 raised this to 85%, but only 49% of the Python calls have a
  Java counterpart.

## RQ3. Does the first divergence point at the faulty function?

Only development tests are used, as a developer would have. Top-1 is the
fraction of bugs where the technique's first-ranked function is the faulty one
(ties broken at random). The techniques compared:

* **State:** our localizer.
* **State (I/O only):** the same localizer, without receiver-object fields.
* **Stack trace:** the function where an exception that reached the test was
  raised, or the test's entry method when nothing crashed.
* **Test entry:** the public method the failing test called.
* **Ochiai:** spectrum-based fault localization over function coverage of
  passing and failing tests.
* **Random:** a uniformly random pick among functions run by failing tests.

| Bug set | n | State | State (I/O only) | Stack trace | Test entry | Ochiai | Random |
|---|---:|---:|---:|---:|---:|---:|---:|
| All injected (development) | 71 | **0.68** | 0.61 | 0.52 | 0.23 | 0.50 | 0.17 |
| Validator | 25 | 0.72 | 0.72 | **0.76** | 0.28 | 0.53 | 0.18 |
| Codec | 20 | 0.55 | 0.55 | **0.65** | 0.45 | 0.58 | 0.35 |
| CLI (stateful) | 26 | **0.73** | 0.54 | 0.19 | 0.00 | 0.41 | 0.03 |
| **CLI held-out (frozen matcher)** | 15 | **0.67** | 0.67 | 0.47 | 0.07 | 0.30 | 0.03 |
| CLI natural bugs (approx. ground truth) | 5 | 0.80 | 0.80 | 0.20 | 0.60 | 0.80 | 0.07 |

Top-3 on all injected bugs: State 0.79, Ochiai **0.82**, Stack 0.61, Random 0.41.
State is sharpest at rank 1. Ochiai catches up once three guesses are allowed.

**Paired comparison on the 71 injected bugs** (bugs where exactly one technique
is right at top-1, with an exact McNemar test):

* **State vs. stack trace:** state alone is right on 18, stack alone on 7, p = 0.043.
* **State vs. test entry:** 35 vs. 3, p < 10⁻⁷.
* **State vs. Ochiai:** 20 vs. 11, p = 0.15. This difference is **not
  significant**.
* **State vs. state without object fields:** 5 vs. 0, p = 0.06. All 5 are CLI
  bugs whose only symptom is wrong object state.

## RQ4. When does state comparison help, and when does it not?

Injected bugs, top-1 accuracy, split by symptom and by how deep the faulty
function sits below the test's entry call (`results/summary.json`, `rq4_slices`):

| Slice | n | State | Stack trace | Ochiai |
|---|---:|---:|---:|---:|
| Silent: no failing test raises an unexpected exception | 16 | **0.75** | 0.25 | 0.41 |
| Mixed | 17 | **0.65** | 0.41 | 0.29 |
| Every failing test crashes | 38 | 0.66 | **0.68** | 0.64 |
| Fault at depth ≤ 1 (entry or its direct callee) | 29 | **0.72** | 0.62 | 0.60 |
| Fault at depth 2 | 22 | **0.82** | 0.55 | 0.44 |
| Fault at depth ≥ 3 | 20 | **0.45** | 0.35 | 0.42 |

* **Where state comparison helps most:** silent bugs, which produce a wrong
  value rather than a crash, and stateful code. A stack trace has nothing to
  point at in the first case. In the second, the wrong value is created in
  one call and noticed several calls later.
* **Where it does not help:**
  * When the program crashes, a stack trace already points to the right place
    about as often.
  * When the faulty code has no Java counterpart (the test adapter, or a
    reorganized helper as in Codec), method-level matching cannot reach it.
  * Very deep faults are hard for every technique.

### A worked example (held-out bug `mut-nat-c92643d270-006-NEG`)

The injected change inverts a condition in `OptionGroup.setSelected`:

```
-        if self.selected is not None and self.selected != option.getKey():
+        if not (self.selected is not None and self.selected != option.getKey()):
```

**What the test reports.** Test `cli-v4-visible-legacy-38` runs 14 API steps.
Step 12 raised `AlreadySelectedException` instead of returning normally.
Nothing says which of the many methods behind those 14 steps is wrong.

**What the state comparison reports:**

```
divergent call: OptionGroup.setSelected   [Java method: OptionGroup.setSelected]
  arguments: (Option{option='j', longOption='json', ...}) - same values in Java and Python
  Java result:   <void>
  Python result: raises AlreadySelectedException
  after the call, field selected: Java 'j' vs Python null
  calls it makes that agree with Java: Option.getKey
verdict: inputs agree, and every call it makes agrees with Java, so the
difference arises inside OptionGroup.setSelected.
```

## Follow-up: state comparison as an acceptance gate (`gate_study.py`)

**The idea.** Accept a candidate only if, on the development tests, it introduces
no state divergence from Java that the code it replaces did not already have.

**Part A: bugs the tests cannot see.** We took 76 injected mutants that pass
**every** development and held-out test. The gate flags **15 of 76 (20%)**:

| Subject | Mutants flagged |
|---|---:|
| CLI | 13 of 55 |
| Validator | 2 of 10 |
| Codec | 0 of 11 |

Every flag is a real internal behaviour change. A matched call computes a
different value than Java, at a place where the unmutated translation agreed.
Some examples:

* Changed `isLongOption` / `isShortOption` results that the parser later
  compensates for.
* Wrong `MissingOptionException` / `AmbiguousOptionException` messages. The
  tests do not compare messages.
* Validator mutants that pass wrong arguments to `weighted_value` / `to_int`,
  while the final check digit happens to stay the same.

The 61 unflagged mutants are either equivalent changes or changes in code with
no Java counterpart.

**Part B: correct code wrongly rejected.** We replaced one correct translation
with another correct translation, which is a legitimate rewrite. The gate
rejects **188 of 216 swaps (87%)**:

* CLI: 186 of 210 swaps.
* Validator: 2 of 6 swaps.

Each correct CLI translation has its own internal quirks and matcher artifacts,
so a different correct implementation almost always shows *some* new
divergence.

**Conclusion.** State comparison exposes real behaviour changes that a full
test suite misses (20% of test-passing mutants). As a **hard** acceptance gate
it would be harmful, because it would reject most correct whole-module
rewrites. It is better used as a warning, or as extra repair feedback. A
narrower gate might still be workable: one that only checks the methods a
repair changed. That has not been tested.

## RQ1. Does state feedback improve LLM repair?

**Setup** (`rq1_repair.py`). Each bug was repaired once under five kinds of
feedback. Every arm used the same model, starting code, instructions and Java
source:

| Arm | Feedback given to the model |
|---|---|
| `pass_fail` | which development tests fail, with their inputs |
| `output` | input, Java's expected result, Python's actual result, traceback (the project's current approach) |
| `state` | `output` plus the first state divergence (RQ3) |
| `py_trace` | `output` plus the Python call trace only. This is the LDB-style control: internal values, but no Java comparison. |
| `raw_pair` | `output` plus Java and Python call traces side by side, unaligned. The model has to match them itself. |

* **Success** means the repaired module passes every development **and**
  held-out case. Held-out cases never appear in a prompt.
* **Prompt size:** the `state` prompts are smaller on average than both trace
  controls (Validator 11.9k characters vs. 12.6k and 13.7k; CLI 96.9k vs.
  100.7k and 100.9k). A gain for `state` cannot come from extra context.
* **Models:** all calls went through Gemini's free tier, which limits most
  models to about 20 requests per day.
  * 74 bugs used `gemini-3.5-flash-lite`.
  * 3 bugs used `gemini-3-flash-preview`, until its daily quota ran out.
  * `gemini-4-hydrogen` returned only "high demand" (HTTP 503) errors and
    produced nothing.
  * All five arms of a bug always use the same model, so every comparison
    is paired.
* **Coverage:** 387 of 390 calls completed. One Validator bug
  (`mut-commons_validator_luhn-002-NEG`) has only 2 of 5 arms, because it was
  started on `gemini-3-flash-preview`. It is excluded from the analysis.

**Results: bugs fully repaired, out of 77 with all five arms**

| Bug set | n | pass_fail | output | **state** | py_trace | raw_pair |
|---|---:|---:|---:|---:|---:|---:|
| All | 77 | 35 (45%) | 52 (68%) | **59 (77%)** | 53 (69%) | 58 (75%) |
| Validator | 25 | 11 | 18 | **21** | 17 | 20 |
| Codec | 22 | 0 | 7 | 10 | 9 | **12** |
| CLI | 30 | 24 | 27 | **28** | 27 | 26 |
| Injected bugs | 70 | 35 | 48 | 56 | 50 | **57** |
| Natural bugs | 7 | 0 | **4** | 3 | 3 | 1 |

**Paired comparisons.** The counts are bugs where only one of the two arms
fully repaired the bug. The p-values come from an exact McNemar test.

| Comparison | Only the first arm repaired it | Only the second arm repaired it | p |
|---|---:|---:|---:|
| state vs pass_fail | 26 | 2 | < 0.0001 |
| state vs output | 12 | 5 | 0.14 |
| state vs py_trace | 10 | 4 | 0.18 |
| state vs raw_pair | 9 | 8 | 1.00 |
| raw_pair vs output | 11 | 5 | 0.21 |
| py_trace vs output | 7 | 6 | 1.00 |

**What RQ1 shows.**
* **State feedback repaired more bugs than the current output feedback, but
  the difference is not significant.** It repaired 59 bugs vs. 52 (77% vs.
  68%), with p = 0.14. An interim look at 51 bugs had suggested a borderline
  effect (p = 0.06). It weakened as more bugs completed.
* **Java values seem to matter more than Python values alone.** The two arms
  that show Java's intermediate values (`state` 59, `raw_pair` 58) did better
  than the Python-only trace (53). The Python-only trace did no better than
  plain output feedback (53 vs. 52). None of these differences is significant.
* **Our alignment adds nothing over giving the model both raw traces.**
  `state` and `raw_pair` are tied (9 vs. 8 discordant bugs). In this setup,
  the model matches the two traces itself about as well as our localizer
  does. Our feedback does this with a shorter prompt.
* **Feedback only matters where the bugs are hard.** On CLI, every arm except
  `pass_fail` is near the ceiling (26–28 of 30). Most of the differences come
  from Codec and Validator.
* **Natural bugs show no benefit, on very few cases.** On the 7 natural bugs,
  state feedback repaired 3 vs. 4 for output feedback.
* **No sign that state feedback encourages overfitting.** Only one repair in
  any arm passed the development tests but failed held-out ones.

**Limits of RQ1.**
* It used mostly one small model (`gemini-3.5-flash-lite`), with one repair
  attempt per bug and arm and no repeated samples.
* A stronger model, or several repair rounds, could change the picture.
* Injected bugs dominate the sample.

## End-to-end integration into the framework (Dec 1, 2026)

**What changed in `migration_lab`.** Everything is opt-in; the default behavior is
unchanged, and all 145 existing unit tests pass.

* `controller.py`
  * New `feedback_mode="state"`. Repair prompts get the first cross-language
    state divergence for up to 3 failing development tests, in addition to the
    usual expected/actual feedback.
  * New `semantic_guidance` option.
  * Advisory `state_warnings` are recorded after selection is frozen. They never
    affect selection.
* `translator.py`
  * The structure-preserving rule and `knowledge/java_python_state_gaps.md`
    (RQ2) are added when `semantic_guidance` is on.
  * Validator and Codec use their own pilot prompts inside the controller.
* `state_feedback.py` (new): connects the controller to the `state_study`
  tracers and localizer. Only development cases are traced.
* `evaluation.py`: exact scoring for Validator and Codec, so all four projects
  run through one controller.

**Setup.** `scripts/run_state_end_to_end.py`, results in `runs/state-e2e/`.

* **Cases:** 100 in total, 25 per project (13 development and 12 held-out),
  sampled with a fixed seed from each project's frozen suite.
* **Model:** free-tier `gemini-3.5-flash-lite` with low thinking.
* **Runs:** 3 trials per project, up to 2 repairs, and the framework's own
  no-regression acceptance rule.
* **Scoring:** each run is checked in CPython and GraalPy, so it has 50 checks.
* **Arms:**
  * `baseline`: the current framework.
  * `state_repair`: the *same first translation* as baseline, with state
    feedback in repairs.
  * `integrated`: translation prompt with the RQ2 guidance, plus state
    feedback.

**Checks passed per run, first translation → final selection (out of 50).**
"FULL" means every development and held-out check passed.

| Project | Trial | baseline | state_repair | integrated |
|---|---|---|---|---|
| Validator | 1 | 44→44 | 44→44 | 44→**46** |
| | 2 | 44→44 | 44→44 | 44→**46** |
| | 3 | 44→44 | 44→44 | 44→44 |
| Codec | 1 | 48→50 FULL | 48→50 FULL | 48→50 FULL |
| | 2 | 48→48 | 48→48 | 48→**50 FULL** |
| | 3 | 48→50 FULL | 48→50 FULL | 48→50 FULL |
| CLI | 1 | 38→38 | 38→**46** | 0→2 (first translation blocked by the dependency policy) |
| | 2 | 36→42 | 36→42 | 4→**46** |
| | 3 | 44→44 (lost a repair to an HTTP 503) | 44→46 | 38→38 |
| CSV | 1 | 0→14 | 0→**18** | 0→16 |
| | 2 | 0→10 | 0→12 | 0→**36** |
| | 3 | 2→18 (lost a repair to an HTTP 503) | 2→18 | 0→0 (lost a repair to an HTTP 503) |

**Totals over 12 runs (600 checks per arm).**

| Arm | Fully correct runs | Checks passed: first → final | Tokens (input / output) |
|---|---:|---|---|
| baseline | 2/12 | 396 → **446** (74.3%) | 543k / 47k |
| state_repair | 2/12 | 396 → **462** (77.0%) | 671k / 61k (includes the shared first translation) |
| integrated | **3/12** | 318 → **424** (70.7%) | 666k / 77k |

Token cost of state feedback: repairs averaged 21.8k input tokens with state
feedback vs. 18.5k without (+18% per repair). `state_repair` also made 22
repair calls vs. 19 for the baseline, which lost repairs to provider errors.

**What the end-to-end run shows.**

* **State feedback during repair never hurt, and helped in 4 of 12 runs.**
  Starting from the same first translation, `state_repair` finished at or above
  `baseline` in every run. Overall it reached 462 checks vs. 446. It costs about
  18% more input tokens per repair, because the divergence text is added to the
  prompt.
  * The gains came from CLI (+8 and +2) and CSV (+4 and +2).
  * One CLI gain (+2) is confounded, because the baseline run lost a repair to
    a provider error.
  * The number of fully correct runs did not change (2/12 each).
* **The integrated arm is mixed.**
  * It helped: the only extra fully correct translation (Codec), the best
    Validator results (46 vs. 44 twice), and the best single CSV run (36 vs. 10).
  * It hurt on CLI. One first translation used dynamic loading, so the
    framework's dependency policy blocked it and it scored 0. Another started
    at 4/50. With a small model, the longer translation prompt made CLI's first
    translation worse.
  * Overall it is the lowest by checks passed (424) and the highest by fully
    correct runs (3/12).
* **The model is the main limit.** Validator stays at 44/50 in nearly every
  run, because the same Unicode cases fail. CSV never gets far with this
  free-tier model.

**What can be claimed.** On this small end-to-end test, adding state feedback
to the existing repair loop gave a small, consistent improvement: never worse,
better in 4 of 12 runs, and 446 → 462 of 600 checks. Adding the RQ2 translation
guidance raised full successes from 2 to 3 but made CLI's first translations
worse.

The samples are too small for significance tests: 3 trials per project, one
small model, and a few provider errors. These are pilot-scale results, not
proof.

## Threats to validity

* **Synthetic bugs.** Injected bugs are single-site mutants. Natural bugs
  number only 5 with ground truth, and that ground truth (functions changed by
  a later repair) is approximate.
* **Analysis by an AI assistant.** The matching rules, the bug screening, and
  the classification of residual divergences were done by the AI assistant
  (Claude) in this session, not by human labelling. The rules and what they
  were tuned on are listed above.
* **Rule 6 was not blind.** It was added after looking at CLI development
  bugs. The held-out CLI set is the cleaner estimate (top-1 0.67 vs. 0.30 for
  Ochiai and 0.47 for stack traces).
* **CPython only.** Traces come from CPython only. The GraalPy runtime is not
  traced.
* **Small samples.** Per-subject samples are small. Only the pooled
  comparisons have meaningful p-values, and the Ochiai comparison is not
  significant.
