# Changelog

All notable changes to SciTeX will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [2.31.4] - 2026-12-26

### Fixed
- The release build could not install the documentation requirements: `docs/sphinx/requirements.txt` still held
  mcp below 1.20, while scitex-stats 1.7.1 needs 1.24 or newer. The pin is no longer needed, because `conf.py`
  replaces mcp when the documentation is built.

### Changed
- figrecipe 0.58.0, scitex-scholar 1.36.0, scitex-writer 2.63.0, scitex-security 0.14.0 and
  scitex-agent-container 0.48.0 or newer.
  The changelog of each package has the details.
- scitex-stats 1.7.1 or newer.
  - Versions 0.2.0 to 1.7.0 gave wrong skewness and kurtosis with `axis=None` on data with more than
    one dimension (`skewness`, `kurtosis`, `nanskewness`, `nankurtosis`, `describe`).
  - Up to 1.5.3 the texts, figures and exported reports of results corrected for several tests showed
    the uncorrected p-value without saying so, and bundles written with `save_stats` could hold p = 1.0
    and statistic 0.
  - An unknown style name is now an error.
  - It works with mcp 1.x and 2.x. 1.6.0 needed mcp 2, which scitex-audio does not allow.
- scitex-ml 0.4.0 or newer. Before, a class missing from a fold moved the names in the confusion
  matrix, and the PR AUC was wrong for integer labels that do not start at 0. Codes such as 1, 2, 3
  together with names in `labels` now need `labels={1: "...", ...}`.
- scitex-db 0.7.0 or newer.
  - SQLite `save_to_csv()` and `load_from_csv()` keep the values: "007" came back as "7", and "NA" and
    "None" as NULL.
  - `reorder_columns()`, `sort_columns()` and `drop_columns()` on SQLite no longer lose UNIQUE, CHECK,
    indexes and triggers; a table changed with an older version may lack them.
  - `delete_sqlite3_duplicates()` no longer deletes rows that are no duplicates.
  - `insert_many()` with unequal keys, and `update_many()` without `where` now raise.
    PostgreSQL `dataframe_to_sql()` raises for an existing table unless `if_exists` is "append" or
    "replace".
- scitex-scholar 1.35.0 or newer. A search by title gives the paper of that title, or nothing. Before,
  it could return another paper with a similar title. Check references added by title only.
- scitex-clew 0.76.0 or newer. A correct reference with a subtitle is no longer reported as differing.
- scitex-io 0.16.0 or newer. `load_configs` refuses an unquoted `yes`, `no`, `on` or `off` as a value:
  with 0.12.0 to 0.15.0 `FLAG: no` was text, which `if CONFIG.X.FLAG:` takes for true. Look again at
  results made with such a config.
- scitex-notification, scitex-repro, scitex-resource and scitex-session are raised to their newest releases.
  The changelog of each package has the details.

## [2.31.3] - 2026-12-26

Tagged, but not published on PyPI; its changes are part of 2.31.4.

## [2.31.2] - 2026-12-25

Tagged, but not published on PyPI; its changes are part of 2.31.4.

## [2.31.1] - 2026-12-25

Tagged, but not published on PyPI; its changes are part of 2.31.4.

### Added
- `scitex web get-urls` and `scitex web get-image-urls` take `--json`.

### Fixed
- Running the tests no longer writes a `.pth` file into the site-packages of the
  environment. That file stayed there afterwards, and every start of Python printed
  an error where `coverage` was not installed. Child processes are now measured by
  coverage's own setting in `pyproject.toml`.

### Changed
- scitex-stats 1.5.1 or newer. Versions 0.2.0 to 1.3.0 gave wrong p-values in some
  post-hoc and ANOVA functions; its changelog for 1.4.0 names each one.
  Versions 0.2.0 to 1.5.0 gave wrong results for NumPy arrays of small integer types
  (`uint8`, `int8`), for example in `test_ttest_rel`; its changelog for 1.5.1 has the list.
- **MCP:** the second set of figure tools (`plt_*`) is gone, as announced for 2.31.0: each tool
  has one name, `figrecipe_*`. This comes with scitex-dev 0.75.0.
- The other member packages are raised to their newest releases.

## [2.31.0] - 2026-12-25

`scitex docs`, `scitex skills` and their MCP tools work again with current
scitex-dev releases: 2.30.15 imports modules that scitex-dev 0.73 removed.

### Changed
- `scitex.app` and `scitex.ui` come from scitex-sdk (`scitex_sdk.app`,
  `scitex_sdk.ui`); scitex-app and scitex-ui are retired and no longer installed.
  The names, `scitex app` and `scitex ui` stay the same. Both packages registered
  the skill name `scitex-app`, which stopped `scitex skills list`.
- **Breaking (MCP):** each figure tool has one name. `plt_stx_*` was a third name of
  FigRecipe's `fr_*` tools: `plt_stx_line` is `figrecipe_fr_line`, `plt_stx_heatmap` is
  `figrecipe_fr_heatmap`, and so on for all 14. The second set, `plt_*`, goes with the
  scitex-dev release that no longer mounts `scitex-plt`, another name of `figrecipe`:
  `plt_plt_bar` (or `plt_bar`) is `figrecipe_plt_bar`, `plt_fr_line` is
  `figrecipe_fr_line`. To switch the figure tools off, set `SCITEX_MCP_USE_FIGRECIPE=0`.
- Require `scitex-config>=0.4.1`. Since 0.4.0, `import scitex` no longer
  copies `./.env` or `~/.env` into `os.environ`; `stx.config.read_dotenv()`
  returns the values without exporting them, and `stx.config.load_dotenv()`
  takes `keys=[...]` (calling it without `keys` is deprecated). The config
  API docs now describe both.
