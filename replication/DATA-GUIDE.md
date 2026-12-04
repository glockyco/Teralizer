# Data guide

How to read the four published corpora and the result CSV files. The databases show
every table and column with its type, see the [README](../README.md) for how to browse
them, and `src/main/resources/db/create-tables.sql` is the schema of the current
pipeline. This guide adds what a schema does not show: what one row is, and where the
data holds something else than a name suggests.

## Corpora

| Corpus | Project rows | Generalization variants |
| --- | --- | --- |
| controlled | 13 | BASELINE, NAIVE and IMPROVED with 10, 50 and 200 tries |
| real-world | 1,161 | IMPROVED_200_TRIES |
| jarvis-benchmark | 12 | IMPROVED_100_TRIES |
| jarvis-scenarios | 2 | IMPROVED with 100, 200 and 1,000 tries |

The corpora were collected with different versions of the pipeline, all older than
the code in this release. `project.tool_git_version` names the Teralizer commit that
processed a project.

What the corpora have differs:

- controlled lacks the tables `assertion_semantics`, `build_environment_observation`,
  `generalization_lifecycle`, `generation_clause`, `generation_parameter`,
  `jpf_extraction_summary` and `task_diagnostic`. It also lacks the `assertion` columns
  `output_spec_class`, `generalization_recipe`, `concretization_events`,
  `concretized_methods` and `post_concretization_divergence_risk`, the `filter_result`
  columns `reason_code`, `depends_on` and `detail_json`, and
  `project.use_test_reduction`.
- Only real-world has `assertion.output_is_literal` and
  `generalization.widening_refusal_code`.
- Only controlled has `teralizer_corpus_metadata`, the views, and rows in
  `evosuite_report` and `evosuite_runtime`.
- `jqwik_execution_run`, `jqwik_property_execution` and `mut_resolution_observation`
  are empty in controlled. `pit_mutation_report` and `pit_coverage_report` are empty in
  jarvis-benchmark.

## What holds in all four corpora

- Every column that ends in `_id` is a foreign key to the table it names, except
  `jqwik_execution_run.execution_id`, which is a UUID.
- `runtime` columns are in seconds.
- Columns named `*_absolute_path` and `*_relative_path` hold paths in Spoon's source
  model, not file paths. All other paths are relative to the directory the pipeline ran
  in. Of the files they name, the release holds the test sources, in the projects
  archives, and for the two JARVIS corpora the value logs of the properties that
  passed (`jqwik_property_execution.selected_value_log_path`), in core. JUnit reports,
  JPF specifications and generated tests are not part of the release.
