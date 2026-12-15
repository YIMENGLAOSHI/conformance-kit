# 标准目录 `standards/catalog.yaml`

目录是**条款的唯一事实源**：检查项只能引用目录里已登记的条款 id；条款的核验级别决定检查项允许产出什么结果。

## 1. 结构

```yaml
schema: "conformance-kit/catalog/1"
catalog_version: "1.0.0"
updated: "2026-12-15"
boundary: "..."
verification_levels: [...]      # 三级核验的定义
policy: {...}                   # 硬规则
domains:
  - id: "bim"
    name: "..."
    kit: "ifc-iso19650"         # 绑定的 kit
    artifact_kinds: ["ifc"]
    standards:
      - id: "ifc4-add2-tc1"
        name: "..."
        version: "..."
        publisher: "..."
        status: "published | withdrawn | in_force | edition_unverified"
        normative_status: "regulation | guidance | guidance_nonbinding | community_specification | industry_specification"  # 可选
        superseded_by: "..."    # 可选
        source_urls: ["..."]
        retrieved: "2026-12-15"
        scope: "..."
        verification: "verified | title_only | unverified"
        notes: ["..."]
        machine_checkable_clauses:
          - id: "IFC4-GUID-LENGTH"
            title: "..."
            locator: "EXPRESS · TYPE IfcGloballyUniqueId"
            source_url: "..."
            quote: "原文（verified 必填）"
            verification: "verified"
            retrieved: "2026-12-15"
            note: "..."         # 可选
        manual_clauses:
          - id: "..."
            locator: "待核（...）"
            source_url: "..."
            quote_status: "not_retrieved"
            verification: "unverified"
            checklist: "人工核查要点（必填）"
```

## 2. 核验三级

| 级别 | 含义 | 允许的检查结果 |
|---|---|---|
| `verified` | 条款原文或规范性定义已从公开来源逐字核对，并记录 `source_url` / `retrieved` / `quote` | PASS / FAIL / NOT_VERIFIED |
| `title_only` | 条款号与标题可核，正文未核（付费标准） | 仅 NOT_VERIFIED |
| `unverified` | 未能从公开来源核对；`locator` 必须写「待核」 | 仅 NOT_VERIFIED |

测试强制：`verified` 条款必须有 `quote` 与 `retrieved` 且 locator 不含「待核」；非 `verified` 条款的 locator 必须含「待核」；
人工条款必须有 `checklist`。

## 3. 硬规则（`policy`）

- `only_verified_clauses_may_produce_pass_or_fail`：运行器在生成回执时二次强制——即使检查项错误地返回了
  PASS/FAIL，只要条款不是 `verified`，结果会被改写为 `NOT_VERIFIED(clause_unverified)`，原判定只保留在
  `evidence.observed` 里并标记 `observed_is_not_a_verdict`。
- `manual_clauses_always_not_verified`：人工条款由运行器按目录自动追加为 `NOT_VERIFIED(manual_review)`。
- `unverified_clauses_may_carry_observed_values` / `observed_values_are_not_verdicts`：观测值可以给人看，不能当结论。

## 4. 与检查项的关系

- 检查项在代码里声明 `clause_id`（`conformance/kits/*.py` 的 `@check(...)`）。
- `tests/test_catalog.py` 断言：检查项引用的条款都存在；**目录里每个可机器检查条款都至少被一个检查项覆盖**（不出现孤儿条款）；
  检查项不会绑到人工条款；预注册文件登记了全部检查项与全部机器条款。
- 条款 → 检查项 → 样例状态的覆盖表由 `python tools/build_tables.py` 生成到 `reports/clause_coverage.md`。

## 5. 新增或修改条款

1. 先核原文：记录 `source_url`、`retrieved`（UTC 日期）与逐字 `quote`；核不到就写 `unverified` + 「待核」。
2. 改完目录后重跑：`python tools/verify_samples.py --write`、`python tools/build_tables.py`。
3. 若结论口径与预注册不一致：**新开预注册编号**，不改旧预注册。
4. 标准版本变化记入 [`standards/CHANGELOG.md`](../standards/CHANGELOG.md)。

## 6. 解析器

目录用受限 YAML 子集书写，由零依赖的 `conformance/yamlmini.py` 解析（支持块映射、块序列、引号标量、
整数、布尔、`null`、`[]`、`{}`、整行注释；不支持锚点、流式集合、块标量、行内注释、制表符）。
`tests/test_yamlmini.py` 在 PyYAML 可用时逐键比对两者解析结果，不可用时 skip 并记 `NOT_VERIFIED`。
