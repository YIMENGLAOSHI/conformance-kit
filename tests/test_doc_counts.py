# -*- coding: utf-8 -*-
"""README 里那张「当前覆盖」表与它下面的三句数字，也是产物：它们得和 ``reports/`` 一致。

为什么单独一条测试：``reports/clause_coverage.md`` 与 ``reports/not_verified.json`` 由
``tools/build_tables.py`` 生成、有 ``build_tables --check`` 守着，所以它们不会漂；但 README 里
抄了一份**同义的数字**——"4 个 kit、若干条款、17 份样例"——那份是手写的，没有任何设备核它。

实测漂移过一次：``deed-quota``（归属域）并进 ``standards/catalog.yaml`` 之后，报表跟着变了
（多 4 条条款、4 份样例、4 条样例级 ``NOT_VERIFIED``），而 README 那一节还写着 3 个 kit、
59 条条款、13 份样例、27 条人工条款、232 条 ``NOT_VERIFIED``。CI 六道闸门全绿，因为没人比对这两个数。

所以这里从生成物**反算**一遍，再要求 README 逐字写着同样的数字；``docs/VERSION-PINNING.md``
里"当前 N 个标签、M 条退役"同理，对着 ``retired.json`` 核。

数字改了忘了改 README，这一条就红——红得比"读者照着表格去数"早得多。
"""

from __future__ import annotations

import glob
import io
import json
import os
import re
from collections import defaultdict

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# 域 id（报表里的取值） → (README 里的域名, kit 目录名, 标准数)
# 标准数取自 standards/catalog.yaml 的 standards 段；这里显式写出来，是因为 README 的
# 「标准」列本来就是"这个域引了几份标准"的人话，不是可以自动推的产物。
DOMAINS = [
    ("bim", "BIM：IFC 与 ISO 19650", "ifc-iso19650", 6),
    ("pharma", "药品数据完整性 / GxP", "gxp-data-integrity", 4),
    ("music", "音乐：MIDI 与 MusicXML", "midi-musicxml", 2),
    ("attribution", "归属声明（自布规范）", "deed-quota", 1),
]


def _read(path):
    with io.open(os.path.join(REPO_ROOT, path), encoding="utf-8") as f:
        return f.read()


def _coverage_rows():
    """从生成的 clause_coverage.md 里取条款行（域、类型、核验）。"""
    out = []
    for line in _read(os.path.join("reports", "clause_coverage.md")).splitlines():
        if not line.startswith("| "):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) != 8 or cells[0] == "域" or set(cells[0]) <= {"-"}:
            continue
        out.append(cells)
    return out


def _samples(kit):
    pat = os.path.join(REPO_ROOT, "kits", kit, "expected", "*.receipt.json")
    return len(glob.glob(pat))


def _expected_table():
    """反算 README「当前覆盖」表应有的行（含合计）。"""
    stat = defaultdict(lambda: {"machine": 0, "machine_verified": 0, "manual": 0, "manual_verified": 0})
    unverified = defaultdict(int)
    for cells in _coverage_rows():
        dom, kind, verif = cells[0], cells[2], cells[3]
        stat[dom][kind] += 1
        if verif == "verified":
            stat[dom][kind + "_verified"] += 1
        else:
            unverified[kind] += 1

    rows = []
    total = defaultdict(int)
    for dom, label, kit, std in DOMAINS:
        s = stat[dom]
        mv = s["machine_verified"]
        mu = s["machine"] - mv
        sm = _samples(kit)
        rows.append("| %s | `%s` | %d | %d（%d / %d） | %d | %d | %d |"
                    % (label, kit, std, s["machine"], mv, mu, s["manual"], s["machine"], sm))
        total["kits"] += 1
        total["std"] += std
        total["machine"] += s["machine"]
        total["mv"] += mv
        total["mu"] += mu
        total["manual"] += s["manual"]
        total["samples"] += sm
    rows.append("| 合计 | %d | %d | %d（%d / %d） | %d | %d | %d |"
                % (total["kits"], total["std"], total["machine"], total["mv"],
                   total["mu"], total["manual"], total["machine"], total["samples"]))
    return rows, total, unverified


def test_readme_coverage_table_matches_reports():
    """README 的每一行（含合计）都必须等于从 reports/ 反算出来的那行。"""
    expected, _total, _unverified = _expected_table()
    readme = _read("README.md")

    missing = [row for row in expected if row not in readme]
    assert not missing, (
        "README「当前覆盖」表与 reports/ 反算结果不一致，缺这几行：\n" + "\n".join(missing)
    )


