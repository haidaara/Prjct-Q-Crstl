"""Door fix 8: workers that build a kernel at the same moment do not disturb each other."""

import multiprocessing
import os
import shutil

import pytest

import src.sampler.fast as fast
import src.sampler.fast.open as fast_open

pytestmark = [pytest.mark.skipif(not fast.available(), reason="needs a C compiler"),
              pytest.mark.skipif(not hasattr(os, "fork"), reason="needs fork")]


def _load(module, barrier, queue):
    module._LIB = None
    barrier.wait()
    try:
        module.library()
        queue.put("ok")
    except Exception as error:  # noqa: BLE001 - the kind of failure is the result
        queue.put(type(error).__name__)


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
