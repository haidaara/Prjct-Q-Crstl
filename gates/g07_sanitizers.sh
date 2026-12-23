#!/bin/sh
# G07. Build both C kernels with the address and undefined-behaviour sanitizers and with all
# warnings, in a copy of the tree, then run the unit tests of the compiled code and the random
# driver. Pass line (fixed before the run): no sanitizer report, no compiler warning, tests and
# driver pass. Usage: sh gates/g07_sanitizers.sh [attempts per kernel, default 1e8]
set -u
ROOT=$(cd "$(dirname "$0")/.." && pwd)
WORK=${TMPDIR:-/tmp}/g07_tree
rm -rf "$WORK"; mkdir -p "$WORK/bin"
cp -r "$ROOT/src" "$ROOT/tests" "$ROOT/gates" "$ROOT/scripts" "$ROOT/pytest.ini" "$WORK/"
[ -d "$ROOT/data" ] && ln -s "$ROOT/data" "$WORK/data"
rm -rf "$WORK/src/sampler/fast/_build"
cat > "$WORK/bin/cc" <<'WRAP'
#!/bin/sh
exec gcc -g -fsanitize=address,undefined -fno-sanitize-recover=all -fno-omit-frame-pointer "$@"
WRAP
chmod +x "$WORK/bin/cc"
echo "== warnings (gcc and clang, -Wall -Wextra -Wconversion off)"
W=0
for c in gcc clang; do for f in kernel.c kernel_open.c; do
  $c -O2 -Wall -Wextra -Wshadow -fsyntax-only "$ROOT/src/sampler/fast/$f" 2> "$WORK/warn_${c}_$f.txt"
  n=$(grep -c "warning\|error" "$WORK/warn_${c}_$f.txt"); echo "$c $f: $n warnings"; W=$((W + n))
  [ "$n" -gt 0 ] && head -12 "$WORK/warn_${c}_$f.txt"
done; done
export PATH="$WORK/bin:$PATH" LD_PRELOAD=$(gcc -print-file-name=libasan.so)
export ASAN_OPTIONS=detect_leaks=0:abort_on_error=1 UBSAN_OPTIONS=halt_on_error=1:print_stacktrace=1 OMP_NUM_THREADS=1
cd "$WORK"
echo "== unit tests of the compiled code under the sanitizers"
python -m pytest -q -x tests/m5 tests/m6 tests/m7 -p no:cacheprovider 2>&1 | tail -4
T=$?
echo "== random driver under the sanitizers"
cd gates && python g07_kernel_fuzz.py "${1:-1e8}" 2>&1 | tail -6
cp records/G07.json "$ROOT/gates/records/G07.json" 2>/dev/null
echo "warnings=$W"
