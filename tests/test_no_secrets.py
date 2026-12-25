"""令牌泄漏扫描：仓库文件与提交信息里不允许出现访问令牌。

本文件自身不会被误判：模式要求令牌本体（长度 ≥ 20 的随机串），而这里只有模式定义。
"""

from __future__ import annotations

import os
import re
import subprocess

import pytest

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

PATTERNS = {
    "GitHub 经典令牌": re.compile(r"gh[pousr]_[A-Za-z0-9]{20,}"),
    "GitHub 细粒度令牌": re.compile(r"github_pat_[A-Za-z0-9_]{20,}"),
    "AWS Access Key ID": re.compile(r"AKIA[0-9A-Z]{16}"),
    "Slack 令牌": re.compile(r"xox[baprs]-[A-Za-z0-9-]{10,}"),
    "私钥块": re.compile(r"-----BEGIN (?:RSA |OPENSSH |EC |DSA )?PRIVATE KEY-----"),
}

SKIP_DIRS = {".git", "__pycache__", ".pytest_cache", ".venv", "venv", ".cache", "node_modules"}
SKIP_SUFFIXES = {".png", ".jpg", ".jpeg", ".gif", ".pdf", ".zip", ".gz", ".whl", ".so", ".pyc", ".mid"}


def _iter_text_files():
    for root, dirs, files in os.walk(REPO_ROOT):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for name in sorted(files):
            path = os.path.join(root, name)
            if os.path.splitext(name)[1].lower() in SKIP_SUFFIXES:
                continue
            yield path


def test_no_token_like_strings_in_files():
    hits = []
    for path in _iter_text_files():
        with open(path, "rb") as fh:
            text = fh.read().decode("utf-8", errors="ignore")
        for label, pattern in PATTERNS.items():
            if pattern.search(text):
                hits.append("%s: %s" % (os.path.relpath(path, REPO_ROOT), label))
    assert not hits, "发现疑似令牌：\n" + "\n".join(hits)


def test_no_token_like_strings_in_commit_messages():
    try:
        proc = subprocess.run(
            ["git", "-C", REPO_ROOT, "log", "--all", "--format=%B"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=60,
        )
    except (FileNotFoundError, subprocess.SubprocessError):
        pytest.skip("NOT_VERIFIED: 无法读取 git 提交历史")
    if proc.returncode != 0:
        pytest.skip("NOT_VERIFIED: 当前目录不是 git 仓库或没有提交历史")
    # 提交信息一律按 UTF-8 读：Windows 的默认语言编码解不了中文提交信息，
    # 会让 stdout 变成 None 而在 pattern.search(None) 处抛出 TypeError。
    stdout = proc.stdout or ""
    for label, pattern in PATTERNS.items():
        assert not pattern.search(stdout), "提交信息里发现疑似令牌：%s" % label