def test_readme_coverage_prose_matches_reports():
    """表格下面那三句数字（未核条款、人工条款、样例级 NOT_VERIFIED）也要对得上。"""
    _rows, total, unverified = _expected_table()
    nv = json.loads(_read(os.path.join("reports", "not_verified.json")))
    counts = nv["counts"]

    # 未核条款总数 = 机器 + 人工；与 not_verified.json 的 counts 必须一致
    assert counts["unverified_clauses"] == unverified["machine"] + unverified["manual"]
    assert counts["manual_clauses"] == total["manual"]
    assert counts["sample_not_verified_findings"] >= 0

    sentence = ("%d 条条款未核到原文\n（%d 条机器条款 + %d 条人工条款）、%d 条人工核查条款、样例上 %d 条 `NOT_VERIFIED` 结果"
                % (counts["unverified_clauses"], unverified["machine"], unverified["manual"],
                   counts["manual_clauses"], counts["sample_not_verified_findings"]))
    assert sentence in _read("README.md"), (
        "README 正文的数字与 reports/not_verified.json 不一致，应为：\n" + sentence
    )


def test_version_pinning_retired_counts_match_retired_json():
    """VERSION-PINNING 里"当前 N 个标签、M 条退役"必须等于 retired.json 的实际条目。"""
    retired = json.loads(_read("retired.json"))
    tags, entries = len(retired["tags"]), len(retired["entries"])
    sentence = "（当前 %d 个标签、%d 条退役）" % (tags, entries)
    assert sentence in _read(os.path.join("docs", "VERSION-PINNING.md")), (
        "docs/VERSION-PINNING.md 里的标签/退役数已过期，应为：" + sentence
    )


# ---- README 开头那句"17 份 core 都与旧版不同"：得拆成"共有 / 新版才有" ----


def _current_samples():
    """当前期望回执的 (kit, sample) 集合。"""
    out = set()
    for path in glob.glob(os.path.join(REPO_ROOT, "kits", "*", "expected", "*.receipt.json")):
        kit = os.path.basename(os.path.dirname(os.path.dirname(path)))
        out.add((kit, os.path.basename(path)[: -len(".receipt.json")]))
    return out


def _sample_split():
    """(当前总数, 与旧版本共有的, 只有新版才有的)；``retired.json`` 里有旧值的就是共有的。"""
    old = {(e["kit"], e["sample"]) for e in json.loads(_read("retired.json"))["entries"]}
    current = _current_samples()
    shared = current & old
    return len(current), len(shared), sorted(current - old)


def test_readme_version_note_splits_shared_and_new_samples():
    """README 要写明"13 份共有（core 都不同）+ 4 份新版才有"，不能笼统写"17 份全都不同"。

    这不是修辞问题：``retired.json`` 只登记**旧版本真存在过**的样例，不在其中的就是
    新版本才加的——它们没有旧值可比。写成"17 份全都不同"会让读者以为能拿 17 个旧值逐个对照，
    而其中 4 个根本不存在（实测：deed-quota 的四份都是 0.1.2 才加的）。
    """
    total, shared, new = _sample_split()
    assert new, "如果已经没有新版独有的样例，这句说明就该改回去，而不是留着一段错话"
    assert all(kit == "deed-quota" for kit, _s in new), new
    readme = _read("README.md")

    stated = "0.1.2 的 %d 份期望回执里，%d 份的 core 与 0.1.1、0.1.0 都不同" % (total, shared)
    assert stated in readme, "README 开头那句数字与 retired.json 反算不一致，应为：" + stated

    tail = "另外 %d 份是 0.1.2 才加的归属域样例" % len(new)
    assert tail in readme, "README 要说明新版独有的 %d 份谈不上「不同」，应为：%s" % (len(new), tail)


def test_readme_quickstart_quotes_the_lock_core():
    """README「快速开始」里那个"期望 core_sha256"必须是模板锁里同一条的值。

    锁里的值由 ``tests/test_lock.py`` 的重跑证明；README 那句是手抄的副本——抄错一位，
    所有闸门都是绿的（``verify_citations --scan`` 只要求"这串值被登记过"，不要求
    "它等于锁里那条"）。同一个道理在 ``docs/INTEGRATE.md`` 3.7 里已经踩过一次。
    """
    lock = json.loads(_read(os.path.join("examples", "consumer-template", "conformance.lock.json")))
    entry = [e for e in lock["entries"] if e["kit"] == "midi-musicxml"][0]
    core = entry["core_sha256"]
    assert core in _read("README.md"), (
        "README 快速开始里写的期望值与模板锁不一致（锁里 midi-musicxml/%s = %s）"
        % (entry["input"], core)
    )

