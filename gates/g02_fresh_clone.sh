#!/bin/sh
# G02. Fresh clone of the gates branch, fresh virtual environment from requirements.txt alone
# (plus pytest), unit tests; then the same tests with no C compiler on the path.
# Pass lines (fixed before the run):
#   1. the requirements install in a new environment;
#   2. all unit tests pass in the fresh clone (so no test reads a file that is not in git);
#   3. with no compiler, every test either passes or is skipped with a reason; none errors.
set -u
BRANCH=${1:-claude/project-thread-06d4ce}
WORK=${TMPDIR:-/tmp}/g02
rm -rf "$WORK"; mkdir -p "$WORK"
cd "$WORK"
git clone -q --branch "$BRANCH" --single-branch https://github.com/haidaara/Prjct-Q-Crstl.git tree 2>&1 | tail -2
cd tree
python -m venv "$WORK/venv" && . "$WORK/venv/bin/activate"
pip install -q -r requirements.txt pytest > "$WORK/pip.log" 2>&1
echo "1. requirements install: exit $?"; tail -3 "$WORK/pip.log"
python -c "import numpy, scipy; print('numpy', numpy.__version__, 'scipy', scipy.__version__)"
export OMP_NUM_THREADS=1
python -m pytest -q -p no:cacheprovider 2>&1 | tail -6
echo "2. fresh clone tests done"
mkdir -p "$WORK/nocc"
for c in cc gcc clang; do printf '#!/bin/sh\necho "no compiler in this test" >&2\nexit 127\n' > "$WORK/nocc/$c"; chmod +x "$WORK/nocc/$c"; done
rm -rf src/sampler/fast/_build
PATH="$WORK/nocc:$PATH" python -m pytest -q -p no:cacheprovider -rs 2>&1 | tail -25
echo "3. no-compiler tests done"
