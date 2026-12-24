#!/usr/bin/env bash
# Whole artifacts are built and imported in the existing qualified SIF Python.
set -euo pipefail
V="${1:-3.12}"
case "$V" in 3.11|3.12|3.13) ;; *) exit 1;; esac
PY="/opt/venv-$V/bin/python"
test -x "$PY"
: "${RELEASE_TAG:?}" "${RELEASE_COMMIT:?}" "${GITHUB_RUN_ID:?}" "${GITHUB_RUN_ATTEMPT:?}"
"$PY" -I -S -B .github/ci/release-identity.py check-source --tag "$RELEASE_TAG" --commit "$RELEASE_COMMIT"
export LC_ALL=C.UTF-8 LANG=C.UTF-8
SCRATCH_PREFIX="/tmp/build-scitex-$GITHUB_RUN_ID-$GITHUB_RUN_ATTEMPT-$V-"

# BEGIN owned temporary-root lifecycle
OWNED_TMPDIR=""
OWNED_TMP_ID=""
OWNED_CHILD_PID=""
OWNED_CHILD_GROUP=""
OWNED_CHILD_BIRTH=""

owned_birth() {
    local line
    IFS= read -r line < "/proc/$1/stat" || return 1
    line="${line##*) }"
    set -- $line
    printf '%s' "${20}"
}

cleanup_owned_tmp() {
    local result=$? cleanup_result=0 current_id='' attempt=0 reason='' signal=''
    trap - EXIT INT TERM
    unset MINTED
    # Reaping the body alone is insufficient when a descendant remains.
    # The retained group must disappear before removing its scratch.
    if [[ -n "$OWNED_CHILD_GROUP" ]]; then
        for attempt in {1..40}; do
            kill -0 -- "-$OWNED_CHILD_GROUP" 2>/dev/null || break
            sleep 0.05
        done
        # A descendant that outlives a finished body (slow exit on a loaded
        # host, #439) is named, then stopped. While any member lives, the
        # kernel cannot give this group id to an unrelated process.
        for signal in TERM KILL; do
            kill -0 -- "-$OWNED_CHILD_GROUP" 2>/dev/null || break
            echo "::warning::processes left after the body finished; sending $signal" >&2
            ps -o pid=,etime=,args= -g "$OWNED_CHILD_GROUP" 2>/dev/null | cut -c1-200 >&2 || true
            kill -s "$signal" -- "-$OWNED_CHILD_GROUP" 2>/dev/null || true
            for attempt in {1..200}; do
                kill -0 -- "-$OWNED_CHILD_GROUP" 2>/dev/null || break
                sleep 0.05
            done
        done
        if kill -0 -- "-$OWNED_CHILD_GROUP" 2>/dev/null; then
            echo "::error::owned child group remains; temporary cleanup refused" >&2
            cleanup_result=1
        fi
    fi
    if [ -n "$OWNED_TMPDIR" ]; then
        current_id="$(stat -c '%d:%i:%u:%a' -- "$OWNED_TMPDIR" 2>/dev/null)" || cleanup_result=1
        if [ "$cleanup_result" -eq 0 ] && [ ! -L "$OWNED_TMPDIR" ] && [ -d "$OWNED_TMPDIR" ] &&
           [ -n "$OWNED_TMP_ID" ] && [ "$current_id" = "$OWNED_TMP_ID" ]; then
            /usr/bin/timeout --signal=TERM --kill-after=5s 300s \
                /usr/bin/rm -rf --one-file-system -- "$OWNED_TMPDIR" || cleanup_result=$?
        else
            cleanup_result=1
            # Name the refusal, so the next leaked scratch can be diagnosed.
            if [ -L "$OWNED_TMPDIR" ]; then reason='root is a symlink'
            elif [ ! -d "$OWNED_TMPDIR" ]; then reason='root is not a directory'
            elif [ "$current_id" != "$OWNED_TMP_ID" ]; then
                reason="identity changed ($OWNED_TMP_ID -> ${current_id:-unreadable})"
            else reason='owned child group remains'
            fi
        fi
        if [ "$cleanup_result" -ne 0 ]; then
            echo "::error::owned temporary cleanup refused or failed: ${reason:-rm exited $cleanup_result} ($OWNED_TMPDIR)" >&2
            [ "$result" -ne 0 ] || result=1
        fi
    fi
    exit "$result"
}

