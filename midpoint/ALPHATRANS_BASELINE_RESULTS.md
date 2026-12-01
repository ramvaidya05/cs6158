# AlphaTrans baseline results

## Published AlphaTrans baseline

Table 2 on page 13 reports repository-level metrics. In the order CLI, Codec, CSV and Validator, the percentages of application method fragments successfully validated with GraalVM are **70.70%, 38.38%, 38.72% and 30.50%**. The authors also report translated-test pass rates of **10.08%, 9.43%, 0% and 11.70%**, respectively. [AlphaTrans, Table 2](https://doi.org/10.1145/3729379)

## Common JUnit comparison

The four target versions are Commons Validator 1.7, Codec 1.16, CSV 1.10.0 and CLI 1.5.0. For each subject, pin the Java slice, its corresponding published AlphaTrans Python, and JUnit methods from that same AlphaTrans snapshot. Run the selected JUnit methods against the Java reference before scoring Python. Keep test setup, assertions, exception expectations and selected test IDs identical across all arms. Report the exact class and method coverage for every percentage.

Use the existing AlphaTrans Python. For the project arms, share a single initial Python translation of the same Java slice. Fork ordinary retry and retry with arm-local failure history from that checkpoint, with equal retry limits, visible tests and checkpoint selection. Freeze the selected candidates before running the common evaluation JUnits. Report passes, assertion failures, errors, skips and blocked tests separately. A test must exercise the target slice to enter the denominator.

The previously reported mixed-suite percentages have been withdrawn. The common-JUnit comparison is pending.
