# Developer handover for the CS 6158 Java-to-Python migration project

Prepared November 30, 2026 against main at `248c62d` after syncing with origin. Start with the [project summary](PROJECT_SUMMARY.md) for the original project goals and the [experiment history](midpoint/EXPERIMENT_RESULTS.md) for individual runs. The earlier [developer handoff](midpoint/DEVELOPER_HANDOFF.md) describes the midpoint prototype. The November 29 professor feedback and the proposed follow-up below are more recent than the project summary.

## What the team built

Gemini translates selected Java library APIs to Python. The team wrote the adapters, test scenarios, Java reference runner, Python runners, and repair controller. Running pinned Java code establishes the expected result for each input. The same generated Python runs in isolated containers under CPython and GraalPy 25.0.0. A Java process hosts the GraalPy interpreter. The original Java API and translated Python API execute separately. AlphaTrans additionally validates individual translated methods inside the surrounding Java application.

A development test can supply feedback for a retry. The controller accepts a revision when it gains a development pass and preserves previously passing cases in each runtime. It retains the best candidate and stops under the study's retry, progress, or resource limits. Holdout cases score the frozen selection. A full-suite pass means every development and holdout case passed in both runtimes. The unit of replication is an independently generated initial translation. Two runtimes checking the same candidate do not double the sample size.

### Follow one candidate through the code

1. Read the [CLI API contract](midpoint/benchmarks/commons_cli.json) and [scenario generator](midpoint/migration_lab/cli_task.py). A scenario can construct objects, call methods, and save results under names for later calls.
2. The [translator](midpoint/migration_lab/translator.py) assembles the initial or repair prompt. Feedback describes the current failure. Optional [retry memory](midpoint/migration_lab/retry_memory.py) records earlier attempts within that trial and condition.
3. The [Java CLI adapter](midpoint/java/src/main/java/lab/CliScenario.java) and [Python scenario runner](midpoint/migration_lab/scenarios.py) execute the same calls. They record typed values, mapped exceptions, and named object references. Reference names expose whether a call returned an earlier object. Private variables and source lines have no cross-language mapping in this implementation.
4. The [GraalPy host](midpoint/containers/GuestHarness.java) runs the guest driver. The [evaluator](midpoint/migration_lab/evaluation.py) compares results with Java. The [controller](midpoint/migration_lab/controller.py) selects candidates, and the [experiment driver](midpoint/migration_lab/experiments.py) orchestrates comparisons. Study-specific runners live under [scripts](midpoint/scripts).
5. Inspect a [selected CSV translation](midpoint/evidence/20261121T232749Z-csv-v2-main-d4aa60a3/trial-000/commons_csv/code_repair/final.py) alongside its [selection record](midpoint/evidence/20261121T232749Z-csv-v2-main-d4aa60a3/trial-000/commons_csv/code_repair/selection.json). Archived prompts, candidates, runtime outputs and checksums let a successor trace a claim back to a run.

## What the experiments established

- **Commons CLI 1.9.0.** The v3 scope covers 32 methods across five classes. All three main-study initials passed. In a separate cohort, one of three initials passed and both repair conditions reached three of three. Keeping retry history added no accuracy gain. In v4, an archived candidate passed all 28 older holdout scenarios but only five of 14 newer scenarios targeting nullable lookups. The compact guided prompt used 60.6% fewer input tokens, with prompt length and guidance changing together. [CLI v3](midpoint/CLI_V3_LIVE_OBSERVATIONS.md) · [CLI v4](midpoint/CLI_V4_CONTEXT_OBSERVATIONS.md)
- **Commons CSV 1.10.0.** The v2 study evaluated in-memory parsing and printing on 101 development and 59 held-out cases. Zero of three initials passed the full suite. Each reached full success after one revision in each repair condition. No environment fix was needed. In v1, retry history saved one call across three pairs with identical final test scores. [CSV v2](midpoint/CSV_V2_OBSERVATIONS.md) · [CSV v1](midpoint/CSV_LIVE_OBSERVATIONS.md)
- **Commons Codec 1.22.1.** The live Hex continuation reached 110/110 CPython and 108/110 GraalPy holdout cases. The later all-passing Unicode qualification included a developer-assisted fix. [Codec results and provenance](midpoint/CODEC_V2_OBSERVATIONS.md)
- **Commons Validator 1.9.0.** In three paired Luhn trials, ordinary repair passed zero full suites and runtime diagnostics plus Java digit guidance passed two. A separate pilot rejected a revision that improved CPython while breaking GraalPy. A later four-condition study stopped on truncated model output before completing a comparison. The individual contributions of diagnostics and digit guidance remain unknown. [Paired results](midpoint/PAIRED_DIAGNOSIS_OBSERVATIONS.md) · [Pilot](midpoint/VALIDATOR_OBSERVATIONS.md) · [Incomplete follow-up](midpoint/FACTORIAL_DIAGNOSIS_PROTOCOL.md)