terminate_owned_child() {
    local signal="$1" status="$2" watchdog=""
    trap '' INT TERM
    if [[ -n "$OWNED_CHILD_PID" && "$OWNED_CHILD_BIRTH" =~ ^[0-9]+$ ]] \
        && [[ "$(owned_birth "$OWNED_CHILD_PID" 2>/dev/null || true)" == "$OWNED_CHILD_BIRTH" ]]; then
        kill -s "$signal" -- "-$OWNED_CHILD_PID" 2>/dev/null || true
        # The watchdog checks this exact child's kernel birth before signalling
        # its group, then is reaped by the owning shell on either outcome.
        (
            sleep 2
            if [[ "$OWNED_CHILD_BIRTH" =~ ^[0-9]+$ ]] && [[ "$(owned_birth "$OWNED_CHILD_PID" 2>/dev/null || true)" == "$OWNED_CHILD_BIRTH" ]]; then
                kill -KILL -- "-$OWNED_CHILD_PID" 2>/dev/null || true
            fi
        ) &
        watchdog=$!
        wait "$OWNED_CHILD_PID" 2>/dev/null || true
        kill -TERM -- "-$watchdog" 2>/dev/null || true
        wait "$watchdog" 2>/dev/null || true
    fi
    exit "$status"
}

trap cleanup_owned_tmp EXIT
trap 'terminate_owned_child INT 130' INT
trap 'terminate_owned_child TERM 143' TERM

run_owned_body() {
    local status=0
    # Bash job control creates a group for exactly this owned body, so a
    # termination targets its descendants rather than the runner's group.
    set -m
    (
        set +m
        trap 'unset MINTED' EXIT
        # Keep this exact group leader alive through the watchdog window.
        # Foreground descendants retain their ordinary signal dispositions.
        trap 'unset MINTED; sleep 3' INT TERM
        driver_body
    ) &
    OWNED_CHILD_PID=$!
    OWNED_CHILD_GROUP="$OWNED_CHILD_PID"
    OWNED_CHILD_BIRTH="$(owned_birth "$OWNED_CHILD_PID" 2>/dev/null || true)"
    wait "$OWNED_CHILD_PID" || status=$?
    OWNED_CHILD_PID=""
    return "$status"
}
# END owned temporary-root lifecycle

OWNED_TMPDIR="$(/usr/bin/mktemp -d "${SCRATCH_PREFIX}XXXXXX")"
readonly OWNED_TMPDIR
suffix="${OWNED_TMPDIR#"$SCRATCH_PREFIX"}"
[[ "$OWNED_TMPDIR" = "$SCRATCH_PREFIX"* && "$suffix" =~ ^[[:alnum:]]{6}$ ]]
[ "${OWNED_TMPDIR%/*}" = /tmp ] && [ ! -L "$OWNED_TMPDIR" ] && [ -d "$OWNED_TMPDIR" ]
OWNED_TMP_ID="$(stat -c '%d:%i:%u:%a' -- "$OWNED_TMPDIR")"
[ "${OWNED_TMP_ID##*:}" = 700 ]
[ "$(stat -c '%u' -- "$OWNED_TMPDIR")" = "$(id -u)" ]
readonly OWNED_TMP_ID
export TMPDIR="$OWNED_TMPDIR"

