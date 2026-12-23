"""The build of the kernels. Door fix 8: workers that build at the same moment do not disturb each
other. The Windows path: a broken compiler is passed over, a missing one is named."""

import multiprocessing
import os
import shutil
import sys

import pytest

import src.sampler.fast as fast
import src.sampler.fast.open as fast_open

pytestmark = pytest.mark.skipif(not fast.available(), reason="needs a C compiler")


def _load(module, barrier, queue):
    module._LIB = None
    barrier.wait()
    try:
        module.library()
        queue.put("ok")
    except Exception as error:  # noqa: BLE001 - the kind of failure is the result
        queue.put(type(error).__name__)


@pytest.mark.skipif(not hasattr(os, "fork"), reason="needs fork")
@pytest.mark.parametrize("module", [fast, fast_open])
def test_forked_workers_build_at_once(module, tmp_path, monkeypatch):
    source = tmp_path / module.SOURCE.name
    shutil.copy(module.SOURCE, source)
    monkeypatch.setattr(module, "SOURCE", source)
    monkeypatch.setattr(module, "HERE", tmp_path)
    context = multiprocessing.get_context("fork")
    for _ in range(2):          # before the fix nearly every round failed
        shutil.rmtree(tmp_path / "_build", ignore_errors=True)
        barrier, queue = context.Barrier(4), context.Queue()
        workers = [context.Process(target=_load, args=(module, barrier, queue)) for _ in range(4)]
        for w in workers:
            w.start()
        results = [queue.get(timeout=120) for _ in workers]
        for w in workers:
            w.join()
        assert results == ["ok"] * 4
        assert [f.suffix for f in (tmp_path / "_build").iterdir()] == [".so"]      # nothing left over


def _windows(monkeypatch, tmp_path, commands):
    """Take the Windows path of the build on this machine, with the given compile commands."""
    monkeypatch.setattr(fast, "WINDOWS", True)
    monkeypatch.setattr(fast, "_windows_commands", lambda: commands)
    shutil.copy(fast.SOURCE, tmp_path / "kernel.c")
    return tmp_path / "kernel.c"


@pytest.mark.skipif(shutil.which("cc") is None or os.name == "nt", reason="uses the Linux cc")
def test_windows_build_passes_over_a_broken_compiler_and_leaves_no_side_files(monkeypatch, tmp_path):
    source = _windows(monkeypatch, tmp_path, [[sys.executable, "-c", "raise SystemExit(1)"],
                                              ["cc", "-O2", "-shared", "-fPIC"]])
    target = fast.build_library(source, "kernel")
    assert target.suffix == ".dll"
    assert list((tmp_path / "_build").iterdir()) == [target]


def test_without_a_compiler_the_error_says_what_to_install(monkeypatch, tmp_path):
    source = _windows(monkeypatch, tmp_path, [])
    with pytest.raises(fast.NoCompiler, match="pip install ziglang"):
        fast.build_library(source, "kernel")
    assert list((tmp_path / "_build").iterdir()) == []
