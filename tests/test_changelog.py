# -*- coding: utf-8 -*-
"""``CHANGELOG.md`` 的结构也是产物：它得能读，且不许出现"未来版本"。

实测踩过一次：一条 ``## [Unreleased] — deed-quota kit`` 被写在了 ``# CHANGELOG`` **标题之上**，
于是 GitHub 打开这个文件，第一屏是一个悬在标题外的二级标题；而那段内容说的 deed-quota
已经随 ``0.1.2`` 发出去了——"待发布"与"已发布"在同一份文件里各说各话，六个闸门全绿，
因为没有任何测试读这个文件的结构。

这里钉四条，都是能客观判的：

1. 第一行非空内容就是 ``# CHANGELOG``（标题必须在最前，不许有块插在它上面）；
2. 第一个版本段就是当前 ``conformance.__version__``（不许把"待发布"摆在最新版本前面）；
3. 出现的版本号不大于当前版本，且不重复（写了 ``0.1.3`` 就是提前宣布了一个不存在的版本）；
4. 当前版本段里要提到这一版到底发了什么（``deed-quota`` 这类随版发出的东西不能在搬家时丢掉）。

真要留 ``[Unreleased]`` 段落，等切版本时再写——或者明确来改这条约定，而不是让文件自己漂。
"""

from __future__ import annotations

import io
import os
import re

import conformance

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHANGELOG = os.path.join(REPO_ROOT, "CHANGELOG.md")

_VERSION_HEADING = re.compile(r"^##\s+(\d+)\.(\d+)\.(\d+)\b", re.M)


def _text():
    with io.open(CHANGELOG, encoding="utf-8") as fh:
        return fh.read()


def _as_tuple(version):
    return tuple(int(x) for x in version.split(".")[:3])


def _sections(text):
    """``[(heading, body)]``：按 ``## `` 切开，标题后到下一个 ``## `` 之前。"""
    parts = re.split(r"(?m)^##\s+", text)
    out = []
    for part in parts[1:]:
        lines = part.splitlines()
        out.append((lines[0].strip() if lines else "", "\n".join(lines[1:])))
    return out


def test_title_comes_first():
    lines = [ln for ln in _text().splitlines() if ln.strip()]
    assert lines, "CHANGELOG 不能是空的"
    assert lines[0] == "# CHANGELOG", (
        "第一行必须是 `# CHANGELOG`，实际是 %r——有块内容插在标题上面了" % lines[0]
    )


def test_first_section_is_the_current_version():
    sections = _sections(_text())
    assert sections, "至少要有当前版本的段"
    first = sections[0][0]
    want = conformance.__version__
    assert first.startswith(want), (
        "第一个段是 %r，而当前版本是 %s：新版本发布后要把当前版本段写在最前，"
        "别让「待发布」段落排在已发布版本前面" % (first, want)
    )


def test_no_future_or_duplicate_versions():
    current = _as_tuple(conformance.__version__)
    seen = []
    for heading, _body in _sections(_text()):
        m = re.match(r"^(\d+\.\d+\.\d+)", heading)
        if not m:
            continue
        version = m.group(1)
        assert version not in seen, "版本 %s 出现了两次" % version
        seen.append(version)
        assert _as_tuple(version) <= current, (
            "写了版本 %s，可当前版本是 %s——还没发布的版本不该出现在 CHANGELOG 里"
            % (version, conformance.__version__)
        )


def test_current_version_section_names_what_shipped():
    """当前版本段要提到这一版随版发出的东西（``deed-quota`` 曾经被写进"待发布"段）。"""
    current = conformance.__version__
    body = None
    for heading, section_body in _sections(_text()):
        if heading.startswith(current):
            body = section_body
            break
    assert body is not None, "找不到当前版本 %s 的段" % current
    assert "deed-quota" in body, (
        "当前版本段里没提 deed-quota：它是随 %s 一起发出去的（上一次它以 [Unreleased] 的名义"
        "被写在标题上面，搬进版本段时差点丢掉）" % current
    )