driver_body() {
export TMPDIR UV_CACHE_DIR="$TMPDIR/uv-cache" XDG_CACHE_HOME="$TMPDIR"
mkdir "$TMPDIR/site" "$TMPDIR/wheel-site"
unset VIRTUAL_ENV PYTHONHOME PYTHONPATH || true
export PATH="/opt/venv-$V/bin:$PATH"
command -v uv >/dev/null
# The reviewed project declares hatchling as its sole PEP517 backend. Install
# the complete frontend/backend normally into an exclusive target, then build
# from the sdist without creating another virtual environment.
"$PY" -c 'import tomllib; x=tomllib.load(open("pyproject.toml","rb")); assert x["build-system"] == {"requires":["hatchling"],"build-backend":"hatchling.build"}'
# Pin the reviewed producer: the last published umbrella (2.30.8) came from
# Hatchling 1.30.1. Hatchling 1.33 emits Metadata-Version 2.5, which
# release-identity.py refuses (it admits 2.1-2.4), so an unpinned backend
# would break the release at write-proof.
uv pip install --python "$PY" --target="$TMPDIR/site" build "hatchling==1.30.1"
# In-wheel Sphinx docs bundle (scitex-dev PS-121), built here at release time
# and never committed: the scitex-cards release pattern. It is rendered AFTER
# the clean-source check, in owned scratch (venv, doctrees and HTML all live
# under $TMPDIR), then copied into the gitignored src/scitex/_sphinx_html/ that
# pyproject.toml's sdist and wheel `artifacts` carry. A missing index.html
# fails here; release-identity.py additionally refuses a docs-less wheel.
DOCS_DIR=src/scitex/_sphinx_html
[ ! -e "$DOCS_DIR" ] && [ ! -L "$DOCS_DIR" ] || { echo "::error::stale docs bundle refused"; exit 1; }
uv venv --quiet --python "$PY" "$TMPDIR/docs-venv"
uv pip install --python "$TMPDIR/docs-venv/bin/python" -e ".[docs]" -r docs/sphinx/requirements.txt
"$TMPDIR/docs-venv/bin/sphinx-build" -b html -d "$TMPDIR/docs-doctrees" docs/sphinx "$TMPDIR/docs-html"
rm -f -- "$TMPDIR/docs-html/.buildinfo"
[ -f "$TMPDIR/docs-html/index.html" ] || { echo "::error::sphinx produced no index.html; the wheel would ship without docs"; exit 1; }
cp -R -- "$TMPDIR/docs-html" "$DOCS_DIR"
export PYTHONPATH="$TMPDIR/site"
[ ! -e dist ] && [ ! -L dist ] || { echo "::error::stale release output refused"; exit 1; }
"$PY" -m build --no-isolation --outdir dist
WHEELS=(dist/*.whl)
[ "${#WHEELS[@]}" -eq 1 ] && [ -f "${WHEELS[0]}" ]
# Assert on the BUILT archives, not the working tree: a correct sphinx build
# plus a wrong `artifacts` list would otherwise yield a green, docs-less wheel.
"$PY" -I -S -B .github/ci/release_docs_bundle.py "${WHEELS[0]}" dist/*.tar.gz
# Resolve the actual wheel's full runtime dependencies into a fresh target.
# -I -S keeps both the source checkout and baked site-packages out of imports.
uv pip install --python "$PY" --target="$TMPDIR/wheel-site" "${WHEELS[0]}"
"$PY" -I -S - "$TMPDIR/wheel-site" <<'PY'
from pathlib import Path
import importlib
import sys
site=Path(sys.argv[1]).resolve()
sys.path.insert(0,str(site))
umbrella = importlib.import_module("scitex")
cli = importlib.import_module("scitex.cli")
assert Path(umbrella.__file__).resolve().is_relative_to(site)
assert Path(cli.__file__).resolve().is_relative_to(site)
assert umbrella.__version__ == __import__("os").environ["RELEASE_TAG"][1:]
print("Actual isolated whole-wheel umbrella and CLI origins passed")
PY
"$PY" -I -S -B .github/ci/release-identity.py write-proof --tag "$RELEASE_TAG" --commit "$RELEASE_COMMIT"
}

run_owned_body
