<!--
SPDX-License-Identifier: AGPL-3.0-or-later
Commercial license available
© Concepts 1996–2026 Miroslav Šotek. All rights reserved.
© Code 2020–2026 Miroslav Šotek. All rights reserved.
ORCID: 0009-0009-3560-0851
Contact: www.anulum.li | protoscience@anulum.li
SCPN-QC-FOUNDATION-TOOLS — Check instructions
-->

# Repository checks

Use trusted binaries on PATH for Gitleaks 8.30.1, typos 1.53.0 and
actionlint 1.7.12. Run `pre-commit install` with pre-commit 4.7.0 to
check staged changes for secrets, spelling and workflow errors.
Install yamllint 1.38.0, PyMarkdown 0.9.43 and Taplo 0.10.0 on PATH.
Install Vale 3.33.2 on PATH. The local style checks Markdown prose for
wordy phrases and unsupported claims. Replace each flagged phrase with
the action to take or a result the reader can verify.

The hooks check staged YAML, Markdown and TOML files. Run
`pre-commit run --all-files` after changing a lint rule. To fix TOML
formatting, run `taplo fmt` with the reported path and review the diff.
The assurance workflow runs `actionlint` from the repository root to
check all workflows. Fix the reported file and line, then run
`pre-commit run actionlint --all-files` to verify the correction.
For history run `gitleaks git --redact --no-banner .`.

The assurance workflow verifies the downloaded scanner archives.
Reproduce its local Semgrep 1.190.0 checks with the extracted engine.

```sh
osemgrep scan --experimental --metrics off --config .semgrep.yml --error --strict .github/workflows adopt.py tests/*.py tools validation scripts
```

Keep the target list and CodeQL languages (actions, python) in sync when
adding source trees. Semgrep checks explicit write-all permissions,
credential persistence and Python subprocess calls with shell=True.

Pull requests, pushes to main and manual runs request a Syft SPDX
inventory and CodeQL SARIF. Scorecard runs on main outside pull requests.
Review these reports in the run artifacts within seven days. Report
creation alone does not establish a passing score or absence of findings.
Harden-Runner audits outbound traffic without blocking connections.

## Pull request dependency review

The lock review runs on every pull request. It compares the merge base
with the proposed head, lists added and removed Conda archives and remote
workflow references, and rejects a changed SHA-256 at an unchanged URL.
It checks the default Linux x86-64 conda-forge environment, full action
commit pins and container digests in workflow `uses` entries. Review the
policy before extending the channels, platforms or lock format.

From a trusted checkout with Git, Python 3.12 or newer and PyYAML installed,
run the following with the target branch in `base` and the PR checked out.

```sh
python -W error -m unittest discover -s scripts -p test_review_dependencies.py
python scripts/review_dependencies.py "$(git merge-base "$base" HEAD)" HEAD
pixi lock --check --offline
```

The final command checks the working tree with Pixi 0.87.0. No project
packages are installed by this review. These checks verify consistency
and highlight changes. They cannot establish the integrity of a new
archive or detect every vulnerable package. Review new digests against
trusted sources and inspect downloads in shell steps separately.

GitHub advisory review runs for public repositories. For a private
repository with dependency review available, set the repository variable
`DEPENDENCY_REVIEW_ENABLED` to `true`. Otherwise that job is skipped.
It requests failure on newly introduced advisories from low severity
upwards across runtime, development and unknown scopes. Coverage depends
on the GitHub dependency graph. A passing lock check alone says nothing
about advisories.

### Weekly compatibility check

On Wednesdays a separate checkout resolves the newest versions allowed
by the development manifest. The job checks the proposed lock against
the committed tree before installing the selected environment. It runs
the generated commit tests and the lock review tests, then checks that
the selected lock stayed unchanged. Review the changed archives in the
job log before proposing a dependency update. This job cannot publish a
package or write a new lock to the repository.

The offline job also exercises update recovery and commit messages
on CPython 3.11 through 3.16, including prereleases of 3.16, and on
Linux Arm64 with Python 3.15. These checks run without site packages.

## Python security checks

