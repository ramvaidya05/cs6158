# Input-token efficiency in Java-to-Python translation

## Finding

Compacting Java source reduced the **reported input tokens by 59.2% for Commons CSV and 65.1% for Validator Luhn** across the initial translation and three repair rounds. The selected compact Validator translation passed every development and holdout case. The full-source Validator translation matched its holdout score and missed three development cases. For CSV, the compact translation used substantially less input while passing two fewer holdout cases than full source. Automatically generated guidance used more reported input tokens and produced fewer holdout passes than compact source alone on both projects in this run.

## Experiment

The study used Gemini 3.1 Flash-Lite on two pinned Apache Commons API slices. Each library had three conditions.

- **Full source.** Gemini received the Java source with its comments and formatting, plus the API contract.
- **Compact source.** A local script removed comments, blank lines, and surrounding line whitespace while preserving Java literals. Gemini received the compact source and the same contract. The local preprocessing used zero model tokens.
- **Compact source with automatic guidance.** An additional Gemini call received the compact source and contract and generated a short checklist. The translation and repair calls reused that checklist. The measured cost includes generating and sending it.

Each condition generated one initial Python translation and ran three memory-guided repair rounds. Each repair received the current selected code, development failures, and a short history of earlier attempts. The controller accepted a revision when it increased total development passes without reducing either runtime’s development pass count. The team froze the selected candidates before scoring them, along with their one-shot baselines, on holdout.

The study reused project-authored or seeded cases and original Java outputs as the expected results. CSV used **112 development and 48 holdout cases**. Validator used **116 development and 50 holdout cases**, with both operations for a given input kept on the same side of the split. Upstream JUnit tests serve as separate checks of the Java build. [Study plan](evidence/20261201T192459Z-token-efficiency-569cf81a/plan.json)

## Results

The token counts include all four model rounds and the additional guidance call where applicable. For guided conditions, initial input includes both guidance generation and the first translation. Development and holdout scores agreed in CPython and GraalPy for all entries below.

| Library | Prompt | Initial input tokens | Reported input tokens across the run | Reported total tokens across the run | Development passes, initial → selected | Holdout passes, initial → selected |
|---|---|---:|---:|---:|---:|---:|
| CSV | Full source | 53,012 | 220,986 | 230,818 | 0 → 64 / 112 | 11 → 15 / 48 |
| CSV | Compact source | 19,895 | 90,150 | 99,738 | 46 → 59 / 112 | 13 → 13 / 48 |
| CSV | Compact with automatic guidance | 39,839 | 109,093 | 115,514 | 49 → 49 / 112 | 12 → 12 / 48 |
| Validator | Full source | 3,015 | ≥27,305 | ≥33,573 | 101 → 113 / 116 | 40 → 50 / 50 |
| Validator | Compact source | 1,077 | ≥9,537 | ≥13,600 | 113 → 116 / 116 | 50 → 50 / 50 |
| Validator | Compact with automatic guidance | 2,263 | 15,138 | 19,858 | 101 → 101 / 116 | 40 → 40 / 50 |

Gemini returned usage for all 26 successful requests. Three failed Validator full-source requests and one failed Validator compact-source request had unreported usage, so their run totals are lower bounds. The 65.1% figure compares reported input from completed calls. The exact reduction across all provider requests remains unknown. [Archived results and per-attempt usage](evidence/20261201T192459Z-token-efficiency-569cf81a/summary.json)

## What the results show

- **The main saving came from sending less Java on each call.** In the initial translation call alone, compaction reduced input from 53,012 to 19,895 tokens for CSV (**62.5%**) and from 3,015 to 1,077 for Validator (**64.3%**). Over the complete CSV run, compaction saved **130,836 input tokens** and **56.8% of total model tokens**. Prior code and feedback added tokens during repairs, but the shorter source continued to reduce the amount sent.
- **Accuracy was close on the evaluated suites, with different trade-offs by library.** Compact Validator passed **116/116** development and **50/50** holdout cases after its second repair. At that point it had used **9,602 total tokens**, before the third repair and its provider retry. Full-source Validator reached **50/50** holdout and **113/116** development after its third repair. CSV compact source passed **13/48** holdout cases, compared with **15/48** for full source. Both CSV translations still missed most holdout cases.
- **Automatic guidance added measurable overhead.** Drafting the checklist used **21,010 total tokens for CSV** and **1,456 for Validator**, before any translation. Across the full CSV run, the guided condition used **21.0% more input tokens** than compact source alone and passed **12/48** holdout cases compared with **13/48**. In Validator, the guided condition passed **40/50** holdout cases compared with **50/50** for compact source alone.
- **Additional development passes did not always carry over to holdout.** Compact CSV improved from **46/112 to 59/112** on development tests while its selected holdout score stayed at **13/48**. Its first repair reached **16/48** on holdout, which was measured after selection. Compact Validator added three development passes while retaining all 50 holdout passes.

Each condition started with one independently sampled translation. The experiment supports compact source as a lower-input option on these two slices. The accuracy comparisons are descriptive, and the study gives no evidence that automatic guidance improved held-out accuracy in this run. [Experiment runner](scripts/run_token_efficiency_study.py)