## The unresolved research question

Professor Saikat Dutta's November 29 feedback asks for a clearer method, a contribution beyond ordinary execution feedback, an explanation of cross-language state matching, and baseline evaluations. The annotated report is available locally as `annotated-CS6158_Final_Report_.pdf`; it was untracked at handover. The narrower direction discussed with the team is **whether showing the first observable disagreement during a sequence of public API calls helps repair beyond ordinary failing-test feedback**. This is a proposed study.

Two archived examples explain the distinction:

- In a [planted parser-reuse fault](midpoint/evidence/20261117T222009Z-cli-semantic-qualification-3fda6c6b/parser_state_leak/summary.json), the second parse returns the earlier object. The next lookup exposes stale data, and the final observation agrees with Java. This demonstrates detection.
- In the [live feedback pilot](midpoint/evidence/20261117-semantic-v2-report/summary.json), one-shot passed 3/5 and both count-only and operation-level feedback finished at 4/5. One localized repair succeeded where count-only retries stalled. A different operation-level request was blocked by the shared budget. The aggregate result leaves the added value of localization unresolved.

## Suggested continuation

1. **Start offline with CLI.** Replay archived observations under final-value, intermediate-value, and object-identity checks. Count distinct natural candidates affected, the first differing call, and cases where the difference disappears by the final observation. Report planted faults separately. Treat early exceptions and missing results explicitly. This establishes whether the proposed signal occurs often enough to study.
2. **Test the repair hypothesis.** Give paired conditions the same initial candidate, model, ordinary failing assertion, call sequence, and repair budget. Add the first differing public observation in the experimental condition. Reserve equal capacity per condition before starting. Freeze fresh holdout call sequences before inference. Report paired successes, regressions, blocked requests, tokens, and how many initials actually needed repair.
3. **Evaluate an external baseline.** CSV is the closest release match. Our CSV and AlphaTrans both use 1.10.0, although AlphaTrans's cleaned source differs. CLI uses 1.9.0 here and 1.5.0 there. Verify both Java CSV snapshots agree on the scoped cases, adapt the automated AlphaTrans output to the same parse/print interface, then score both outputs on identical inputs. Count unsupported operations and record model and adapter differences. The 59 archived cases support retrospective comparison; use fresh cases after adapting against inspected examples. A head-to-head improvement has yet to be measured. [AlphaTrans snapshot](https://github.com/Intelligent-CAT-Lab/AlphaTrans/tree/c1cabf93d41a153de207d6b098e1da7bbd79abab) · [CSV contract](midpoint/benchmarks/commons_csv.json)
4. **Write around the comparison.** Pan et al.'s ordinary error-feedback prompt is a relevant baseline. PAST and TransAgent already study intermediate execution alignment. Explain what public-call observations add in the stateful library setting. See the [literature review](midpoint/LITERATURE_REVIEW.md) and [failure taxonomy](midpoint/FAILURE_TAXONOMY.md).

## Proposed experiment on intermediate state in Commons CLI

**Research question.** When an ordinary assertion already tells the model what failed, does identifying an earlier observable difference between Java and Python help it repair the translation on unseen call sequences? This is a proposed experiment. The earlier five-trial pilot compared operation feedback with pass counts.

**What counts as state.** Run the same numbered public calls in each language. After a call, record the returned value, mapped exception, or relationship to an object previously saved in that run. Compare observations at the same call number. Each language can use its own private fields and control flow. The first difference identifies where the behavior became visible to a caller.