- In `test`, `assertion` and `generalization`, `is_included` is false exactly when
  `exclusion_info` is set. `exclusion_info` is free text in three forms: `Excluded by
  <Task>{...}.`, sometimes followed by the task's messages, `Excluded by <STAGE>:
  <CODE>`, or a bare code such as `ORACLE_NOT_WIDENABLE`. It often names only the task.
  The reason of a filter is in `filter_result`.
- `step` is the position of `stage` in the pipeline version that wrote the row, and the
  same stage has different steps in different corpora. Compare corpora by `stage`.
  `select distinct step, stage from task order by step` lists the pipeline of a corpus.

## Suites

Stage names end in the suite they belong to. As in the paper, ORIGINAL is the
project's test suite before any processing, and INITIAL is what remains of it after
test and assertion analysis, tested method identification and specification
extraction. GENERALIZED is the suite of one variant. In `junit_test_report`,
`jacoco_coverage_report`, `pit_mutation_report` and `pit_coverage_report`, only the
rows of a GENERALIZED stage have a `variant`. The JUnit rows of a generalized suite
hold original tests and generalized tests.

JaCoCo and PIT rows of the ORIGINAL suite exist only in controlled.

## Tables

`project`: one row per processed project. In controlled, each EvoSuite configuration
has two rows with the same `root_path`: one that generated the tests
(`use_test_generation`) and owns the EvoSuite rows, and one that generalized them.
`type` is MAVEN, or UNKNOWN for 329 real-world projects, all of which failed at setup
and have no `tool_git_version`. `runtime` is null for 1,003 of the 1,161 real-world
projects, nearly all of which failed at a project-level stage.

`test`: one row per project and qualified test method, not per invocation.
`line_count` counts the lines of the method as Spoon prints it, not the lines in the
source file. For a class without a package, `test_package_name` holds the class name.

`assertion`: one row per assertion call found in a test. Where
`mut_resolution_observation.status` is NONE, no call was chosen as method under test
and all `tested_*` columns are null. The columns about the method's declaration, such
as `tested_class_qualified_name`, are set only where the status is RESOLVED. An
`input_specification_path` does not mean that extraction succeeded: 13,964 real-world
assertions have one, and 5,375 have `input_model_statistics`.

`generalization`: one row per assertion and variant for which generalization was
attempted. `file_path` is always set, but a file was written only if `line_count`, the
lines of the generated file, is above zero. The constraint counts are set for IMPROVED
variants with a file and null otherwise. In real-world, `widening_refusal_code` is set
exactly when `exclusion_info` is `ORACLE_NOT_WIDENABLE`.

`generalization_lifecycle`: one row per generalization with a file.
`generated_project_compiled` and `generated_tests_executed` are set per project and
variant, so they are also true for a generated test that did not compile.
`generated_pit_collected` is also true in jarvis-benchmark, which has no PIT rows.
`final_failure_stage` is the first stage whose flag is false.

`filter_result`: one decision of one filter on one test, assertion or generalization.
Exactly one of the three ids is set. A REJECT excludes its subject, a DEFER does not by
itself, and excluded subjects also have ACCEPT rows from the filters that passed them.
Rows of `GeneratedTestValidator` record code that did not compile: an instrumented
wrapper (`assertion_id`) or a generated test (`generalization_id`).

`task`: one row per stage, variant and subject, which is a project, a test, an
assertion or a generalization. `info` is null for most successful tasks. One real-world
task has a negative `runtime`, and one controlled task is still `IN_PROGRESS`.

`task_diagnostic`: at most one classified failure per failed task, and not every
failed task has one. The `first_error_*` columns are always null.

`junit_test_report`: one row per test case of a JUnit XML report. `test_case_name`
is the name in the report and can differ from `test_method_name`, as in
`testBinomialCoefficientIllegalArguments(int, int)[1]` for an invocation of a
parameterized test. A row has a `test_id` or a `generalization_id`, except 34,062 rows
of generalized suites in controlled, which have neither. A skipped case has the
`failure_type` `skipped`.

`jacoco_coverage_report`: the rows of JaCoCo's CSV report per project, stage and
variant. A class name can occur more than once.

`pit_mutation_report`: one row per mutant, project, stage and variant. `is_detected`
is true for the statuses KILLED, TIMED_OUT, MEMORY_ERROR, RUN_ERROR and NON_VIABLE, and
false for SURVIVED and NO_COVERAGE. Only KILLED mutants have a killing test, which is
either `killing_test_id` or `killing_generalization_id`. In real-world, 515 killed
mutants have neither. `mutator` is PIT's qualified name, such as
`...mutators.RemoveConditionalMutator_EQUAL_ELSE`.

`pit_coverage_report`: one row per covered code block and covering test from PIT. The
test is a `test_id` or a `generalization_id`, and 2,390 real-world rows have neither.

`evosuite_report`, `evosuite_runtime`: EvoSuite's statistics rows and its logged phase
times, by target class. `coverage` is EvoSuite's own value and differs from
`covered_goals / total_goals` in most rows. `evosuite_runtime.step` is the position of
the phase in the class's log, not a pipeline step.

`assertion_semantics`, `mut_resolution_observation`: one row per assertion.
`confidence_tier` is independent of `status`: a CHARACTERIZATION_ONLY row can be
T1_PROVEN. `oracle_agreement` is always null.

`jpf_extraction_summary`: rows per project, with a null `test_id`, and per test, at
most one each. The three `assertions_with_*_spec` columns hold the same number in
every row. On a project row it is the number of assertions with an
`output_spec_class`, so it says nothing about input specifications, and
`assertions_scheduled` is one higher than the number of assertions with an
EXECUTE_JPF task.

`build_environment_observation`: one or more rows per project and build stage. The
`compiler_*` columns hold text as written in the build file, including unresolved
properties such as `${java.version}`.

`generation_parameter`, `generation_clause`: the input plan of a generalization with a
file, its parameters and the clauses of its path condition. The clauses with `consumed`
are the ones `generalization.used_constraint_count` counts.

`jqwik_execution_run`: one row per project and variant. `task_id` is always null.

`jqwik_property_execution`: one row per generalization whose report was collected.
`diagnostic_kind` FULL is a successful run, ASSERTION_FAILED a failed one.
LIMITED_TOO_MANY_FILTER_MISSES has the `raw_status` FAILED and the `final_status`
SUCCESSFUL. FILTER_EXHAUSTED_SEED_ONLY failed after at most one distinct input.

## Views

Only controlled has views, 31 materialized and 5 plain.
`src/main/resources/db/create-views.sql` defines them.

## Result CSV files

`./artifact reproduce-results` writes one CSV file per report table to
`output/build/<report>/`, and `analysis/output/original/data/` holds the reference
copies. `analysis/output/original/tables/` holds each table under the same name as
LaTeX.

Times are in seconds, except in columns named `*_ms` and `hours`. Ratios come in two
scales:

- Percentages from 0 to 100: `tab-detections-per-mutator.csv` (`percent`, the variant
  columns and `detected_diff_*`, the latter in percentage points),
  `tab-mutation-score-improvements.csv`, the `*_used_constraint_pct` columns of
  `tab-mutation-detection-comparison.csv`, the `*_delta_pct` columns of
  `tab-tests-per-project.csv`, `tab-lines-per-project.csv` and
  `tab-runtime-per-project.csv`, and `detection_rate` in the two `tab-pareto-*.csv`
  files.
- Fractions from 0 to 1: every other column named `*_pct`, `*_share`, `share`, `of_*`
  or `covered_mutation_score`.
