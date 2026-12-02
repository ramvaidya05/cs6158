# Java-to-Python translation results against AlphaTrans

On the same held-out JUnit cases, our ordinary repair workflow passed more cases than the released AlphaTrans translations on three of four Apache Commons slices. It tied on CLI. Codec had the largest gain, from **56/72 to 72/72** held-out cases, an increase of **22.2 percentage points**. These scores compare the released outputs with our fresh translations. The workflows used different models during generation, so the comparison alone cannot estimate the effect of the repair architecture.

This report records the completed common-JUnit comparison proposed in the [earlier AlphaTrans baseline report](ALPHATRANS_BASELINE_RESULTS.md).

## What we compared

We pinned the Java source to [AlphaTrans revision `c1cabf9`](https://github.com/Intelligent-CAT-Lab/AlphaTrans/tree/c1cabf93d41a153de207d6b098e1da7bbd79abab). For CLI, CSV and Validator we used the released partial Python translations. For Codec we assembled the published Hex and exception fragments from AlphaTrans's `gpt-4o-2024-11-20` run. The bridge supplies imports and converts arguments and return values. The released method bodies were evaluated as supplied, with no new GPT-4o requests. [AlphaTrans release archive](https://zenodo.org/records/15204625)

Our workflow generated one initial Python candidate per slice. One-shot scored that candidate directly. Ordinary retry allowed up to two revisions based on development JUnit failures. A revision had to pass at least one additional development case and preserve every previous pass. Memory retry applied the same rule and could also include the previous attempt's results in the second repair prompt.

For the expanded four-project study, we froze **120 distinct input-and-method pairs per project**, split into **48 development** and **72 held-out** cases. The original Java implementation produced each expected result and reproduced it on a second run. The same JUnit assertions scored every Python candidate in an isolated GraalPy container. A deliberately broken candidate failed all 480 cases. Candidate selection used development results only.

| Slice | Java version | Behavior tested | Model served for our runs |
|---|---|---|---|
| Commons CLI | 1.5.0 | Quote stripping and leading-hyphen utilities | Gemini 3.6 Flash |
| Commons Validator | 1.7 | Luhn checksum calculation and validation, including Unicode digits | Gemini 3.5 Flash-Lite |
| Commons Codec | 1.16 | Hex encoding and decoding, array bounds, fullwidth digits and output-buffer mutation | Gemini 3.6 Flash |
| Commons CSV | 1.10.0 | Headerless CSVRecord access, bounds, record metadata and collection results | Gemini 3.5 Flash-Lite |

The Flash requests used the `gemini-3.5-flash` alias. The archived response metadata records `gemini-3.6-flash` for both CLI and Codec. [Google's model routing documentation](https://aistudio.google.com/docs/models/gemini-3.5-flash)

## Held-out accuracy and improvement

Accuracy is the number of held-out cases passed divided by 72. The percentage-point gain subtracts the AlphaTrans pass rate from our pass rate. Relative improvement divides the number of additional passes by the number AlphaTrans passed.

| Project | Released AlphaTrans | Our ordinary retry | Gain in percentage points | Relative improvement |
|---|---:|---:|---:|---:|
| Commons CLI | 72/72 (100.0%) | 72/72 (100.0%) | 0.0 | 0.0% |
| Commons Validator | 65/72 (90.3%) | 71/72 (98.6%) | +8.3 | +9.2% |
| Commons Codec | 56/72 (77.8%) | 72/72 (100.0%) | +22.2 | +28.6% |
| Commons CSV | 66/72 (91.7%) | 72/72 (100.0%) | +8.3 | +9.1% |

### All 120 development and held-out cases

| Project | Released AlphaTrans | Our one-shot | Our ordinary retry | Our memory retry |
|---|---:|---:|---:|---:|
| Commons CLI | 120/120 (100.0%) | 120/120 (100.0%) | 120/120 (100.0%) | 120/120 (100.0%) |
| Commons Validator | 106/120 (88.3%) | 106/120 (88.3%) | 118/120 (98.3%) | 118/120 (98.3%) |
| Commons Codec | 96/120 (80.0%) | 0/120 operational passes, syntax error | 120/120 (100.0%) | Unscored, provider quota |
| Commons CSV | 108/120 (90.0%) | 117/120 (97.5%) | 120/120 (100.0%) | 120/120 (100.0%) |

- **CLI:** The initial translation passed every test, so neither repair arm made a request.
- **Validator:** Both repair arms fixed invalid handling of non-decimal digits. Both still missed one supplementary Unicode digit case in each split. The memory arm used earlier feedback and reached the same final accuracy as ordinary retry.
- **Codec:** The first repair made the module runnable. The second fixed negative offsets and fullwidth digits. The 16 additional held-out passes came from two related failure families. The memory request was rejected by the provider.
- **CSV:** The initial candidate already fixed the released translation's headerless map behavior. One repair fixed the remaining negative-index failures. Both variants finished before the memory arm could use earlier feedback.

## Results on upstream JUnit tests

The first pilot used **12 unmodified upstream JUnit methods** across the four releases. Native Java, released AlphaTrans Python, and all three of our arms passed all 12. Each initial translation already passed the available development methods, so the repair variants reused it. The CSV result covered only the exception-rethrow utility.

A second Codec pilot widened the upstream selection to **18 methods**, with eight development and ten held out. Released AlphaTrans passed **17/18 (94.4%)** and our ordinary retry passed **18/18 (100%)**. Both passed **10/10 held-out**. The additional pass came from the development test for negative offsets that supplied repair feedback.

We also reproduced the arithmetic in the paper's published metrics by running AlphaTrans's reporter over its archived DeepSeek-Coder and GPT-4o records. The paper measures repository-level application fragments and translated tests. Our tables measure native Java JUnit assertions over selected API slices. The denominators differ. [AlphaTrans paper, Tables 2 and 5](https://arxiv.org/html/2410.24117v5#S7)

## What we can conclude about architecture

AlphaTrans already retries. It translates fragments in dependency order and uses validation failures to reprompt implicated fragments. Our workflow gives the model a complete slice candidate and allows it to revise the module, then checks every development case before replacing the previous candidate. The paired one-shot and retry runs show that our loop repaired specific failures on the same starting code. The comparison with the released AlphaTrans artifacts also reflects model choice and which failures were available during repair. Each library had only one fresh scored starting candidate in the expanded study. The cases measure behavior within slices and often share a single implementation path. [AlphaTrans paper, §6](https://arxiv.org/html/2410.24117v5#S6)

We prepared a same-model Codec pilot using AlphaTrans's fragment schemas, prompt builder, and syntax validator. It reuses our shared JUnit suite and ranks repair targets using static reachability. This is a slice-level adaptation of AlphaTrans. Local recomposition of the released fragments reproduced all 120 test outcomes. Live attempts produced no translation. The first returned HTTP 401. After a key update, two attempts returned HTTP 429, with the final response identifying the project's daily free-tier generation limit for Gemini 3.6 Flash.

## Run identifiers

These identifiers refer to local experiment archives. The public AlphaTrans artifact and paper are linked above.

| Run | Archive identifier |
|---|---|
| Original 12-method comparison | `20261201T025822Z-matched-alphatrans-live-93079a91` |
| Published metric recomputation | `20261201T030927Z-alphatrans-paper-metrics-e2764469` |
| Expanded 18-method Codec checkpoint evaluation | `20261201T031056Z-expanded-codec-checkpoint-evaluation-c17fc460` |
| Four-project JUnit corpus, CLI and Codec live results | `20261201T032820Z-shared-junit-corpus-35995d2b` |
| Four-project JUnit corpus, Validator and CSV live results | `20261201T033411Z-shared-junit-corpus-e026aac1` |
| Same-model Codec local qualification | `20261201T040056Z-alphatrans-gemini-codec-899ff7bc` |
| Same-model Codec provider-stop diagnostic | `20261201T040501Z-alphatrans-gemini-codec-011b231c` |
