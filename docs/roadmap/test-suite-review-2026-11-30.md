---
title: "Test suite size review (2026-11-30)"
---

# Test suite size review (2026-11-30)

The question for this review was how to cut the test suite by half, measured
in lines of code, what that costs, and whether to do it. I recommend against
a cut aimed at a line count. Of the 45,862 test lines, 19,467 (42%) are
generated copies of other tests, and the handwritten tests repeat little.
You can stop committing the generated copies and lose no assertion, which
leaves the suite at 57% of its current size. The remaining distance to 50%
is covered only by deleting the live API tests or tests that carry a
distinct check.

All numbers refer to commit `236c5c4`.

## How the lines are distributed

`wc -l` over the Python files in `packages/bibliofabric/tests` and `tests`
gives 45,862 lines in 351 files.

| Part | Files | Lines | Share |
|---|---|---|---|
| Generated sync twins of the `_async/` tests and conftests | 111 | 19,467 | 42.4% |
| Handwritten `_async/` tests and conftests | 111 | 19,609 | 42.7% |
| Handwritten tests outside `_async/`, one directory per client | 88 | 5,666 | 12.4% |
| Core standalone tests and the root `tests/` directory | 9 | 1,120 | 2.4% |
| Empty `__init__.py` files | 32 | 0 | 0% |

The suite has 3,336 test functions, 1,863 handwritten and 1,473 in the
generated twins. Pytest collects 3,785 items because 79 tests are
parametrized. `uv run pytest` passes 3,286 items in 48 seconds and deselects
499 live API tests. The sync twins take 19 of the 48 seconds. CI runs the
suite on Python 3.12, 3.13, and 3.14.

Blank lines, comments, and docstrings are 11,000 lines (24%). The files hold
8,007 `assert` statements, 4,502 of them handwritten. Handwritten source is
37,185 lines (19,066 in `_async/` and 18,119 in pure modules and models), so
the handwritten tests stand at 0.66 lines per line of source.

## Live API tests never run in CI

Fifteen handwritten `test_live_api.py` files hold 2,274 lines, two standalone
live tests for OpenAIRE hold 150 more, and the 15 sync twins hold 2,267.
Together they are 4,691 lines (10.2%) and 499 collected items (13.2%).
`pyproject.toml` sets `addopts = "-m 'not live_api'"`, so CI never runs
them. The only way they run is the manual command
`uv run pytest -m live_api`, and neither the live sweep procedure nor the
release procedure under `.agents/skills/` mentions it.

Two of them show what happens to tests that never run. The ROR test
`test_search_rejects_query_with_advanced_smoke`
(`packages/bibliofabric/tests/ror/_async/test_live_api.py:78`) expects the
message "cannot be combined", but the guard in
`packages/bibliofabric/src/bibliofabric/ror/_async/organizations.py:34`
raises "query and advanced are mutually exclusive", so the test fails on its
first run. The Semantic Scholar test `test_patent_outbound_citations_smoke`
(`packages/bibliofabric/tests/semanticscholar/_async/test_live_api.py:228`)
returns without an assertion when the API answers 404.

## The handwritten tests repeat little

Eight glm-5.3-flash subagents read all 1,863 handwritten tests together with
the source each one exercises. Each test received one of four verdicts.

| Verdict | Meaning | Tests | Lines |
|---|---|---|---|
| unique | asserts a behavior that no other test in its scope asserts | 1,692 | 16,914 |
| fold | takes the same code path and asserts the same kind of value as another test, with different literal data | 150 | 1,076 |
| subset | makes only assertions that one other test also makes | 15 | 86 |
| third-party | asserts behavior of pydantic or httpx | 6 | 30 |

A script that compares test bodies after normalizing string and number
literals finds 90 lines of exact duplicates, and 356 lines when identifiers
are ignored too. Those 356 lines are 2% of the handwritten lines. The two
measurements agree that 93% of the handwritten test lines carry a check no
other test carries.