Run `pixi run --locked bandit-check` or the full `pixi run --locked check`.
Bandit scans the current contents of every Git-tracked Python file, including
tests and the checker itself. Stage new files before running the check.
Missing files, scan errors and inline suppression comments cannot silently
reduce coverage. Static checks cannot establish runtime safety.

Medium and high findings always fail. Each low finding needs one matching
entry in `bandit-review.toml`. The key combines the rule and SHA-256 of
the reported lines under the file path. Moving a statement within the
file preserves its key. Editing it or adding another copy requires review.

Inspect the source and its callers before accepting a low finding. Prefer
fixing the cause. If the behaviour is necessary, document the rationale
and add the reported key to the file's list. Remove stale entries and
rerun the check. For subprocess calls review the executable, arguments,
environment and working directory even if the call itself has not changed.

## Commit subjects

With Python 3.11 or newer and pre-commit 4.7.0, `pre-commit install` installs
both the staged-file and commit-message hooks. To add just the latter to
an existing setup run `pre-commit install --hook-type commit-msg`.

Start with a lowercase type, an optional scope in parentheses, an optional
`!` for breaking changes, a colon, one space and a description. Examples
include `fix: reject missing receipts` and `feat(api/v2)!: rename the endpoint`.
Use lowercase letters, digits, dots, slashes, underscores or hyphens in scopes.

Supported types are `build`, `chore`, `ci`, `docs`, `feat`, `fix`, `perf`,
`refactor`, `revert`, `security`, `style` and `test`. Edit generated merge
or revert subjects to match. The hook reads the first line and leaves the
message unchanged. Signing and attribution checks run separately.

Check a proposed UTF-8 message file with
`python3 -I -B scripts/check_commit_message.py "$message_file"`.
Run the format tests with `pixi run --locked test-commit-message`.

## Local preflight

With Python 3.11 or later and Pixi 0.87.0 on a trusted PATH, run
`python3 tools/preflight.py` from the checkout. Use `--offline` with
a populated cache. The command requires the checked-in lockfile and
runs the Pixi tasks for command tests, repository checks and the strict
site build. The `check` dependencies in `pixi.toml` define the checks
for this project. A failed task stops the run and returns a nonzero exit
status. Run the hook and scanner commands above separately. Hosted
assurance jobs still run in CI.

## Test warnings

The Pixi test commands and the dependency review test step treat Python
warnings as errors. Run the affected test command again after correcting
the cause. For example, use `pixi run --locked test-preflight` to check
the local preflight command. The warning policy applies to the test
process. A separately launched interpreter needs its own warning policy.

## Python complexity

The assurance job runs Ruff 0.17.8 on every tracked Python file.
The McCabe limit is 10 per function. To see the raw findings from the
repository root, run this command in Bash.

```sh
git ls-files -z -- '*.py' | xargs -0 ruff check --isolated --no-cache --ignore-noqa --select C901 --config lint.mccabe.max-complexity=10 --
```

## Python dependency advisories

The assurance workflow verifies OSV-Scanner 2.8.1 and downloads a fresh
PyPI advisory database. It compares locally against the installed Python
distributions in the locked Pixi environment. Native Conda libraries and
tools installed outside this environment need separate review.

To reproduce with the verified scanner on PATH, use a fresh temporary
directory outside the checkout for the pins, database and report.

```sh
set -eu
audit=$(mktemp -d)
pixi run --locked python -ISB scripts/osv_inventory.py > "$audit/requirements.txt"
(
  cd "$audit"
  export XDG_CACHE_HOME="$audit/cache"
  osv-scanner scan source --offline --download-offline-databases --all-packages \
    --format json --lockfile requirements.txt > report.json
  test -s "$XDG_CACHE_HOME/osv-scalibr/PyPI/all.zip"
)
pixi run --locked python -ISB scripts/osv_inventory.py --verify "$audit/report.json"
```

Stop on any failing command. Review the advisory identifiers in the report
and update the affected dependency through Pixi. A missing database or
incomplete scan requires a new run.

## Test the documented commit hook

Run `pixi run --locked test-examples` to exercise the
[commit message examples](docs/examples/commit-message.md).
The command executes Python from the guide. Use a trusted checkout.
An empty guide or an unexpected result fails the check.

