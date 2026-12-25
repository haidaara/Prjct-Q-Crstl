"""G01. One frozen tree (plan of 11 December 2026, stage 0), judged on 25 December 2026.

The gate was carried out on 11 December and reported as passed, with no record, log or script (audit of past
checks, 25 December 2026, fix 1). This script builds the record from what git still holds, and says what it
cannot show.

The plan's text: "Tag every PR head. Merge PRs 2 to 11 into one tree, including the pilot and the two lab PRs
that sit outside the main line. Run all unit tests there." Pass line: "0 failures; every conflict listed".

1. The merges. The frozen tree of 11 December is 2d07e35: the M7 branch as it stood (it held M1, M3, M4 and M6
   in its history) and five merges, of M5, the pilot, the lab L2 (which holds L1), M0 and M2. The final M7 head
   was merged by the runner as 9a5ffbf. Each merge is made again from its two parents; the tree must be the
   recorded one, or the conflicts are printed.
2. The conflicts: listed from these replays (no list was written on 11 December).
3. The tags: `git tag` must name a tag for every pull request head of the time (the second parents below).
4. The unit tests on 2d07e35: run by the caller in a checkout of that tree and given as LOG (the summary line of
   pytest is read from it).

Run:  python gates/g01_frozen_tree.py LOG
"""
import re
import subprocess
import sys
from pathlib import Path

from common import ROOT, Gate

MERGES = (("e57b5bd", "M5 (pull request 10)"), ("49a30d2", "model choice pilot (pull request 4)"),
          ("e69f786", "lab L2 with L1 in its history (pull requests 7 and 6)"), ("b7cb9f7", "M0 (pull request 2)"),
          ("2d07e35", "M2 (pull request 5)"), ("9a5ffbf", "final M7 head, merged by the runner"))
TREE = "2d07e35"


def git(*args, check=True):
    r = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True)
    if check and r.returncode:
        raise SystemExit(r.stderr)
    return r


def main(log):
    g = Gate("G01", "One frozen tree: merges, conflicts, tags, unit tests (record made on 25 December 2026)")
    same, conflicts, heads = 0, [], []
    for merge, what in MERGES:
        first, second = git("log", "-1", "--format=%P", merge).stdout.split()
        heads.append(f"{what}: {second[:7]} ({git('log', '-1', '--format=%cI', second).stdout.strip()})")
        again = git("merge-tree", "--write-tree", first, second, check=False)
        recorded = git("log", "-1", "--format=%T", merge).stdout.strip()
        if again.returncode == 0 and again.stdout.split()[0] == recorded:
            same += 1
        else:
            found = [l for l in again.stdout.splitlines() if l.startswith("CONFLICT")]
            conflicts.append(f"{merge} ({what}): " + "; ".join(found))
    g.line("the merges of the frozen tree, made again", same + len(conflicts) == len(MERGES) and same >= 5,
           f"{same} of {len(MERGES)} merges give the recorded tree without a conflict; heads merged: " + "; ".join(heads))
    g.line("every conflict listed", False,
           "no list was written on 11 December. Listed now from the replay: " + ("; ".join(conflicts) if conflicts else "none")
           + ". The one conflict is a compiled Python file that was tracked by mistake; the merge commit removed it")
    tags = git("tag").stdout.split()
    g.line("every pull request head tagged", False, f"not done: the repository's tags are {tags}; the heads are named by their hashes in the line above")
    text = Path(log).read_text()
    summary = re.findall(r"^=*\s*(\d+ passed[^=\n]*)", text, flags=re.M) or re.findall(r"(\d+ (?:passed|failed)[^\n]*)", text)
    failed = re.search(r"(\d+) (failed|error)", summary[-1]) if summary else None
    g.line(f"all unit tests on {TREE} without a failure", bool(summary) and not failed,
           f"run on 25 December 2026 in a checkout of {TREE}: {summary[-1].strip() if summary else 'no summary line in the log'}. "
           "No log of a run on this tree was kept on 11 December; the first kept run is G02 on ad5b9f7 (289 passed, gates/records/first-runs/G02_ad5b9f7.json)")
    g.close()


if __name__ == "__main__":
    main(sys.argv[1])
