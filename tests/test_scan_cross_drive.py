# -*- coding: utf-8 -*-
"""Windows 上跨盘符扫描的回归用例。

`os.path.relpath` 在 ntpath 上跨盘符会抛 ValueError（'path is on mount C:, start on
mount D:'）——CI 的 Windows 作业把这条真打出来了。扫描根本来就可以在别的盘，
不该因此崩。
"""

from __future__ import annotations

import importlib.util
import os

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _load_tool():
    spec = importlib.util.spec_from_file_location(
        "verify_citations_xdrive", os.path.join(REPO_ROOT, "tools", "verify_citations.py")
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_scan_survives_relpath_valueerror(tmp_path, monkeypatch, capsys):
    tool = _load_tool()
    stray = "e" * 64
    (tmp_path / "doc.md").write_text("结果 `%s`\n" % stray, encoding="utf-8")

    def boom(path, start=None):
        raise ValueError("path is on mount 'C:', start on mount 'D:'")

    monkeypatch.setattr(tool.os.path, "relpath", boom)
    doc = {
        "schema": "conformance-kit/citations/1",
        "citations": [],
        "external": [],
    }
    code = tool.scan(doc, [str(tmp_path)], quiet=False)
    out = capsys.readouterr().out
    assert code == 1
    assert stray in out
    assert "unregistered=1" in out
