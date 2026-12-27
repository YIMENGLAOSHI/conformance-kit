# -*- coding: utf-8 -*-
"""``--kit-root`` 到底用了哪份代码。

这条门禁为什么要单独立一个测试文件：它错了**不会红**，只会给出错误方向的结论。

``verify_lock.py --kit-root <钉住的检出>`` 的用途是"用人家钉的那个版本重算"。但如果工具在
解析参数之前就把**自己所在仓**的 ``conformance`` 导进了 ``sys.modules``，那么后来往
``sys.path`` 前面插 ``kit_root`` 也没用——拿到的还是原来那份。于是"用钉住的版本重算"
静默变成"用我手边的版本重算"。core 里含版本号，哈希必然不同：

- 若钉的是旧版、手边是新版 → 全部判红，看着像"消费方乱改输入"（假红，冤枉人）；
- 若两者行为恰好一致或方向反过来 → 假绿，**这条门禁就白装了**。

所以这里只断言两件事：**导入本模块不得加载 conformance**，以及**重算确实用的是 kit-root 那份代码**。
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOL = os.path.join(REPO_ROOT, "tools", "verify_lock.py")
TEMPLATE_LOCK = os.path.join(REPO_ROOT, "examples", "consumer-template", "conformance.lock.json")


def _env():
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    # 复制的包里不该留下 __pycache__
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    return env


def test_importing_tool_does_not_load_conformance():
    """模块导入时不得把 conformance 塞进 sys.modules——那一刻还不知道 kit-root 是谁。"""
    code = (
        "import importlib.util, sys, json\n"
        "spec = importlib.util.spec_from_file_location('vl', %r)\n"
        "mod = importlib.util.module_from_spec(spec)\n"
        "spec.loader.exec_module(mod)\n"
        "print(json.dumps({'conformance_loaded': 'conformance' in sys.modules}))\n" % TOOL
    )
    proc = subprocess.run(
        [sys.executable, "-c", code],
        cwd=REPO_ROOT, env=_env(),
        stdout=subprocess.PIPE, stderr=subprocess.PIPE,
    )
    assert proc.returncode == 0, proc.stderr.decode("utf-8", "replace")
    payload = json.loads(proc.stdout.decode("utf-8", "replace").strip().splitlines()[-1])
    assert payload["conformance_loaded"] is False, (
        "导入 verify_lock 时就加载了 conformance：--kit-root 之后再也换不掉它"
    )


def _fake_kit(tmp_path, version="0.1.0-fake"):
    """造一份"另一个版本的 kit"：只有 conformance 包，版本号改成别的。

    故意不建 tools/：这样 `--kit-root` 的重跑会退回用调用方的工具体，
    正是现实里最常见的形态（消费方钉的旧版本里还没有这个工具）。
    """
    fake = os.path.join(str(tmp_path), "fake-kit")
    shutil.copytree(os.path.join(REPO_ROOT, "conformance"), os.path.join(fake, "conformance"))
    init = os.path.join(fake, "conformance", "__init__.py")
    with open(init, encoding="utf-8") as fh:
        src = fh.read()
    new, n = re.subn(r'^__version__\s*=\s*"[^"]*"', '__version__ = "%s"' % version, src, flags=re.M)
    assert n == 1, "conformance/__init__.py 里没找到 __version__，测试的前提变了"
    with open(init, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(new)
    return fake


def test_rerun_uses_the_kit_root_code_not_the_callers(tmp_path):
    """重算必须真的换成 kit-root 那份代码：fake 的版本号要出现在输出里，且结果判红。"""
    fake = _fake_kit(tmp_path)
    proc = subprocess.run(
        [sys.executable, TOOL, "--lock", TEMPLATE_LOCK, "--rerun", "--kit-root", fake],
        cwd=REPO_ROOT, env=_env(),
        stdout=subprocess.PIPE, stderr=subprocess.PIPE,
    )
    out = proc.stdout.decode("utf-8", "replace")
    # 版本号出现在"当前运行的是 X，锁里是 Y"那句里 → 确实换成了 fake 的代码
    assert "0.1.0-fake" in out, "重算用的不是 --kit-root 那份代码：\n%s" % out
    # 换了代码就必须判红；若这里绿了，说明比较用的是"手边那份代码自己算自己"
    assert proc.returncode == 1, "换了版本重算却仍然通过，说明核的不是 kit-root：\n%s" % out


def test_missing_kit_root_tool_still_runs(tmp_path):
    """钉的旧版本里没有本工具时，用调用方的工具去核它——这条路径要能走通。"""
    fake = _fake_kit(tmp_path, version="0.1.0")
    assert not os.path.exists(os.path.join(fake, "tools", "verify_lock.py"))
    proc = subprocess.run(
        [sys.executable, TOOL, "--lock", TEMPLATE_LOCK, "--kit-root", fake],
        cwd=REPO_ROOT, env=_env(),
        stdout=subprocess.PIPE, stderr=subprocess.PIPE,
    )
    out = proc.stdout.decode("utf-8", "replace")
    assert proc.returncode in (0, 1), out + proc.stderr.decode("utf-8", "replace")
    assert "[lock] entries=" in out, out