A fold is a candidate for one parametrized test, because the two tests
differ only in literal data. The 1,076 lines are an upper bound.
`test_settings_api_key_is_sent`
(`packages/bibliofabric/tests/semanticscholar/_async/test_client.py:26`) is a
true fold of `test_api_key_header_present_when_set`
(`packages/bibliofabric/tests/semanticscholar/_async/test_request_shape.py:168`).
Both build the client with an API key and assert the `x-api-key` header. The
pair `test_get_author_unwraps_a_site_url` and
`test_get_paper_unwraps_a_site_url` was flagged as well, but they call
`authors.get` and `papers.get`, two call sites of one helper, so a merged
test still needs both cases. A handwritten test function averages 13 lines
with its `def` line and two blank separators, and a row of a parametrize
table costs one to three lines after ruff wraps it. Folding every group
should save about 400 lines, and it turns failure names such as
`test_get_paper_by_doi_id_form` into `test_get[case2]`.

Three groups of tests restate code that the core suite already covers.

- 413 tests (5,411 lines, 33% of the non-live test lines) end in core code
  (`bibliofabric/_async/`, `config.py`, `paging.py`, `unwrap.py`, `auth.py`,
  `ids.py`). The core suite has 142 tests for those behaviors. Each per-client
  copy adds one check, that the client hands the right arguments to the core
  path, for example that a 404 from `client.papers.get` raises
  `NotFoundError`.
- The 15 files named `test_sync_in_event_loop.py` (445 lines) each hold one
  copy of `test_sync_client_inside_running_loop`. The property belongs to
  the core sync client, and `packages/bibliofabric/tests/test_sync_integration.py:39`
  already tests it.
- The 13 settings files (810 lines, 57 tests) repeat four `BaseApiSettings`
  behaviors per client. `test_environment_prefix` appears in 13 clients,
  `test_defaults` in 12, `test_unrelated_prefix_is_ignored` in 11, and
  `test_user_agent_names_the_package` in 11. Only the default values differ
  per client, and a table of 16 rows can hold them.

The audit also found a few tests with weak checks. Three are quoted under
"Method and limits".

## Where lines can come from

| Scenario | Lines removed | Suite left | Trade-off |
|---|---|---|---|
| A. Generate the sync test twins before each run and stop committing them | 19,467 (42.4%) | 26,395 | No assertion. The generator needs a mode for tests, CI gains about 2 seconds, and a sync test cannot be run by path until it is generated. |
| B. Commit only the core sync twin and the 15 smoke files | 16,446 (35.9%) | 29,416 | Sync coverage of client iterate, download, and batch paths. It saves about 15 seconds per CI run. |
| C. Fold the fold groups, merge the settings files into one table, delete the subset and third-party tests | about 1,200 (2.6%), or 2,300 with their twins | 44,662 | Failure names of folded tests become table indices. |
| D. Delete the live API tests and their twins | 4,691 (10.2%) | 41,171 | The only committed checks against the real APIs. |
| E. Delete behavioral tests | see below | | Each test carries a check that no other test carries. |

Three combinations get near 50% without losing an assertion that CI runs.
A plus C leaves 25,195 lines (54.9%). A plus C plus D leaves 22,771 lines
(49.7%). B plus C plus D leaves 25,792 lines (56.2%).

Scenario E depends on which other scenarios go with it. With the twins
committed and the live tests kept, reaching 50% means deleting 11,466 lines
of handwritten `_async/` tests together with their twins. The 95 non-live
`_async/` test files hold 16,845 lines and 1,240 tests, so the cut removes
68% of them, about 845 tests. After C and D the share is 47%, about 590
tests. After A and C it is 13%, about 170 tests.

Scenario A has one constraint. Each twin imports its fixtures with a
relative import (`from ..conftest import ...`), so the twins have to be
generated in place under `packages/bibliofabric/tests/<client>/_sync/` and
ignored by git from there. A shrinks the repository, the diffs, and
`git log -p`. It does not shrink a working tree, and the test run keeps its
48 seconds.

## What the sync twins protect

`scripts/unasync.py` produces each `_sync/` file from its `_async/` source
with three kinds of change. It replaces tokens from a fixed table (for
example `AsyncClient` with `Client` and `aclose` with `close`), it renames
classes (`OpenAlexClient` to `OpenAlexSyncClient`), and it lets the
`unasync` package remove `async` and `await`. One regular expression turns
`for entity in self._emit(...): yield entity` into `yield from`. I compared
all 111 pairs of handwritten and generated test files line by line. Every
differing line is one of those changes, an import list re-sorted after a
rename, or a line the formatter re-wrapped after `await` was removed. The
twins are exact copies, so a twin can fail only where the generator changed
the code.