- **MCP tool names carry the package name once** (#392). 310 of 799 tools had it
  twice: `clew_clew_status` is now `clew_status`, `plt_plt_bar` is `plt_bar`.
  The hub tools are no longer mounted a second time as `cloud_*`; use `hub_*`.
  Update allow-lists and prompts that name the old tools.

### Fixed
- `scitex docs` works in a plain `pip install scitex`. Without the optional
  scitex-hub it stopped with an install hint for `scitex.module`.
- `scitex docs` lists and searches the packages it can read and names the ones it
  skips, instead of stopping at the first package that needs an optional extra.
- `scitex serve` honours the `mcp_enabled` switch of each package in the
  scitex-dev configuration (#388). A package that is switched off is not
  imported.
- `scitex mcp list-tools --json` works again. It imported a module that
  scitex-dev removed (#386).
- `scitex scholar gui` and `scitex scholar fetch --from-bibtex X --dry-run`
  imported modules that no scitex-scholar release ships (#440). `gui`,
  `bibtex`, `paper`, `pdf`, `auth` and `search` are now the commands
  scitex-scholar itself ships.
- `scitex completion install` writes a completion file where the shell already
  looks and never edits `~/.bashrc` or other rc files (#443).
- `scitex --help` and the bundled skills no longer name `scitex cloud`, which
  does not exist; the command is `scitex hub`.
- `scitex api list` names the scitex-sdk version it really needs (0.4.1).
- `scitex bundle convert --json` replaced an existing output, and rewrote a
  `.stx` input, without `--overwrite`. Text and JSON output now share the same
  checks.
- `scitex repro hash` never unpickles objects, so hashing a file cannot run
  code from it; `--raw` hashes the bytes of such files. Checkpoints are hashed
  by their full tensor contents (large tensors were abbreviated, so different
  models could share a hash): hashes of `.pt` dictionaries change.
  `--algorithm` now also applies to arrays and checkpoints.
- The package declares Python 3.11 as its minimum. It could not be installed on
  3.10, because scitex-io needs 3.11.
- `scitex[events]` and `scitex[resource]` install scitex-events and
  scitex-resource, which `scitex event` and `scitex resource` run.
- `scitex repro get-id --length N` cut off the random part, so several IDs were
  identical. N is now the number of random characters.
- `scitex docs` (list, page, search, build) and the MCP tools `docs_list`,
  `docs_get`, `docs_build`, the ecosystem search and the skills tools imported
  modules that scitex-dev no longer ships, and failed (found in #441). A test
  now checks every import from scitex-dev.
- `scitex.show_install_guide()` works again.
- `scitex docs build` reported success when Sphinx had failed.
- `scitex pkg audit` called every package missing in environments without pip.
- `scitex bundle validate` and `bundle info` failed on every bundle.
- `scitex social delete --yes` never deleted, `--json` had no effect, and
  `show-analytics` could not work. Analytics are now `scitex social analytics
  show-realtime`, `show-pageviews` and `show-sources`.
- `scitex tex compile`, `preview` and `convert-to-vector` always failed.
- `scitex tex check` found no source file outside the current folder.
- CI: a process left over after a green test suite is named and stopped. Before,
  the run failed after 2 s and its scratch of about 12 GB stayed on the host
  (#439).
- `scitex serve`: a package that is only slow to load no longer loses its MCP
  tools for the whole session. One that overruns its time budget
  (`SCITEX_MCP_PEER_TIMEOUT`) is looked at once more after all others, for at
  most 1 s.
- The CLI audit no longer depends on the CI runner's home directory. `email`
  (`scitex notification email`) is now declared in the repository's own
  `.scitex/dev/cli-audit-dict.yaml`. The audit's §1d check had passed or
  failed depending on whether the runner's `~/.scitex/dev/cli-audit-dict.yaml`
  listed it.

## [2.30.15] - 2026-12-03

2.30.14 was tagged (`v2.30.14`) but never reached PyPI. Its release
preflight ("member floors older than PyPI latest") refused the tag: between
the version cut and the tag push, scitex-audio 0.3.2, scitex-browser 0.1.17,
scitex-notification 0.6.0 and figrecipe 0.46.2 were released. 2.30.15
contains everything listed under 2.30.14 and 2.30.13 below. Its member
floors are again raised to PyPI latest
(`scripts/release/sync_member_floors.py --write`).

## [2.30.14] - 2026-12-03 (tagged, never published)

2.30.13 was tagged (`v2.30.13`) but never reached PyPI; its changes are
included here. The 2.30.13 release
workflow named a CI image directory (`~/.scitex/dev/containers/`) that only
some runners have, and the build leg on scitex-ci-04 refused to run. The
retries were pinned to one host (compute-02). Its three test legs then each
unpacked a cold ~12 GiB `[all,dev]` install into the same root filesystem
and ran out of disk. The tag stays where it is; 2.30.13 will not be
published.

### Fixed
- Release CI resolves its CI image by digest: the pinned sha256 selects
  `ci-cpu-sha256-<sha>.sif` in the runner image store
  (`~/.scitex/dev/runtime/containers/`), which every `scitex-org-cpu` runner
  has. A copy that does not verify is never run. The host pin is removed.
- The test legs share one uv cache per host (#430). The owned scratch
  removal bound is 300 s instead of 10 s, so removing a full `[all,dev]`
  install no longer fails a green leg.

### Added
- `scitex api list` lists the public API of the installed SciTeX packages
  (`--json` for machine output).

### Changed
- Member floors raised to PyPI latest
  (`scripts/release/sync_member_floors.py --write`), including
  `scitex-dev>=0.68.3`, `scitex-clew>=0.38.1`, `scitex-writer>=2.48.0`,
  `scitex-config>=0.4.1`, `scitex-stats>=1.2.0`,
  `scitex-notification>=0.5.0`, `scitex-security>=0.3.1`,
  `scitex-dataset>=0.16.0`, `figrecipe>=0.45.2`, `crossref-local>=0.8.3`,
  `scitex-template>=0.7.6`, `scitex-agent-container>=0.42.2`.

## [2.30.13] - 2026-11-27 (tagged, never published)

### Changed
- `scitex[clew]` also installs `scitex-dev[local-store]`, which bundles
  PostgreSQL server binaries (CPython <= 3.12) for the per-user local
  provenance store. A fresh machine therefore records and verifies provenance
  with no store configuration (scitex-dev#1111).
- Member floors raised to PyPI latest (`scripts/release/sync_member_floors.py
  --write`): `scitex-dev>=0.67.0` (an unset `SCITEX_STORE_DSN` now resolves
  to a per-user local store, never a fleet host), `scitex-clew>=0.37.1`,
  `scitex-writer>=2.45.1`.

## [2.30.12] - 2026-11-26

### Added
- `scitex[all]` installs the remaining research-lifecycle leaves (#428):
  new extras `scitex[hpc]` (`scitex-hpc>=0.8.1`) and `scitex[live-paper]`
  (`scitex-live-paper>=0.5.4`), both aggregated into `all`.
- `stx.dataset`, `stx.hpc` and `stx.live_paper` resolve to `scitex_dataset`,
  `scitex_hpc` and `scitex_live_paper` (lazy, like every other leaf).
  `stx.dataset` previously raised `AttributeError` although `[all]`
  installed scitex-dataset.

### Changed
- `scitex-writer` floor raised to 2.44.5 (PyPI latest;
  `scripts/release/sync_member_floors.py --check` passes).

## [2.30.11] - 2026-11-26

First published release carrying the 2.30.10 and 2.30.9 changes below.
v2.30.9 and v2.30.10 were tagged but their release workflows refused them,
so neither was published.

### Fixed
- Release test leg (complete suite in the qualified SIF, no PostgreSQL):
  the io and clew example notebooks record Clew provenance, whose store is
  PostgreSQL; they now take a `provenance_store` fixture that skips when
  `tests/_database_isolation.py` reports no disposable database (they still
  run in pytest-matrix, which provides one).
- `test_completion_group_still_installs` skips when no `scitex` console
  script is on PATH (the SIF leg installs with `--target`); the command
  correctly refuses to print a completion line for a missing executable.
- `.github/ci/run-in-sif.sh`: the test body now gets its own temp root
  (`$OWNED_TMPDIR/tmp`). jupyter_client sets the sticky bit on the directory
  of a kernel connection file, which turned the owned root's mode 700 into
  1700, so the owned-cleanup identity check refused and a green suite exited
  1. Verified by running the leg locally in the qualified SIF (sha256
  aa5836a6...): 637 passed, exit 0.

## [2.30.10] - 2026-11-26 (tagged, not published)

Tagged with the 2.30.9 changes below; its release test leg failed in the
qualified SIF (see 2.30.11).

### Fixed
- Release preflight refused every release: the release-identity controls'
  frozen producer metadata (`PRODUCER_HEADERS`) still described the old
  requirements (`scitex-audit`, `==0.7.6` scholar backends, pre-refresh
  floors). New `.github/ci/refresh_producer_headers.py` regenerates it with
  the pinned Hatchling 1.30.1 (`--check` reports drift), and
  `make sync-member-floors` runs it after raising floors. The
  dependency-floor tamper control now reads the floor from pyproject instead
  of a hard-coded version.
- The release-identity controls now also run in pytest-matrix
  (`tests/integration/test_release_identity_controls.py`), so metadata drift
  fails the PR that causes it, not a pushed tag.

## [2.30.9] - 2026-11-26 (tagged, not published)

### Added
- Release gate: `scripts/release/sync_member_floors.py --check` runs in the
  release workflow's preflight and refuses to publish while any SciTeX member
  is exact-pinned or has a `>=` floor older than its PyPI latest (or PyPI
  cannot be queried). `--write` (`make sync-member-floors`) raises every
  floor to PyPI latest. 2.30.8, released 2026-07-07 and never followed by
  another release, exact-pinned members months behind PyPI, so
  `pip install -U 'scitex[all]'` downgraded e.g. scitex-dev 0.62.30 -> 0.28.0
  and scitex-scholar 1.29.2 -> 1.4.2.
- The wheel now ships the Sphinx HTML docs bundle at `scitex/_sphinx_html/`,
  which scitex-cloud serves at https://scitex.ai/apps/docs/ (scitex-dev
  PS-121, PS-128). The release build renders `docs/sphinx/` and declares the
  gitignored bundle under the wheel and sdist `artifacts`; git tracks no
  generated HTML. The release verifier admits the bundle only when the wheel
  and sdist copies match byte for byte and carry no Sphinx build caches.

### Fixed
- Release path on develop would have refused every release; repaired with
  this change: the verifier's pinned `.gitignore` hash and frozen producer
  metadata fixture were stale, the build installed an unpinned Hatchling
  (1.33 emits Metadata-Version 2.5, which the verifier refuses; now pinned to
  1.30.1, the producer of 2.30.8), and the gitignored
  `src/scitex/.claude/mcp-config.json` was still tracked, so Hatchling shipped
  a wheel member the verifier refuses (now untracked; nothing reads it).

### Changed
- CLI: umbrella commands follow the noun/verb convention that
  `scitex-dev ecosystem audit-cli` enforces. Old names keep working as hidden
  aliases that print a one-line deprecation note to stderr (removed in v3.0):
  `audit [PATH]` -> `audit-security [PATH]`, `audit status|install` ->
  `audit-tool status|install`, `convert` -> `bundle` (`convert file` ->
  `bundle convert`), `introspect` -> `introspection` (`q` -> `show-signature`,
  `qq` -> `show-source`, `dir` -> `list-members`, `api` -> `list-api`,
  `docstring` -> `show-docstring`, `exports` -> `list-exports`, `examples` ->
  `find-examples`, `hierarchy` -> `show-hierarchy`, `hints` -> `show-hints`,
  `imports` -> `list-imports`, `deps` -> `list-deps`, `calls` -> `show-calls`),
  `event history|latest|types` -> `event list|show-latest|list-types`,
  `resource specs|usage` -> `resource show-specs|show-usage`,
  `repro gen-id|gen-timestamp` -> `repro get-id|get-timestamp`,
  `mcp installation` -> `mcp show-installation`, `social me|analytics` ->
  `social show-profile|show-analytics`, `social mcp installation` ->
  `social mcp show-installation`, `tex to-vec` -> `tex convert-to-vector`.
- CLI: read commands gained `--json`, mutating commands `--dry-run` and
  `--yes`; every leaf help has examples; the root help shows the version and
  where configuration lives; new top-level `install-shell-completion` and
  `print-shell-completion` (the `completion` group stays).
- CLI: `scitex skills` reads the skill registry from `scitex_dev.ecosystem`
  (it imported a module that does not exist) and gains `skills install`.
- Ecosystem peer pins: every `==` pin becomes `>=<PyPI latest>` (24 packages
  moved forward, e.g. scitex-agent-container 0.21.11 -> 0.38.4, scitex-writer
  2.24.1 -> 2.43.22). `scitex[all]` envs were installing ~6-month-old leaves;
  `>=` cannot silently go stale again (operator decision 2026-11-16).
- Member floors raised to the current PyPI releases (34 declarations), e.g.
  scitex-clew 0.36.4, scitex-io 0.7.0, scitex-session 0.7.0, scitex-writer
  2.44.1, figrecipe 0.45.1, scitex-dev 0.66.1, scitex-agent-container 0.42.1.

### Fixed
- `scitex bundle convert` (was `convert file`) crashed on every input
  (`normalize_spec` was called with two arguments); `resource show-usage` and
  `resource monitor` read the usage DataFrame as a dict and crashed.

### Changed (2026-10-03 pin alignment, superseded by the floors above)
- Align the umbrella's Clew, Dev and Logging requirements with the Clew 0.21.0
  dependency contract across core dependencies and their declared extras:
  scitex-clew 0.17.0 to 0.21.0, scitex-dev 0.28.0 to 0.62.2 and
  scitex-logging 0.1.7 to 0.2.2. The existing lazy external Clew re-export
  remains unchanged. Dev 0.62.2 requires scitex-scholar>=1.4.3, so the
  corresponding existing Scholar pins move from 1.4.2 to 1.4.3 to close
  that dependency constraint.
  Existing scitex-ssh pins in the Dev and tunnel extras move from 1.0.1
  to 1.1.0 because Dev 0.62.2 also requires scitex-ssh>=1.1.0.
  The existing Dataset and Dev extra pins move from scitex-dataset 0.5.0
  to 0.7.1 for the current Dataset consumer requirement.
  Existing legacy App pins move from 0.2.11 to 0.26.1 and UI pins from
  0.6.0 to 0.23.0 to satisfy the App>=0.24.0 and UI>=0.11.1 requirements
  of Cards 0.53.4, while preserving the existing application namespaces.

## [2.30.5] - 2026-06-30

### Changed
- **Umbrella `==` pin bumps to PyPI latest (PS-170 freshness sweep).**
  scitex-writer 2.23.0→2.24.1 (post-compile fail-loud verification gate +
  clew verify gate + markers/colophon — the fix for the figure-less-PDF
  incident, so `scitex[writer]` consumers get the gate), scitex-dev
  0.20.1→0.21.0 (the unified compliance-linter trio: figure-lint v1 +
  raw-import research-ERROR + `--new-only` baseline gate), scitex-clew
  0.2.18→0.2.22.

## [2.30.4] - 2026-06-29

### Changed
- **Umbrella `==` pin bumps to PyPI latest (PS-170 freshness sweep).**
  figrecipe 0.29.5→0.29.9 (NeuroVista grant figure fixes: caption justify,
  title-aware 10pt-bold-Arial panel labels, imshow aspect honoring,
  numpy-scalar recipe-save crash), scitex-writer 2.22.0→2.23.0,
  scitex-clew 0.2.17→0.2.18. Lets downstream research projects pin
  `figrecipe==0.29.9` consistently alongside `scitex==2.30.4`.
- **`_LazyModule` error messages now name the canonical attribute home when
  one exists.** When `scitex.<short>.<attr>` lookup fails because `<short>`
  is not installed (extras gate) or because `<short>` is installed but
  doesn't carry `<attr>` (the "phantom" case), the resulting error now
  routes through a curated redirect map (`scitex._canonical_redirects`).
  Example: `scitex.gen.load_configs` (which doesn't exist in `scitex_gen`)
  used to raise `ImportError: scitex.gen requires additional dependencies.
  Install with: pip install scitex[gen]` — telling the user to pip-install
  a heavy extras package (torch + CUDA + …) that doesn't even contain the
  function. Now it raises `ImportError: scitex.gen.load_configs is not
  available here; the canonical location is scitex.io.load_configs (already
  installed by the umbrella core — no extra needed). Change your import to
  `from scitex.io import load_configs``. Same upgrade for the
  `AttributeError` path when the module loaded fine but doesn't have the
  attribute. Seed redirect entries (gen → io / session / dict / str / etc /
  context / types) come from proj-paper-ripple-wm's PR#4a misdirected-
  callsite audit (2026-06-07) — the mngs.gen kitchen-sink namespace was
  split across multiple scitex peers, leaving hundreds of callsites
  pointing at `scitex.gen.<X>` for `X` that now lives elsewhere.
- **`pip install` hints now use `{sys.executable} -m pip`.** The previous
  bare `pip install scitex[...]` hint risked installing into a system-level
  Python when the user had an active virtualenv. Switched to
  `{sys.executable} -m pip install 'scitex[<extras>]'` so the install lands
  in the venv the user is currently running. Quotes the extras spec so
  shells that glob square brackets (zsh) don't choke. Applied to both
  `_LazyModule.__getattr__`'s ImportError fallback and the `__dir__()`
  missing-module warning.
- **`scitex.security` repointed to `scitex_audit.github`** per ADR-0001
  (scitex-dev #139, Accepted 2026-06-07). `scitex-security` was absorbed
  into `scitex-audit` 0.2.0; the 5 public symbols (`check_github_alerts`,
  `save_alerts_to_file`, `get_latest_alerts_file`, `format_alerts_report`,
  `GitHubSecurityError`) now live in `scitex_audit.github`. The umbrella
  `_LazyModule("security", external="scitex_audit.github")` resolution
  + the `external_alias_map` "security" entry both move atomically. (#322)
- **`click` promoted to a hard core dependency** (`click>=8.0.0` in
  `[project.dependencies]`). The `scitex-pkg` console-script
  (`scitex.cli.pkg:pkg`) does an unguarded module-load `import click`, so
  PS-213 (console-script-deps-must-be-core, scitex-dev v0.17.10+) requires
  click in core — bare `pip install scitex` followed by `scitex-pkg --help`
  no longer raises `ModuleNotFoundError`. (#328)
- **Umbrella sub-package pins bumped to PyPI latest** to satisfy PS-170
  (audit-umbrella-pins freshness gate) — unblocks the `tests` matrix that
  was red on `main` since 2026-06-09: `scitex-dev` 0.17.4 → 0.17.10,
  `scitex-io` 0.2.20 → 0.3.1, `scitex-stats` 0.2.23 → 0.2.24, `scitex-db`
  0.1.11 → 0.1.12, `scitex-msword` 0.2.0 → 0.3.2, `scitex-dataset` 0.3.10
  → 0.4.0, `scitex-writer` 2.17.3 → 2.17.5, `scitex-agent-container`
  0.21.9 → 0.21.11. 18 occurrences updated across `[project.dependencies]`,
  module extras, `[dev]`, and tooling extras. (#329)

### Added
- **`scitex._canonical_redirects`** module — private helper carrying the
  `(short, attr) → canonical_short` map and the two hint builders
  (`missing_extras_hint`, `phantom_attr_hint`). Extracted from
  `scitex.re_export` to keep the latter under the 512-line file cap. Pinned
  by 27 tests across `tests/scitex/test_canonical_redirects.py` and
  `tests/scitex/test_lazymodule_redirects.py`.
- **`[security]` extra** now installs `scitex-audit>=0.2.0` (was empty).
  Brings the umbrella extras into compliance with skill 03 §8 "every
  module MUST have an extra listing its standalone package". (#322)
- **`scitex-audit` pinned to `==0.2.0`** in main deps, `[audit]`,
  `[dev]`, and `[all]`. (#322)

### Removed
- **`scitex-security==0.1.4`** from main deps and `[all]` — absorbed
  into `scitex-audit`. The deprecated `scitex-security` 0.2.0 PyPI
  shim is NOT pulled by the umbrella; users who explicitly depend on
  the old package still get a `DeprecationWarning` redirecting them
  to `scitex_audit.github`. (#322)

### Migration
- `from scitex_security import X` → `from scitex_audit.github import X`,
  or just `scitex.security.X` (now resolves to the same SSOT).
- `scitex-security check OWNER/REPO --save` → `scitex-audit github
  --repo OWNER/REPO --save`. The legacy console-script hard-errors
  with a redirect per CLI-deprecation skill 11 §5.
- `~/.scitex/security/` auto-symlinks to `~/.scitex/audit/github-alerts/`
  on first import of `scitex_audit` (one-shot, marker-gated).

## [2.30.0] - 2026-05-31

### Changed
- **Umbrella decomposition campaign**: `scitex.<x>` modules are now thin branded aliases to their owning standalone packages instead of in-tree shim directories. Dropped the in-tree shim dirs for `errors` (→ `scitex_logging`), `torch` (→ `scitex_linalg`), `stats` (→ `scitex_stats`), `diagram` (→ `figrecipe.diagram`), `clew` (→ `scitex_clew`), `tunnel` (→ `scitex_ssh`), `rng`/`verify`. `scitex.utils` is now a thin re-export aggregator that distributes implementations to their owning packages. Env-loading delegates to `scitex-config`.
- **Linter**: `scitex.linter` (and the more-consistent `scitex.dev.linter`) now resolve to the real engine `scitex_dev.linter`. Two stale registrations that kept routing to the archived `scitex_linter` distribution were removed (#306).

### Removed
- **`scitex-core` dependency**: dropped from `pyproject.toml`; all former `scitex-core` contents are standalonized. Enables public-archiving of `scitex-core`. (#299)
- **`scitex.utils.verify_scitex_format`**: removed; superseded by the `scitex-dev` linter. (#300)
- Dropped 10 redundant legacy MCP bridge files now covered by registry auto-mount.

### Fixed
- **CI test matrix**: greened the chronic-red umbrella matrix — switched to `uv` resolver, CPU-only torch, dropped coverage-triggered segfaults, and added a retry-on-incomplete-report guard for the non-deterministic C-extension shutdown segfault. (#303, #304, #305)
- Bumped sibling pins for PS-170 freshness (`scitex-dev` 0.15.0, et al.).

## [2.29.3] - 2026-05-23

### Fixed
- **Dependency pins**: Restore `>=` minima for sibling `scitex-*` deps (was exact `==`, which referenced unpublished versions like `scitex-config==0.3.3` and broke `pip install scitex` with ResolutionImpossible). Fixes #282. The 2.29.0 and 2.29.1 PyPI releases shipped the broken `==` pins; 2.29.3 is the corrected release.

## [2.28.13] - 2026-04-30

### Changed
- **Umbrella simplification (Tier 2 batch 6)**: Collapsed 8 leaf-duplicate dirs (`benchmark`, `context`, `cv`, `introspect`, `msword`, `os`, `security`, `tex`) into eager-mounted external pointers. Trimmed ~hundreds of LOC from `src/scitex/`.

### Fixed
- **Import-path regression**: Re-added 4 tiny shim dirs (`ml`, `reproduce`, `rng`, `verify`) so `import scitex.ml` etc. continue to work alongside the existing `scitex.<aliased>` proxy. Each shim emits a `DeprecationWarning` then re-exports from the canonical location (`scitex.ai`, `scitex.repro`, `scitex.clew`).

## [2.28.5 – 2.28.12] - 2026-04-30

### Changed
- **Umbrella simplification (Tier 1 + Tier 2 batches 1–5)**: Collapsed 21 pure re-export directories — `dt`, `etc`, `gists`, `audit`, `compat`, `repro`, `app`, `scholar`, `dict`, `notebook`, `str`, `logging`, `browser`, `parallel`, `path`, `db`, `audio`, `types`, `template`, plus 4 deprecated alias dirs — into eager-mounted external pointers in `src/scitex/__init__.py`. ~8,000 lines removed across 8 PyPI releases.
- **Pin tightening**: Tightened `>=` floors for ~30 standalone packages whose APIs are now load-bearing for the umbrella (one PyPI install pulls a known-compatible matrix).

## [2.28.0 – 2.28.4] - 2026-04-28

### Fixed
- **License classifier**: Drop legacy `License :: OSI Approved` trove classifier — PEP 639 + setuptools ≥80 reject it (E5C13).
- **DSP/gen edge cases**: `gen.to_even` handles 0-d numpy/torch arrays via `.item()`; `dsp.design_filter` coerces tensor `fs` to scalar before `int()`; Hilbert + signal_fn cascade preserves `float64` dtype.
- **Stats compatibility shim**: Register `scitex_stats._utils` at `scitex.stats._utils` sys.modules path so downstream `from scitex.stats._utils import X` keeps working post-extraction.

## [2.27.0 – 2.27.3] - 2026-03-25 — 2026-03-29

### Added
- **Module-level `_skills/`**: 302 sub-skill files across 70 modules, surfacing per-API guidance to MCP clients.
- **Skills CLI**: `scitex skills get all` dumps every sub-skill, not just `SKILL.md`.
- **Notebook**: Unified migration mode for Jupyter → SciTeX conversion.
- **Template**: `list-code-templates` CLI command.

### Changed
- **Skills layout**: Cleaned legacy `skills/` directory; module-level `_skills/<short>/` is now the source of truth (later moved to scitex-dev in 2.28.x).
- **CLI skills export**: Clean `--param` handling, frontmatter normalised.

## [2.26.0] - 2026-03-23

### Added
- **Browser**: `save-as-pdf` tool with cookie-banner dismissal; playwright-cli runtime detection.
- **Browser skills**: First-class `_skills/browser/` set.

### Fixed
- **FastMCP compatibility**: `mount(..., namespace=)` for FastMCP 3.x and `mount(..., prefix=)` for 2.x via `_compat.safe_mount`.

## [2.25.0 – 2.25.10] - 2026-03 (multiple patches)

### Added
- Lazy-loaded module skeletons for `introspect`, `sh`, `os`, `cv`, `ui`, `git`, `schema`, `canvas`, `security`, `benchmark`, `bridge`, `browser`, `compat`, `cli`.
- **`scitex-pkg audit`** CLI for venv drift detection + auto-fix.

### Fixed
- Numerous lazy-loader, optional-dep, and deprecation-warning fixes (see git log between v2.25.0 and v2.26.0 for the full punch list).

## [2.22.0 – 2.24.0] - 2026-03

### Added
- **First wave of standalone-package extractions** (#51, #206): `etc`, `compat`, `audit`, `parallel`, `types`, `gists`, `path`, `repro`, `db`, `scholar`, `dict`, `logging`, `browser`, `str` and others — umbrella now delegates to dedicated PyPI packages with try/except fallbacks for unpublished ones.
- **Notebook unified migration mode**, **template list-code-templates**, **scholar `clean_abstract` re-export**.

### Fixed
- Default `autolayout=False` in plt + session (#214); CLI warns when top-level `--json` is given with a subcommand (#211); session final-message differentiated by `exit_status` (#145); decorators lazy-import `joblib`; io lazy-imports `flask` (#441); LazyGroup tolerant of optional-dep leaks (#279).

## [2.21.0] - 2026-02-27

### Added
- **Media classify**: Add graphviz (.dot, .gv) and .mermaid extensions to media type detection
- **MCP handlers**: Project handler improvements

## [2.19.3] - 2026-02-24

### Added
- **`scitex.git.ls_remote()`**: Get remote ref commit hash via `git ls-remote`
- **`scitex.git.get_head_hash()`**: Get local repo HEAD commit hash
- **Smart template cache**: Validates cache by comparing local vs remote commit hashes; auto-invalidates stale cache

## [2.19.0] - 2026-02-22

### Added
- **`build_from_dois()`**: Build citation networks from multiple seed DOIs with batch scoring
- **`build_from_query()`**: Build citation networks from text queries via local DB search
- **Batch SQL optimization**: `get_combined_similarity_scores_batch()` — O(4) queries instead of O(4N)
- **HTTP parallel batch**: `ThreadPoolExecutor` parallelism for HTTP-mode batch scoring (up to 20 workers)
- **`is_seed` flag**: PaperNode now tracks whether it's a seed paper
- **`seed_dois` field**: CitationGraph stores all seed DOIs for multi-seed graphs

## [Unreleased]

### Changed
- **Module Refactoring**: Cleaned up root-level namespace, moved items to appropriate modules
  - `INJECTED` sentinel → `scitex.session.INJECTED` (backward-compatible with deprecation warning)
  - `show_install_guide()` → `scitex.dev.show_install_guide()` (backward-compatible with deprecation warning)
  - `Diagram` class → `scitex.diagram.Diagram` (backward-compatible with deprecation warning)
  - `ci()` (confidence interval) → `scitex.stats.descriptive.ci` (also available via `stx.gen.ci`)

### Added
- **New Lazy Modules**: Added missing modules to root namespace
  - `introspect`, `sh`, `os`, `cv`, `ui`, `git`, `schema`, `canvas`, `security`, `benchmark`, `bridge`, `browser`, `compat`, `cli`

### Migration Map

| Before (Deprecated)          | After (Recommended)              |
|------------------------------|----------------------------------|
| `stx.INJECTED`               | `stx.session.INJECTED`           |
| `stx.show_install_guide()`   | `stx.dev.show_install_guide()`   |
| `stx.Diagram`                | `stx.diagram.Diagram`            |
| `stx.gen.ci()`               | `stx.stats.descriptive.ci()`     |
| `stx.gen.inspect_module()`   | `stx.introspect.inspect_module()`|
| `stx.gen.check_host()`       | `stx.os.check_host()`            |
| `stx.gen.is_host()`          | `stx.os.is_host()`               |
| `stx.gen.verify_host()`      | `stx.os.verify_host()`           |
| `stx.gen.detect_environment()`| `stx.context.detect_environment()`|
| `stx.gen.is_notebook()`      | `stx.context.is_notebook()`      |
| `stx.gen.is_script()`        | `stx.context.is_script()`        |
| `stx.gen.get_notebook_path()`| `stx.context.get_notebook_path()`|
| `stx.gen.run_shellcommand()` | `stx.sh.run_shellcommand()`      |
| `stx.gen.run_shellscript()`  | `stx.sh.run_shellscript()`       |
| `stx.gen.title_case()`       | `stx.str.title_case()`           |

## [2.14.0] - 2026-01-15

### Added
- **Unified MCP Server**: Single FastMCP server with 106 tools across 10 modules
  - `scitex mcp list`: List all tools with column-aligned output
  - `scitex mcp doctor`: Check server health and configuration
  - `scitex mcp serve`: Start server (stdio/sse/http transports)
  - `scitex mcp help-recursive`: Show help for all MCP commands
- **Scholar Module**: Expanded from 5 to 23 MCP tools
  - Added: enrich_bibtex, download_pdf, download_pdfs_batch, parse_bibtex
  - Added: validate_pdfs, resolve_openurls, authenticate, check_auth_status
  - Added: logout, export_papers, add_papers_to_project, parse_pdf_content
  - Added job handlers: fetch_papers, list_jobs, get_job_status, start_job, cancel_job, get_job_result
- **MCP CLI Tests**: 10 new tests for mcp CLI commands

### Changed
- **MCP Architecture**: Consolidated into `_mcp_tools/` subpackage
- **Test Naming**: Renamed MCP tests to module-prefixed convention (e.g., `test_audio_handlers.py`)

### Removed
- Legacy module-specific MCP files (consolidated into unified server)

### Fixed
- Release workflow: Simplified version check (pyproject.toml only)
- Gitignore: Added `script_out/`, `.monitor_repository.sh.log`

## [2.13.0] - 2026-01-08

### Changed
- **Renamed `rng_manager` → `rng`**: Shorter, NumPy-aligned naming convention
  - `stx.session.start()` now returns `rng` instead of `rng_manager`
  - All examples, docs, and tests updated to use new naming
- **MCP Servers**: Added graceful dependency handling with `MCP_AVAILABLE` flag
  - Servers now provide helpful installation instructions when `mcp` package missing

### Added
- **GitHub Actions**: Install time benchmark workflow with GitHub Pages deployment
  - Dynamic shields.io badges for all modules at `badges/<module>.json`
  - Weekly scheduled benchmarks and release-triggered runs
- **README**: Per-module install time badges in all module tables

### Fixed
- **README**: Removed stray `</details>` tag, fixed `stx.io.load` example

## [2.12.0] - 2026-01-08

### Added
- **MCP Servers**: Integrated MCP (Model Context Protocol) servers for LLM integration
  - `scholar`: Literature management with BibTeX operations, DOI resolution (11 tools)
  - `stats`: Statistical testing with auto-recommendation, power analysis (10 tools)
  - `template`: Project scaffolding from templates (4 tools)
  - `plt`: Publication-quality plotting with style management (6 tools)
  - `canvas`: Multi-panel figure composition (7 tools)
  - `diagram`: Paper-optimized diagram generation with Mermaid/Graphviz (7 tools)
- **CLI Commands**: 7 new CLI command groups (113 new tests)
  - `audio`: Text-to-speech (speak, backends, check, stop)
  - `capture`: Screenshot/monitoring (snap, start, stop, gif, info, window)
  - `repro`: Reproducibility tools (gen-id, gen-timestamp, hash, seed)
  - `resource`: System monitoring (specs, usage, monitor)
  - `stats`: Statistical analysis (recommend, describe, save, load, tests)
  - `template`: Project scaffolding (list, clone, info)
  - `tex`: LaTeX operations (compile, preview, to-vec, check)
- **Web Module**: New `download_images` function for batch image downloading with size filtering

### Removed
- **Obsolete MCP Servers**: Removed standalone `src/mcp_servers/` directory (18 servers, ~44K lines)
  - Replaced by integrated module structure at `src/scitex/<module>/mcp_server.py`

### Changed
- MCP server entry points now follow pattern: `scitex-<module>` (e.g., `scitex-scholar`, `scitex-stats`)

## [2.11.0] - 2026-01-08

### Breaking Changes
- **Removed Modules**: Deprecated `fig`, `fts`, and `compat` modules have been removed
- **Canvas API**: `position`/`size` parameters renamed to `xy_mm`/`size_mm` for clarity

### Changed
- Removed legacy `Pltz*` aliases and terminology
- Reorganized maintenance scripts into `dependencies/` directory
- Simplified path module implementations
- Added installation time benchmark scripts

### Documentation
- Updated README with uv recommendations
- Consolidated visualization documentation into `docs/visualization/`

## [2.10.3] - 2026-01-06

### Fixed
- **Dependency**: Add direct `llvmlite>=0.39.0` constraint to force Python 3.11+ compatible version
  - `umap-learn>=0.5.4` alone was insufficient; `pynndescent` still pulled old `llvmlite==0.36.0`

## [2.10.2] - 2026-01-06

### Fixed
- **Dependency**: Pin `umap-learn>=0.5.4` for Python 3.11+ compatibility (llvmlite issue)

## [2.10.1] - 2026-01-06

### Fixed
- **Documentation**: Updated README to recommend `scitex[all]` as primary installation

## [2.10.0] - 2026-01-05

### Added
- **CI/CD Infrastructure**: Separate workflow files for all 41 modules
- **Datetime Module**: New `datetime` module with `dt` alias for time operations
- **Comprehensive Test Suites**: Major test improvements across modules
  - AI module: 577 tests passing
  - NN module: 498 tests passing
  - IO module: 506 tests passing
  - Writer module: 414 tests (expanded from 276)
  - CLI module: 201 tests
  - SH module: 149 tests
  - Scholar module: Core and storage tests

### Changed
- **License**: Updated to AGPL-3.0
- Updated README with improved installation section
- Reorganized project structure (removed unused externals directory)

### Fixed
- HTML tag order and markdown link syntax in README
- DSP module test failures (reduced from 154 to 78)
- Resource module test failures and source bugs
- Repro module JAX circular import bug
- Web module tests and source bugs
- Gen module tests improvements

### Security
- Added .env.zenrows to .gitignore to prevent credential commits

## [2.9.0] - 2025-12-28

### Added
- **FTS Bundle System**: New node kinds for annotations and images
  - `text` kind for text annotations with fontsize, fontweight, alignment
  - `shape` kind for shapes (rectangle, ellipse, arrow, line) with styling
  - `image` kind for embedded images
- **Node Categories**: Clear categorization of node kinds
  - DATA_LEAF_KINDS: plot, table, stats (require payload data files)
  - ANNOTATION_LEAF_KINDS: text, shape (no payload required)
  - IMAGE_LEAF_KINDS: image (require payload image file)
  - COMPOSITE_KINDS: figure (contain children)
- **Theme Enhancements**: FigureTitle and Caption dataclasses for attribute access
- **Matplotlib Analysis Tools**: Signature analysis tools in `dev/plt/mpl/`
- **CI/CD Improvements**: Added module-specific coverage targets

### Changed
- Reorganized demo plotters to `dev/plt/demo_plotters/` subdirectory
- Updated FTS examples to use new `kind` attribute instead of `type`
- Theme figure_title and caption now use dataclass attribute access

### Fixed
- Various import and attribute access fixes across modules
- Stats module now has optional torch dependency with numpy fallback

### Removed
- Deprecated VIS planning documentation (now in .gitignore)

## [2.8.1] - 2025-12-27

### Changed
- Made torch optional in stats module with numpy fallback
- Added cross-process FIFO queue for MCP audio server

## [2.8.0] - 2025-12-20

### Added
- FTS bundle examples
- Updated existing examples for FTS compatibility
- Tests for FTS refactoring

### Changed
- Core modules updated for FTS integration
- Consolidated error and warning classes in logging module
