# -*- coding: utf-8 -*-
"""**写着 64 位哈希的文件，要么在 `--scan` 的射程里，要么得有人说明它归谁管。**

`verify_citations.py --scan` 只扫 `*.md`。这是有意的：md 里是人手写下的断言（"这个提交里的
这个文件是这串字节"），扫描找的是"写下来了、却没有任何东西在核"的那种。而 `kits/*/expected/`
里的回执是**生成**出来的，核它的方式是重算并逐字节比对——把它们塞进扫描，只会让"未登记"堆成
噪声，最后只能靠放宽规则让它变绿。

但这样留下一个盲区：**哪个非 md 文件有人管、由谁管，没有任何东西在核**。新加一个带哈希的
json（一份新锁、一张新表、一份新报表），它既不会被扫描看见，也没人会问一句"这串谁核"。

这个测试把盲区画清楚，而且**不让规则靠通配自己扩张**：

1. 枚举仓里所有含 64 位哈希的文件；`*.md` 算"扫描覆盖"，其余必须命中 `CLAIMED` 里的一条；
2. `CLAIMED` 里写的是**具体路径**（不是 `reports/*` 这种），因为"这个目录里新加的文件也有人管"
   通常不是真的——写宽了，新文件就被自动认领，盲区原样保留；
3. 唯一保留通配的是 `kits/*/expected/*.receipt.json` 与 `kits/*/samples/*`，因为它们是**按样例成对**
   生成的，所以再配一条结构性检查：每份 `X.receipt.json` 必须有对应的 `X` 样例，否则它是孤儿，
   孤儿回执没人重算（`verify_samples` 是跟着样例走的）。

新增一个带哈希的非 md 文件时，你必须选一种：登记进 `citations.json`（进扫描的 `registered` 集），
或者在这里写清它归哪个工具核。
"""

from __future__ import annotations

import fnmatch
import glob
import os
import re

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HEX64 = re.compile(r"(?<![0-9a-fA-F])[0-9a-f]{64}(?![0-9a-fA-F])")

SKIP_DIRS = {".git", "node_modules", "__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache"}

#: 非 md 文件里出现哈希时，**谁**负责核它。写具体路径；理由要能指向一个真的会跑的工具。
CLAIMED = [
    ("citations.json", "登记表本体：它就是 --scan 的登记来源"),
    ("retired.json", "tools/build_retired.py --check：由发布标签重算并逐字节比对"),
    ("retired-allow.json", "豁免表：verify_stale --strict 下失效条目判红"),
    ("examples/consumer-template/conformance.lock.json",
     "tools/verify_lock.py --rerun / tools/init_lock.py：重算 core 与锁比对"),
    ("reports/coverage_summary.json", "tools/build_tables.py --check：逐字节比对重新生成的报表"),
    ("standards/catalog.yaml", "citations.json external 白名单；md 里同一串由 --scan 核"),
    ("tools/extract_ifc_schema.py", "工具源码里的常量：属 external 白名单（--scan 不看代码）"),
    ("tests/test_kits_ifc.py", "测试夹具：引用同一串 external"),
]

#: 成对产物：回执与样例一一对应，核它的是 `verify_samples`（跟着样例走，不是跟着回执走）。
PAIRED = [
    ("kits/*/expected/*.receipt.json", "tools/verify_samples.py：重算 core 与已提交回执逐字节比对"),
    ("kits/*/samples/*", "样例输入：其 sha256 由 verify_samples 重算的回执承载"),
    ("kits/*/schema/*", "上游 schema 摘要：登记在 citations.json external，md 里同一串由 --scan 核"),
]


def _rel(path, root):
    return os.path.relpath(path, root).replace(os.sep, "/")


def hash_files(root):
    """返回 [(相对路径, [哈希, ...])]，只列真的含 64 位哈希的文件。"""
    found = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for name in sorted(filenames):
            full = os.path.join(dirpath, name)
            if name.endswith(".pyc"):
                continue
            try:
                with open(full, "rb") as fh:
                    raw = fh.read()
            except OSError:
                continue
            try:
                text = raw.decode("utf-8")
            except UnicodeDecodeError:
                continue  # 二进制样例（.mid/.ifc）按字节核，不按文本找哈希
            hits = [m.group(0).lower() for m in HEX64.finditer(text)]
            if hits:
                found.append((_rel(full, root), hits))
    return found


