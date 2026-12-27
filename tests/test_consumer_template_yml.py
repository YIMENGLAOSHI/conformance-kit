# -*- coding: utf-8 -*-
"""随模板发出去的 ``examples/consumer-template/conformance.yml`` 不许烂。

为什么单独立一个文件：这份 YAML 是**给别人照抄的**，它烂掉时本仓自己一定是绿的——
全部测试直接调工具，没有一条走 YAML 里那几行命令。上一轮的缺陷就是这么进来的：
模板让消费方从**钉住的检出**里取 ``tools/verify_lock.py``，而 ``v0.1.0``（``c64241e``）
里根本没有这个文件；照抄的人第一次 push 就 ``No such file``，而 kit 这边六作业全绿。

这里检查的是"抄过去能不能跑"，不是 YAML 语法（语法自有 Actions 报错）。三件事：

1. 命令里出现的每个 ``--flag``，都得在那份工具自己的 ``--help`` 里真的存在（改名/删掉即红）；
2. 核锁那步必须 ``--kit-root`` 指向钉住的检出、``--check-pin`` 核提交号，
   且**不许**从钉住的检出里取工具（那正是上一轮踩的坑）；
3. 仓库地址只写一处（``env.KIT_REPO``），换仓只改一行。

全部用标准库做文本层解析：PyYAML 是可选依赖，靠它守这道门等于让守门人可能缺席。
"""

from __future__ import annotations

import io
import os
import re
import shlex
import subprocess
import sys

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEMPLATE = os.path.join(REPO_ROOT, "examples", "consumer-template", "conformance.yml")

# `python ... tools/verify_xxx.py ...`；YAML 里的续行用 `\`，先拼成一行再找
_CMD_RE = re.compile(r"\bpython\s+(\S*tools/verify_[a-z_]+\.py[^\n]*)")


def _source():
    with io.open(TEMPLATE, encoding="utf-8") as fh:
        text = fh.read()
    # 续行拼成一行；注释行整行去掉（注释里的示例命令不参与核验）
    text = text.replace("\\\r\n", " ").replace("\\\n", " ")
    lines = [ln for ln in text.splitlines() if not ln.strip().startswith("#")]
    return "\n".join(lines)


def _commands():
    """[(工具名, 脚本路径, [参数...]), ...]"""
    out = []
    for match in _CMD_RE.finditer(_source()):
        argv = shlex.split(match.group(1))
        script, args = argv[0], argv[1:]
        out.append((os.path.basename(script), script, args))
    return out


def _help_flags(tool_name):
    """跑那份工具自己的 --help，把它认得的 --flag 收出来。"""
    tool = os.path.join(REPO_ROOT, "tools", tool_name)
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    proc = subprocess.run(
        [sys.executable, tool, "--help"],
        cwd=REPO_ROOT, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
    )
    text = proc.stdout.decode("utf-8", "replace")
    assert proc.returncode == 0, "%s --help 就跑不通：\n%s" % (tool_name, text)
    return set(re.findall(r"(--[a-z0-9][a-z0-9-]*)", text)), text


def test_template_ships_two_commands():
    cmds = _commands()
    names = [c[0] for c in cmds]
    assert names.count("verify_lock.py") == 1, names
    assert names.count("verify_stale.py") == 1, names


def test_every_flag_exists_in_that_tool():
    for name, _script, args in _commands():
        used = [a for a in args if a.startswith("--")]
        assert used, "%s 这一行没有任何参数？" % name
        flags, text = _help_flags(name)
        missing = [a for a in used if a not in flags]
        assert not missing, "%s 不认识 %s（--help 里没有）：\n%s" % (name, missing, text)


def test_lock_step_uses_the_fresh_tool_not_the_pinned_checkout():
    """工具取当前 main。从钉住的检出里取工具 = 钉旧版的人直接崩（v0.1.0 就没有这个文件）。"""
    for name, script, _args in _commands():
        if name != "verify_lock.py":
            continue
        assert "deps/conformance-kit" not in script.replace("\\", "/"), (
            "工具取自钉住的检出：%s —— 钉旧版本的人会 No such file" % script
        )
        assert "kit-tool" in script.replace("\\", "/"), script


def test_lock_step_recomputes_with_pinned_code_and_checks_pin():
    cmds = [c for c in _commands() if c[0] == "verify_lock.py"]
    assert len(cmds) == 1
    _name, _script, args = cmds[0]
    for need in ("--kit-root", "--rerun", "--strict", "--check-pin"):
        assert need in args, "核锁那步缺 %s：%s" % (need, args)
    # --kit-root 必须是个目录占位（钉住的检出），不能是空串或当前目录
    at = args.index("--kit-root")
    assert at + 1 < len(args), "--kit-root 后面没跟路径"
    assert args[at + 1] and args[at + 1] not in (".", "./"), args[at + 1]


def test_stale_step_has_lock_and_history():
    """verify_stale 要沿提交历史走：YAML 必须 fetch-depth: 0，且 --lock 指到锁文件。"""
    src = _source()
    asserts = [c for c in _commands() if c[0] == "verify_stale.py"]
    assert len(asserts) == 1
    _name, _script, args = asserts[0]
    assert "--lock" in args, args
    assert "--strict" in args, args
    assert re.search(r"^\s*fetch-depth:\s*0\s*$", src, re.M), "缺 fetch-depth: 0"


def test_repo_address_declared_once():
    """换仓只改一行：所有 clone 都走 ${KIT_REPO}，正文里不许再出现写死的 owner/repo。"""
    src = _source()
    assert re.search(r"^\s*KIT_REPO:\s*\S+/\S+\s*$", src, re.M), "缺 env.KIT_REPO"
    assert "github.com/YIMENGLAOSHI" not in src, "有写死的仓库地址，换仓会漏改"
    clones = [ln for ln in src.splitlines() if "git clone" in ln]
    assert clones, "没有 clone 步骤？"
    for ln in clones:
        assert "${KIT_REPO}" in ln, "这行没走 KIT_REPO：%s" % ln.strip()


def test_referenced_tools_exist_in_this_repo():
    for name, _script, _args in _commands():
        assert os.path.isfile(os.path.join(REPO_ROOT, "tools", name)), name
