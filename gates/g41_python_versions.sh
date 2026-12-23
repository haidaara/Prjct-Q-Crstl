#!/bin/sh
# G41 (part run in the cloud container). Unit tests on two other Python versions (3.11, 3.12), each
# in a fresh virtual environment from requirements.txt alone (plus pytest), on a fresh clone of the
# branch given. The run on haidar's Windows computer is NOT part of this script: it needs haidar's
# go-ahead (gate plan, decisions) and is left for later.
# Pass line (fixed before the run): all tests pass on each version, or compiled parts skip cleanly.
set -u
BRANCH=${1:-claude/project-thread-bq7nlg}
for PY in python3.11 python3.12; do
  WORK=${TMPDIR:-/tmp}/g41/$PY
  rm -rf "$WORK"; mkdir -p "$WORK"; cd "$WORK"
  git clone -q --branch "$BRANCH" --single-branch https://github.com/haidaara/Prjct-Q-Crstl.git tree
  cd tree
  $PY -m venv "$WORK/venv" && . "$WORK/venv/bin/activate"
  pip install -q -r requirements.txt pytest > "$WORK/pip.log" 2>&1
  echo "$PY install exit $?"; python --version
  python -c "import numpy, scipy; print('numpy', numpy.__version__, 'scipy', scipy.__version__)"
  OMP_NUM_THREADS=1 python -m pytest -q -p no:cacheprovider 2>&1 | tail -4
  echo "$PY done"
  deactivate
done