## Review unused Python code

The assurance workflow checks all tracked Python files with Vulture
2.16. It fails on findings with at least 80% confidence. To repeat the
check from the checkout root with that version installed, run in Bash

```bash
mapfile -d '' -t files < <(git ls-files -z -- '*.py')
python3 -m vulture --min-confidence 80 -- "${files[@]}"
```

Run with `--min-confidence 60` to investigate less certain findings.
Check test discovery, data fields and downstream callers before deleting
a reported name. A static scan cannot establish that a public API is unused.

## Check Python types with Pyright

The assurance workflow verifies the Pyright 1.1.414 archive before
running it with Node.js. It checks tracked Python sources and type
declarations against the locked Pixi interpreter. To reproduce the
check on Linux with that version of Pyright on PATH, run these commands
in Bash after populating the default Pixi environment.

```bash
mapfile -d '' -t files < <(git ls-files -z -- '*.py' '*.pyi')
export PYTHONPATH="$PWD/tools:$PWD/scripts:$PWD/stubs"
pyright --pythonpath "$PWD/.pixi/envs/default/bin/python" "${files[@]}"
```

The receiving project supplies `command_runner` and `workflow_yaml`.
The standalone scan checks both interfaces against `stubs/`. It reports
the two missing source modules as warnings. To check the implementations,
replace `$PWD/stubs` with the receiving project's tools directory and
run Pyright with `--warnings`. Investigate any other diagnostic.

## Test the commit message rules

Run `pixi run --locked test-mutations` in a trusted checkout. The command
runs the original tests first. It then changes one rule at a time in a
temporary copy. Each change must trigger an assertion failure. Errors,
missing tests and a changed test count fail the check.

If a change survives, add a test for the missed behaviour. If a mutation
site moved, review the new rule before updating the matching text in
`scripts/check_mutations.py`. This check covers the listed commit rules.

## Exercise generated subjects

Run `pixi run --locked test-properties` to check scoped subjects, invalid
spacing and preservation of message bodies. The run also shuffles the
commit message tests and checks the validator's type annotations at
runtime. To replay the order, append `--randomly-seed=N` with the number
from the test log. The order seed does not fix Hypothesis inputs.
Keep the minimal failing example from Hypothesis for a regression test.

## Verify package references

Run `cd proofs && lean -DwarningAsError=true LockedReferences.lean` with
the pinned Lean toolchain. The proof uses only Lean's core library.

The Lock proof workflow runs this command on pull requests, pushes to
main and manual runs. It checks the size and SHA-256 of the pinned Lean
archive before extracting it.

The two original theorems each have an exact list of expected axioms.
Lean compares the output of `#print axioms` with each list. The final
`#check_lock_proofs` command checks every theorem in this file, including
private theorems. Each needs documentation and may depend only on
`propext`, `Classical.choice` and `Quot.sound`. The file may declare no new
axioms.

Add declarations before the final command. CI also checks that the file
ends with that command. Review changes to the checks and the proofs
together.

The lock reviewer rejects duplicate record URLs. It checks that the list
of environment references has the same length and covers every record.
The proof shows that these conditions force each URL to appear exactly
once, in any order. It assumes the parsed lists as inputs. The dependency
review tests exercise the Python reader on reordered and malformed locks
in temporary Git trees. The proof does not cover parsing or file contents.

## Measure dependency review

From a clean Linux checkout, run the following commands. Store the output
outside the checkout so the measurement can check for local changes.

```sh
pixi run --locked python -B -W error -m unittest discover -s scripts -p test_lock_timings.py
pixi run --locked python -B -W error scripts/measure_dependencies.py > ../dependencies.local.json
```

Each operation reads a committed Git tree and checks either the Conda
packages or the workflow references. The timer includes Git reads and YAML
parsing. It excludes the comparison with the initial inventory. Each series
discards five warm-up runs and retains 101 samples in nanoseconds. The
report gives nearest-rank percentiles and the standard uncertainty of the
mean in microseconds. Throughput counts inventory reads per millisecond.

The repository assurance workflow saves the runner report as
`dependencies.ci.json`. Compare both reports at the same revision and
check the reference counts and environment before quoting results.
