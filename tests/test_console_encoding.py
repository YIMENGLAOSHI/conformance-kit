"""非 UTF-8 控制台的回归：中文输出不得把"一致"变成"漂移"。

Windows 上 ``sys.stdout`` 默认是控制台代码页（cp936 / cp1252）。工具若直接
``print`` 中文表体，会 ``UnicodeEncodeError`` 崩在最后一行，退出码非 0，
调用方（CI、``test_docs_consistency``）就会把"表体一致"误判成"表体漂移"。
本用例把 ``PYTHONIOENCODING`` 钉成 cp1252 复现该环境，断言工具仍然正常退出。
"""

from __future__ import annotations

import os
import subprocess
import sys

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _run(script: str, *flags: str, encoding: str = "cp1252"):
    env = dict(os.environ, PYTHONIOENCODING=encoding)
    env.pop("PYTHONPATH", None)
    return subprocess.run(
        [sys.executable, os.path.join(REPO_ROOT, "tools", script), *flags],
        capture_output=True,
        env=env,
        cwd=REPO_ROOT,
        timeout=180,
    )


def test_build_tables_check_survives_non_utf8_stdout():
    proc = _run("build_tables.py", "--check")
    stderr = proc.stderr.decode("utf-8", "replace")
    assert proc.returncode == 0, "控制台编码 cp1252 下崩溃（rc=%d）：\n%s" % (proc.returncode, stderr[-1200:])


def test_verify_samples_survives_non_utf8_stdout():
    proc = _run("verify_samples.py")
    stderr = proc.stderr.decode("utf-8", "replace")
    assert proc.returncode == 0, "控制台编码 cp1252 下崩溃（rc=%d）：\n%s" % (proc.returncode, stderr[-1200:])