A generator bug can be a wrong name mapping or a wrong structural rewrite. I
ran three mutations of the name mappings and one of the structural rewrite
in a scratch copy of the tree. After each mutation I regenerated the twins
and ran
three sets of sync tests. The smoke set is the 15 `test_sync_in_event_loop.py`
files plus `tests/test_sync_integration.py` (18 tests). The core set adds the
core `_sync/` twin (120 tests). The full set is every sync test (1,392).

| Mutation of `scripts/unasync.py` | `--check` | `ty` | Smoke (18) | Core (120) | Full (1,392) |
|---|---|---|---|---|---|
| `aclose` and `async_close` no longer mapped | passes | 12 diagnostics | 17 fail | 99 fail | 1,022 fail |
| `AsyncClient` no longer mapped | passes | 30 diagnostics | import error | import error | import error |
| The `_emit` rewrite drops the last record | passes | passes | passes | 15 fail | 70 fail |
| Core class renames not applied | passes | 588 diagnostics | 15 fail | 15 fail | 93 fail |

`ruff check` passed in all four runs.

The table shows what each part of the sync suite is worth. The pre-commit
gate `scripts/unasync.py --check` compares the committed twins with the
output of the same generator, so it passes for any generator bug. `ty` and
the 18 smoke tests catch all three name mutations, and the 16,446 lines of
client twins add nothing for those. The structural mutation, the one that
`ty` misses, passes all 18 smoke tests. The core `_sync/` twin catches it,
and the client twins add 55 failures from their iterate, download, and batch
tests. In the client twins, 218 tests (2,088 lines) call such methods.

A sync set made of the core twin, the smoke files, and those 218 tests keeps
the protection the experiment measured. It has about 5,100 lines against
19,467. The generator copies whole directories today, so a subset needs an
opt-in or opt-out rule in `scripts/unasync.py`. The experiment covers four
mutations and says nothing about a fifth.

## Recommendation

I would not execute a cut to 50%. The handwritten suite is dense (93% of its
lines carry a distinct check), it runs in 48 seconds, and the generated
twins cost no writing time. Four smaller changes are worth doing whatever
you decide about size.

1. Stop generating sync twins for `test_live_api.py`. The 15 twins (2,267
   lines) need credentials to run, and CI never runs them.
2. Fix or delete the broken and silent live tests, starting with the ROR
   test at `packages/bibliofabric/tests/ror/_async/test_live_api.py:78`.
3. Replace the 13 settings files with one parametrized module over the 16
   settings classes. That saves about 610 lines and keeps every assertion.
4. Parametrize the fold groups with five or more members in one file, for
   example the OpenAlex links groups and the ORCID section groups. Expect
   about 400 lines.

If the repository size or the review noise is the real problem, add scenario
A. In the last 40 commits the generated sync tests changed by 37,000 lines
(+19,993 and −17,039), which is 42% of all test lines changed, and the
generated sync source was 38% of the source lines changed. If CI time is the
problem, the whole suite costs 48 seconds, and scenario B saves 15 of them.

## Method and limits

Line counts are `wc -l` over `*.py` in the two test roots. The category
counts come from an abstract syntax tree walk over the 3,336 test functions.
The per-test verdicts come from eight subagents, each assigned two or three
clients or the core, with the instruction to read every test and its source
and to choose `unique` when in doubt. Their tables are in the session
artifacts `local://test-audit-<scope>.md` and under `/tmp/test-audit/`.

The verdicts are candidates, not proof. I read the cited lines of 16 flagged
tests. Besides the folds and the broken and silent live tests quoted above,
three have weak checks. `test_error_bodies_are_plain_json`
(`packages/bibliofabric/tests/zenodo/_async/test_parsing.py:121`) asserts
the shape of five fixture files without calling client code. The live test
`test_unknown_id_count_smoke`
(`packages/bibliofabric/tests/opencitations/_async/test_live_api.py:87`)
asserts `count in (0, None)`. `test_no_mailto_keeps_the_user_agent_plain`
(`packages/bibliofabric/tests/datacite/_async/test_client.py:56`) asserts
`effective_user_agent()` instead of the request header.

Two things were not measured. No coverage tool is installed, so I have no
line or branch coverage for any scenario. The live API tests were not run,
so their pass rate is unknown beyond the ROR failure.
