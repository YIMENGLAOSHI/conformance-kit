# -*- coding: utf-8 -*-
"""每个工具在"非 UTF-8 控制台"下都不能崩。

背景：本仓的工具输出以中文为主。Windows 上 `sys.stdout` 默认是控制台代码页，
一旦输出到管道/重定向就 `UnicodeEncodeError` 直接退出 1——CI 的 `windows-latest`
上先后撞过三次（`build_tables`、`conformance.run`、`build_retired`），每次都被
误读成"检查发现了问题"。

所以不能等 Windows runner 才发现。这里把 `PYTHONIOENCODING` 设成 cp1252 跑每个工具，
在 Linux 上也能复现同一个编码路径：没做兜底的工具会抛 `UnicodeEncodeError`。

这测试的含义很直接：**"中文打不出来"不是一条业务结论，不许变成退出码 1。**
"""

from __future__ import annotations

import os
import subprocess
import sys

import pytest

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PY = sys.executable

# 每个工具都用 `--help`：它一定会打印中文说明，又不依赖任何前置文件，
# 是最便宜的"中文输出路径"探针。
TOOLS = [
    "tools/build_retired.py",
    "tools/build_tables.py",
    "tools/verify_stale.py",
    "tools/verify_lock.py",
    "tools/verify_releases.py",
    "tools/verify_citations.py",
    "tools/verify_samples.py",
    "tools/init_lock.py",
]


def _run(args, encoding="cp1252"):
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = encoding
    env.pop("PYTHONUTF8", None)
    return subprocess.run([PY] + args, cwd=REPO_ROOT, env=env,
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT)


@pytest.mark.parametrize("tool", TOOLS)
def test_tool_help_survives_cp1252_console(tool):
    proc = _run([tool, "--help"])
    out = proc.stdout.decode("utf-8", "replace")
    assert "UnicodeEncodeError" not in out, (
        "%s 在 cp1252 控制台下崩了——用 conformance.console.harden_streams() 兜底\n%s"
        % (tool, out[-800:])
    )
    assert proc.returncode == 0, out[-800:]


def test_build_retired_real_run_survives_cp1252(tmp_path):
    """不只看 --help：真跑一次会打印带全角括号的中文结论。"""
    proc = _run(["tools/build_retired.py", "--root", REPO_ROOT, "--check",
                 "--out", os.path.join(REPO_ROOT, "retired.json")])
    out = proc.stdout.decode("utf-8", "replace")
    assert "UnicodeEncodeError" not in out, out[-800:]
    assert proc.returncode == 0, out[-800:]
    assert "OK" in out
