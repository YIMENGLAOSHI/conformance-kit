# -*- coding: utf-8 -*-
"""文档里的命令也是产物：它们得真的跑得起来。

``tests/test_consumer_template_yml.py`` 守的是"发给别人的 YAML"。这里守另一半：**写给
人看的 Markdown**。README、INTEGRATE、RECEIPT… 里一共三十来条 ``python ... tools/xxx.py --flag``，
过去没有任何机器检查它们：

* 参数改名 / 删掉 —— 文档照抄就报 ``unrecognized arguments``；
* 工具改名或挪位置 —— 命令指向一个不存在的文件；
* ``--pin-version 0.1.1`` 这种**写死在正文里的版本号** —— 一旦发新版，正文全部变成旧值，
  而所有网关（样例、表格、锁、引用、退役表）都是绿的，因为没人核文档里的这句数字。

所以这里把文档当数据解析：抽出命令行 → 核工具存在 → 核参数在 ``--help`` 里存在 →
核写死的版本号等于当前 ``conformance.__version__``。

检查器写成纯函数 ``check_text(text, where)``，这样它能被合成样本喂着测——
"它抓不抓得到"必须单独证明，不能只靠"仓库现在是绿的"。
"""

from __future__ import annotations

import io
import os
import re
import subprocess
import sys

import conformance

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOLS_DIR = os.path.join(REPO_ROOT, "tools")

# `python ... /tools/xxx.py <args>`；反引号、续行先在预处理里处理掉
_CMD_RE = re.compile(r"\bpython[0-9.]*\s+(\S*tools/([a-z0-9_]+)\.py)([^\n`]*)")
_FLAG_RE = re.compile(r"--[a-z0-9][a-z0-9-]*")
# 只对 kit 自己的产物做路径存在性检查（消费方的路径在人家仓里，本仓不该也不能核）
_PATH_OPTS = ("--retired", "--allow")


def _doc_files():
    out = []
    for dirpath, dirnames, filenames in os.walk(REPO_ROOT):
        dirnames[:] = [d for d in dirnames if d not in (".git", "__pycache__", ".pytest_cache")]
        for name in filenames:
            if name.endswith(".md"):
                out.append(os.path.join(dirpath, name))
    return sorted(out)


def _norm(text):
    """续行拼成一行，行内注释不参与（Markdown 里的 <!-- --> 说明不是命令）。"""
    text = text.replace("\\\r\n", " ").replace("\\\n", " ")
    return text


def _help_flags(tool):
    path = os.path.join(TOOLS_DIR, tool)
    if not os.path.isfile(path):
        return None
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    proc = subprocess.run(
        [sys.executable, path, "--help"],
        cwd=REPO_ROOT, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
    )
    text = proc.stdout.decode("utf-8", "replace")
    if proc.returncode != 0:
        raise AssertionError("%s --help 跑不通：\n%s" % (tool, text))
    return set(re.findall(r"(--[a-z0-9][a-z0-9-]*)", text))


_HELP_CACHE = {}


def _flags_of(tool):
    if tool not in _HELP_CACHE:
        _HELP_CACHE[tool] = _help_flags(tool)
    return _HELP_CACHE[tool]


def check_text(text, where="<text>"):
    """返回错误列表；空列表表示这段文字里的命令都站得住。"""
    errors = []
    commands = _CMD_RE.findall(_norm(text))
    for _full, tool, args in commands:
        tool_file = tool + ".py"
        if _flags_of(tool_file) is None:
            errors.append("%s: 引用了不存在的工具 tools/%s" % (where, tool_file))
            continue

        flags = _FLAG_RE.findall(args)
        known = _flags_of(tool_file)
        for flag in flags:
            if flag not in known:
                errors.append("%s: tools/%s 不认识 %s（--help 里没有）" % (where, tool_file, flag))

        # 写死的版本号必须等于当前版本，否则正文已经过期而所有网关仍是绿的
        for m in re.finditer(r"--pin-version\s+(\S+)", args):
            want = m.group(1).strip("'\" ")
            if want != conformance.__version__:
                errors.append(
                    "%s: 写死 --pin-version %s，当前版本是 %s（正文过期了）"
                    % (where, want, conformance.__version__)
                )

        # 本仓产物路径：给了具体文件名就得真在
        for opt in _PATH_OPTS:
            for m in re.finditer(re.escape(opt) + r"\s+(\S+)", args):
                value = m.group(1).strip("'\" ")
                if any(ch in value for ch in "<>$") or "/" in value or "\\" in value:
                    continue  # 占位符或跨仓路径，不核
                if not os.path.isfile(os.path.join(REPO_ROOT, value)):
                    errors.append("%s: %s 指向的 %s 不在仓里" % (where, opt, value))
    return errors


def test_repo_docs_commands_are_valid():
    """仓里所有 Markdown 的命令都必须站得住，且样本量不能退化成 0。"""
    errors, total = [], 0
    for path in _doc_files():
        with io.open(path, encoding="utf-8") as fh:
            text = fh.read()
        total += len(_CMD_RE.findall(_norm(text)))
        errors.extend(check_text(text, os.path.relpath(path, REPO_ROOT)))
    assert not errors, "文档里的命令有 %d 处站不住：\n%s" % (len(errors), "\n".join(errors))
    assert total >= 25, "只扫到 %d 条命令，样本太少，这道门可能已经空转" % total


# ---- 检查器自身的负对照：用合成样本证明它抓得到 ----

def test_checker_catches_unknown_flag():
    errs = check_text("python <kit>/tools/verify_stale.py --lock x --no-such-flag\n", "合成")
    assert any("--no-such-flag" in e for e in errs), errs


def test_checker_catches_missing_tool():
    errs = check_text("python tools/verify_nothing.py --lock x\n", "合成")
    assert any("不存在的工具" in e for e in errs), errs


def test_checker_catches_pin_version_drift():
    errs = check_text(
        "python tools/verify_stale.py --retired retired.json --pin-version 9.9.9\n", "合成"
    )
    assert any("正文过期" in e for e in errs), errs


def test_checker_catches_missing_artifact_path():
    errs = check_text("python tools/verify_stale.py --retired no-such-file.json\n", "合成")
    assert any("不在仓里" in e for e in errs), errs


def test_checker_accepts_placeholders_and_consumer_paths():
    """占位符（<kit>、$KIT）与消费方自己的路径不该被判错——那不是本仓能核的东西。"""
    errs = check_text(
        "python <kit>/tools/verify_stale.py --retired <kit>/retired.json --lock conformance.lock.json\n"
        "python $KIT/tools/verify_lock.py --lock my.lock.json --kit-root .\n",
        "合成",
    )
    assert errs == [], errs