def unguarded(root, claimed=None, paired=None):
    """返回 [(相对路径, 理由)]：含哈希、不在 *.md、也没被认领的文件。"""
    rules = list(CLAIMED if claimed is None else claimed)
    rules += list(PAIRED if paired is None else paired)
    out = []
    for rel, hits in hash_files(root):
        if rel.lower().endswith(".md"):
            continue  # 在 --scan 射程里
        if any(fnmatch.fnmatch(rel, pattern) for pattern, _ in rules):
            continue
        out.append((rel, "含 %d 处 64 位哈希，既不在 --scan（只扫 *.md）的射程里，"
                         "也没在归属表里说清由谁核" % len(hits)))
    return out


def orphan_receipts(root):
    """`kits/<kit>/expected/X.receipt.json` 没有对应的 `samples/X` → 没人重算它。"""
    out = []
    for path in glob.glob(os.path.join(root, "kits", "*", "expected", "*.receipt.json")):
        sample_name = os.path.basename(path)[: -len(".receipt.json")]
        sample_path = os.path.join(os.path.dirname(os.path.dirname(path)), "samples", sample_name)
        if not os.path.isfile(sample_path):
            out.append(_rel(path, root))
    return out


def test_every_hash_bearing_file_is_claimed_or_scanned():
    """仓里每个带哈希的非 md 文件，都得在归属表里有一条具体路径。"""
    rows = hash_files(REPO_ROOT)
    assert len(rows) >= 20, "只找到 %d 个带哈希的文件，扫描本身可能坏了" % len(rows)
    bad = unguarded(REPO_ROOT)
    assert not bad, "没人认领的哈希文件：\n  " + "\n  ".join("%s：%s" % r for r in bad)


def test_claim_table_points_at_real_files():
    """归属表里的每条都得现在还命中至少一个文件——否则规则已经过期，正在替空气说话。"""
    rows = {rel for rel, _ in hash_files(REPO_ROOT)}
    stale = [p for p, _ in CLAIMED if p not in rows]
    stale += [p for p, _ in PAIRED if not any(fnmatch.fnmatch(rel, p) for rel in rows)]
    assert not stale, "归属表里已不再命中任何文件：%s（删掉或改准）" % stale


def test_no_orphan_receipts():
    """回执必须跟着样例走：`verify_samples` 是枚举样例的，孤儿回执永远轮不到它。"""
    assert orphan_receipts(REPO_ROOT) == []


def test_new_hash_file_without_owner_is_red(tmp_path):
    """负对照：一个没人认领的 .json 里出现哈希，必须红。"""
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "note.md").write_text("a" * 64 + "\n", encoding="utf-8")
    (tmp_path / "newthing.json").write_text('{"x": "%s"}\n' % ("b" * 64), encoding="utf-8")
    bad = unguarded(str(tmp_path))
    assert [rel for rel, _ in bad] == ["newthing.json"], bad


def test_a_different_file_in_a_claimed_directory_is_still_red(tmp_path):
    """负对照：同一个目录里**另一个**文件不算被认领——认的是路径，不是目录。"""
    (tmp_path / "reports").mkdir()
    (tmp_path / "reports" / "coverage_summary.json").write_text('{"x": "%s"}\n' % ("c" * 64),
                                                               encoding="utf-8")
    (tmp_path / "reports" / "extra.json").write_text('{"y": "%s"}\n' % ("d" * 64), encoding="utf-8")
    claimed = [("reports/coverage_summary.json", "build_tables --check")]
    bad = unguarded(str(tmp_path), claimed=claimed, paired=[])
    assert [rel for rel, _ in bad] == ["reports/extra.json"], bad


def test_markdown_is_left_to_the_scanner(tmp_path):
    """.md 归 --scan，不在这里重复判——否则两边都报同一件事，人只会学会忽略。"""
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "claim.md").write_text("e" * 64 + "\n", encoding="utf-8")
    assert unguarded(str(tmp_path)) == []


def test_orphan_receipt_is_red(tmp_path):
    """负对照：`expected/X.receipt.json` 里塞一个没有样例的 X，必须被点名。"""
    kit = tmp_path / "kits" / "demo"
    (kit / "expected").mkdir(parents=True)
    (kit / "samples").mkdir(parents=True)
    (kit / "samples" / "ok.json").write_text("{}\n", encoding="utf-8")
    (kit / "expected" / "ok.json.receipt.json").write_text("{}\n", encoding="utf-8")
    (kit / "expected" / "gone.json.receipt.json").write_text("{}\n", encoding="utf-8")
    assert orphan_receipts(str(tmp_path)) == ["kits/demo/expected/gone.json.receipt.json"]
