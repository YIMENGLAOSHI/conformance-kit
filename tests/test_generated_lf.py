# -*- coding: utf-8 -*-
"""生成物一律 LF：Windows 上最容易漏的一行 newline。

这条测试针对的是"同一个 bug 第三次出现"：drug-line 的证据文件、TOE-SYLVA 的探针输出，
现在轮到本仓的报表生成器。只要有人再写 open(..., "w") 不带 newline，这里就红。
"""

from __future__ import annotations

import importlib.util
import os

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _load_tool():
    spec = importlib.util.spec_from_file_location(
        "build_tables_lf", os.path.join(REPO_ROOT, "tools", "build_tables.py")
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_write_text_uses_lf_only(tmp_path):
    tool = _load_tool()
    target = tmp_path / "report.md"
    tool._write_text(str(target), "第一行\n第二行\n")
    raw = target.read_bytes()
    assert b"\r" not in raw, "生成物里出现 CR：Windows 上会把 \\n 写成 \\r\\n"
    assert raw.endswith(b"\n")


def test_generated_reports_in_tree_are_lf():
    """仓库里已提交的报表本身必须是 LF（blob 层面）。"""
    import subprocess

    reports = os.path.join(REPO_ROOT, "reports")
    if not os.path.isdir(reports):
        return
    for name in sorted(os.listdir(reports)):
        path = os.path.join(reports, name)
        if not os.path.isfile(path):
            continue
        proc = subprocess.run(
            ["git", "-C", REPO_ROOT, "cat-file", "-p", "HEAD:reports/%s" % name],
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
        )
        if proc.returncode != 0:
            continue
        assert b"\r\n" not in proc.stdout, "reports/%s 的 blob 里有 CRLF" % name
