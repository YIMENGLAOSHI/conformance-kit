# kit `ifc-iso19650`

BIM 域符合性检查：**IFC4 ADD2 TC1 的 EXPRESS 约束（可机器检查子集）+ ISO 19650 人工核查清单**。

> 本 kit 不构成认证。`PASS` 只表示「本工具在该条款的可机器检查子集解释下未发现违反」，
> 不表示条款全部满足，也不表示项目合规。

## 输入

- `.ifc`（ISO 10303-21 明文编码的 IFC 文件）。
- 只支持 `FILE_SCHEMA` 声明为 `IFC4` 的文件；其他模式（如 `IFC4X3`、`IFC2X3`）一律
  `NOT_VERIFIED(reason=unsupported)`——本工具**不声称覆盖 IFC4.3 / ISO 16739-1:2024**。
- 可选旁挂文件 `<input>.meta.json`：声明 `synthetic` 与 `source`（团队产物副本的来源仓、提交、哈希）。

## 检查项（13 个机器检查项 + 8 条人工核查条款）

| check_id | 条款 | 核验 | 说明 |
|---|---|---|---|
| `ifc.step_encoding` | `ISO10303-21-CLEAR-TEXT` | unverified | 只输出观测到的头段/数据段结构，永不判定 |
| `ifc.guid_length` | `IFC4-GUID-LENGTH` | verified | 每个 `IfcRoot` 实例的 `GlobalId` 恰为 22 字符 |
| `ifc.guid_charset` | `IFC4-GUID-CHARSET` | unverified | 只输出观测到的字符集，永不判定 |
| `ifc.guid_unique` | `IFC4-GUID-UNIQUE` | verified | `GlobalId` 在全文件唯一 |
| `ifc.single_project` | `IFC4-SINGLE-PROJECT` | verified | `IfcProject` 实例数 ≤ 1 |
| `ifc.project_has_name` | `IFC4-PROJECT-HAS-NAME` | verified | 每个 `IfcProject` 有 `Name` |
| `ifc.project_no_decomposition` | `IFC4-PROJECT-NO-DECOMPOSITION` | verified | `IfcProject` 不作为任何 `IfcRelAggregates` 的子对象 |
| `ifc.project_correct_context` | `IFC4-PROJECT-CORRECT-CONTEXT` | verified | 项目上下文不含 `IfcGeometricRepresentationSubContext` |
| `ifc.aggregate_no_self_reference` | `IFC4-AGGREGATE-NO-SELF-REFERENCE` | verified | `IfcRelAggregates` 不自引用 |
| `ifc.spatial_decomposition` | `IFC4-SPATIAL-DECOMPOSITION-WR41` | verified | 空间结构元素恰被一个 `IfcRelAggregates` 分解，父对象是项目或空间结构元素 |
| `ifc.context_north2d` | `IFC4-CONTEXT-NORTH2D` | verified | `TrueNorth` 的 `DirectionRatios` 恰有 2 个分量 |
| `ifc.context_same_wcs` | `IFC4-CONTEXT-SAME-WCS` | verified | 多上下文共享同一世界坐标系与精度；需要几何比较时 `NOT_VERIFIED(not_implemented)` |
| `ifc.unit_assignment` | `IFC4-UNIT-ASSIGNMENT-WR01` | verified | 同一 `UnitType`（`USERDEFINED` 除外）不重复，货币单位 ≤ 1 |

人工核查条款（ISO 19650-1/-2、ISO 10303-21 头段、IFC 概念模板与几何语义）在每次运行里
自动追加为 `NOT_VERIFIED(reason=manual_review)` 并附核查要点，机器不判定。

## 样例

| 样例 | 类型 | 预期 |
|---|---|---|
| `samples/minimal_ok.ifc` | 合成夹具 | 11 PASS / 0 FAIL / 10 NOT_VERIFIED |
| `samples/violations.ifc` | 合成夹具 | 1 PASS / 10 FAIL / 10 NOT_VERIFIED（覆盖全部 FAIL 路径） |
| `samples/unsupported_ifc4x3.ifc` | 合成夹具 | 21 NOT_VERIFIED（`unsupported`） |
| `samples/team_ai_revit_mecha_room.ifc` | **团队产物副本** | 9 PASS / 2 FAIL / 10 NOT_VERIFIED |

团队产物副本的两项 FAIL 是真实发现（详见 `docs/STANDARDS-MAP.md` §5）：
`ifc.context_north2d`（`TrueNorth` 有 3 个分量）与 `ifc.spatial_decomposition`
（两个 `IfcSpace` 没有被任何 `IfcRelAggregates` 分解）。

## NOT_VERIFIED 的处理

| reason | 何时出现 |
|---|---|
| `clause_unverified` | 条款未核到公开原文（`ifc.step_encoding`、`ifc.guid_charset`） |
| `manual_review` | 人工核查条款（8 条） |
| `input_missing` | 文件里没有被该条款约束的实体，或引用无法解析 |
| `unsupported` | `FILE_SCHEMA` 不是 `IFC4`，或输入不是 STEP 文本 |
| `parse_error` | STEP/引用无法解析 |
| `not_implemented` | 需要几何比较（`IfcSameAxis2Placement`）而本工具未实现 |

## 能力边界

- 解析器按 ISO 10303-21 明文编码的公开示例与团队产物实现；**该标准正文未核**，解析成功不等于符合它。
  该假设写入每份回执的 `disclosures`。
- 不做几何校验、不做 MVD 校验、不做概念模板校验。
- 实体属性顺序来自钉版 EXPRESS 派生的结构索引 `schema/ifc4_add2_tc1_entities.json`
  （由 `tools/extract_ifc_schema.py` 生成，只含结构事实，不含 EXPRESS 原文）。

## 运行

```bash
python -m conformance.run --kit ifc-iso19650 --input kits/ifc-iso19650/samples/minimal_ok.ifc --receipt /tmp/ifc.json
python kits/ifc-iso19650/check.py --input kits/ifc-iso19650/samples/team_ai_revit_mecha_room.ifc
```

## 生成物（禁止手改）

- `schema/ifc4_add2_tc1_entities.json`：`python tools/extract_ifc_schema.py --from-file <IFC4.exp>`（需钉版 EXPRESS）
- `expected/*.receipt.json`：`python tools/verify_samples.py --write`
- `messages.json`：失败信息模板（手写，测试校验占位符与覆盖）
