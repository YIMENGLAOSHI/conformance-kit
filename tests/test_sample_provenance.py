# -*- coding: utf-8 -*-
"""团队产物的钉版登记有两份：`UPSTREAM.md` §2 是人读的表，样例的 `.meta.json` 是机器读的。

两份写的是同一件事（来源仓、路径、提交、SHA-256），以前没有任何测试比对它们。
`tests/test_samples_recompute.py` 只核“副本字节 == 登记的 sha256”，也就是 `.meta.json` 与文件
之间的关系；**提交号与仓库地址**这一半只在人读的表里，写错了不会红。

而 `docs/RECEIPT-SCHEMAS.md` 开篇记的那次真实误记（把 `drug-line` 的钉版记成了 `TOE-SYLVA` 的），
正是这类字段写错后的后果。

这里把两份登记对齐。注意一处已知差异：`.meta.json` 里的 owner 是旧名 `yimeng2026`，
`UPSTREAM.md` 写的是现名 `YIMENGLAOSHI`（账号改名）。所以仓库只比 owner 之后的部分，
不把改名当成漂移。
"""

from __future__ import annotations

import glob
import io
import json
import os
import re

HEX40 = re.compile(r"^[0-9a-f]{40}$")
HEX64 = re.compile(r"^[0-9a-f]{64}$")


def _read(repo_root: str, rel: str) -> str:
    with io.open(os.path.join(repo_root, rel), encoding="utf-8") as fh:
        return fh.read()


def upstream_rows(repo_root: str) -> list[list[str]]:
    text = _read(repo_root, "UPSTREAM.md")
    start = text.find("## 2. 团队产物")
    assert start >= 0, "UPSTREAM.md 里没有 §2"
    end = text.find("\n## 3.", start)
    block = text[start:] if end < 0 else text[start:end]
    rows = []
    for line in block.splitlines():
        if not line.strip().startswith("|"):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if all(set(c) <= set("-: ") for c in cells):
            continue
        rows.append(cells)
    return rows[1:]


def backticked(cell: str) -> list[str]:
    return re.findall(r"`([^`]+)`", cell)


def team_metas(repo_root: str) -> dict[str, dict]:
    """文件路径（相对仓根，斜杠统一）→ meta 内容。"""
    out = {}
    pattern = os.path.join(repo_root, "kits", "*", "samples", "*.meta.json")
    for path in sorted(glob.glob(pattern)):
        rel = os.path.relpath(path, repo_root).replace(os.sep, "/")
        sample = rel[: -len(".meta.json")]
        with io.open(path, encoding="utf-8") as fh:
            out[sample] = json.load(fh)
    return out


def meta_paths(meta: dict) -> list[str]:
    source = meta["source"]
    return [source["path"]] if "path" in source else list(source["files"])


def meta_shas(meta: dict) -> list[str]:
    source = meta["source"]
    if "sha256" in source:
        return [source["sha256"]]
    return list(source["files_sha256"].values())


def team_samples(repo_root: str) -> list[str]:
    pattern = os.path.join(repo_root, "kits", "*", "samples", "*.meta.json")
    out = []
    for path in sorted(glob.glob(pattern)):
        rel = os.path.relpath(path, repo_root).replace(os.sep, "/")
        sample = rel[: -len(".meta.json")]
        if "team" in os.path.basename(sample):
            out.append(sample)
    return out


def test_meta_provenance_is_well_formed(repo_root: str) -> None:
    problems = []
    for sample, meta in team_metas(repo_root).items():
        if "team" not in os.path.basename(sample):
            continue
        source = meta.get("source") or {}
        if not HEX40.match(source.get("commit") or ""):
            problems.append("%s: commit 不是 40 位小写 sha" % sample)
        if "/" not in (source.get("repo") or ""):
            problems.append("%s: repo 不是 owner/name 形式" % sample)
        for sha in meta_shas(meta):
            if not HEX64.match(sha):
                problems.append("%s: %s 不是 64 位 sha256" % (sample, sha))
    assert not problems, "样例 meta 的来源字段不合形：\n" + "\n".join(problems)


def test_upstream_table_matches_meta(repo_root: str) -> None:
    metas = team_metas(repo_root)
    problems = []
    seen = set()
    for cells in upstream_rows(repo_root):
        sample = backticked(cells[0])[0]
        seen.add(sample)
        meta = metas.get(sample)
        if meta is None:
            problems.append("%s: UPSTREAM §2 登记了，但没有对应的 .meta.json" % sample)
            continue
        source = meta["source"]
        if not HEX40.match(source["commit"]) or source["commit"] not in cells[3]:
            problems.append(
                "%s: 提交号对不上（meta %r，UPSTREAM 行 %r）"
                % (sample, source["commit"], cells[3])
            )
        want_paths, want_shas = set(meta_paths(meta)), set(meta_shas(meta))
        got_paths, got_shas = set(backticked(cells[2])), set(backticked(cells[4]))
        if want_paths != got_paths:
            problems.append("%s: 路径集不符 %s vs %s" % (sample, sorted(want_paths), sorted(got_paths)))
        if want_shas != got_shas:
            problems.append("%s: sha256 集不符 %s vs %s" % (sample, sorted(want_shas), sorted(got_shas)))
        if source["repo"].split("/")[-1] not in cells[1]:
            problems.append("%s: 仓名不符（meta %r）" % (sample, source["repo"]))
    missing = set(team_samples(repo_root)) - seen
    assert not missing, "这些团队样例没进 UPSTREAM §2：%s" % sorted(missing)
    assert not problems, "UPSTREAM §2 与样例 meta 对不上：\n" + "\n".join(problems)


def test_helpers_are_not_vacuous(repo_root: str) -> None:
    rows = upstream_rows(repo_root)
    metas = team_metas(repo_root)
    assert len(rows) == 3, "§2 解析出 %d 行，应该 3 行" % len(rows)
    assert len(team_samples(repo_root)) == 3, "team 样例解析出 %d 份" % len(team_samples(repo_root))
    sample = metas["kits/midi-musicxml/samples/team_score_bian.mid"]
    assert meta_paths(sample) == ["dist/bloom-native/bian.mid"]
    assert meta_shas(sample) == [sample["source"]["sha256"]]
    projection = metas["kits/gxp-data-integrity/samples/card_team_drug_line_projection.json"]
    assert len(meta_paths(projection)) == 3 and len(meta_shas(projection)) == 3
    assert backticked("`a` · `b`") == ["a", "b"]