**Worked example.** A scenario parses an option with a value and saves the result as `cmd`. It parses an empty argument list with the same parser and saves that result as `next`. In the archived planted fault, looking up the option on `next` returns the old value. Java returns null. The earlier difference is at the second parse itself. Java returned a fresh result and Python returned `cmd` again. A later observation agrees in both languages. This fixture demonstrates detection. Use natural model-generated failures to evaluate repair.

### Phase 1. Measure what the observations detect

Start with archived development traces. For the same completed scenarios, compare the designated final assertion, all public value observations, and observations that also include object identity. Record the first differing call, whether the final assertion passed, and how many distinct candidates each check exposed. Count early exceptions explicitly. Report planted faults separately. Use this offline phase to find out how often natural translations exhibit an earlier informative mismatch before budgeting live calls.

### Phase 2. Compare repair prompts

Use the same initial candidate and failing development scenario for each paired condition. Choose the failing assertion and scenario by a fixed rule before comparing prompts.

- **A. Ordinary feedback.** Supply the Java source, current Python code, test call sequence, failing assertion, expected and actual result, and available traceback.
- **B. Earlier value feedback.** Supply A plus the first earlier mismatch in a public value or exception, when one exists.
- **C. Object identity feedback.** Supply B plus the first earlier mismatch in whether a returned object was fresh or previously saved, when one exists.

In the worked example, if the ordinary assertion already reports the first wrong scalar value, A and B have identical information. C can still add the earlier object-identity difference. Record ties in information content. If the available budget supports only two conditions, prioritize A versus C and interpret the comparison as the effect of the combined additions.

Give each condition one repair call for the primary experiment. Hold the model version, source context, settings, development tests and acceptance rule fixed. Reserve equal call capacity in advance and alternate condition order. Use only failures detectable by the ordinary baseline for this paired repair question. Count intermediate-only detections in Phase 1. Keep an unchanged initial candidate as the one-shot reference.

**Scoring.** Freeze fresh held-out sequences before live inference, including parser reuse, option replacement, and lookups on previously saved objects. Select candidates using development results alone. The primary outcome is whether each selected translation passes all development and held-out checks in both runtimes. Report paired wins, losses and ties across initial translations, how many pairs actually received different feedback, per-runtime holdout scores, tokens and incomplete calls. A versus C measures the full feedback addition. B versus C isolates the contribution of object identity. Report the number of independent translations alongside percentages.

## Getting a checkout running

From the repository root, use Python 3.12+ for the local unit suite:

```sh
cd midpoint
python3.12 -m unittest discover -s tests -q
```

### Docker for running translations

Install JDK 21+ and Docker Desktop on macOS, or Docker Engine on Linux. Start Docker and run the following commands from `midpoint/`. The first command prints the server version when the daemon is reachable.

```sh
docker info --format '{{.ServerVersion}}'
python3.12 scripts/bootstrap.py
python3.12 scripts/build_containers.py
docker image inspect migration-lab-cpython:v1 migration-lab-graal:v1 --format '{{.RepoTags}}'
python3.12 -m migration_lab doctor
```

Bootstrap may download Maven and GraalPy dependencies. Read the [experiment guide](midpoint/EXPERIMENTS.md) before live runs, which use provider credentials and incur costs. Archived results under `midpoint/evidence/` can be inspected without credentials. Use new run directories for further work and preserve the archived candidates, test splits, prompts, and checksums. The project summary records 145 passing Python tests at its checkpoint. That count is historical.

### Gemini credentials for live translation

Create a Gemini API key in [Google AI Studio](https://aistudio.google.com/apikey). From `midpoint/`, run the project’s setup helper and paste the key at its hidden prompt.

```sh
python3.12 scripts/configure_key.py --provider gemini
```

The helper writes `GEMINI_API_KEY` to the Git-ignored file `midpoint/.env.gemini` with owner-only permissions. If your shell already exports `GEMINI_API_KEY` from a secret manager, the loader uses that value first and you can skip the helper. The host process uses the key to call Gemini. The Docker images run the generated Python. Building the images, running unit tests, and reading archived results require no Gemini key. For a live run, see the [Gemini backend instructions](midpoint/EXPERIMENTS.md#gemini-backend) for model selection and spending limits.
