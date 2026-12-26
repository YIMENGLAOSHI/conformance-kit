# 标准 → 检查项 → 团队产物映射

> **本文件不构成认证、不构成审计结论、不构成法律意见。**
> 它只回答：三个域的标准条款，各自被本工具的哪个检查项覆盖、能对着团队仓库的哪类产物跑、
> 在本仓是否真的跑过、跑出了什么。

## 0. 怎么读

- **条款 id**：来自 `standards/catalog.yaml`，可追溯到 `source_url` 与 `quote`（原文）或 `待核` 标记。
- **核验**：`verified`（原文已逐字核对）/ `title_only`（条款号与标题可核，正文未核）/ `unverified`（未核到）。
  只有 `verified` 条款允许产出 PASS/FAIL。
- **检查项**：本仓的机器检查项 id；人工核查条款没有机器检查项。
- **团队产物**：条款可以对着团队仓库的哪类产物跑，以及钉版位置。
- **本仓实跑**：本仓是否真的在该产物上跑过（样例副本 / 字段投影 / 未跑）。
- 表体由目录与检查项登记派生；`tests/test_docs_consistency.py` 断言本表覆盖全部检查项与全部可机器检查条款。

团队产物与钉版提交：

| 产物 | 仓库与提交 |
|---|---|
| IFC 模型 | yimeng2026/ai-revit-refactored@bdc87b8a4905cd6d0fa2bbe8e9eb42109131c208 |
| MIDI / MusicXML | yimeng2026/score-universal-ir@b55358dd4f46f32327d45f1b16f48c5d21942651 |
| ADMET 卡与记录 | yimeng2026/drug-line@62f11f33803212819f256546dfb7015f13b032f2 |
| Lean 证明 | `yimeng2026/TOE-SYLVA`（`sylva_formalization/SylvaFormalization/`）· `yimeng2026/PFE` —— 见 §4 |

## 1. BIM 域（kit `ifc-iso19650`）

| 条款 id | 条款定位 | 核验 | 检查项 | 判据 / 核查要点 | 团队产物 | 产物位置 | 钉版 | 本仓实跑 | 边界 |
|---|---|---|---|---|---|---|---|---|---|
| IFC4-AGGREGATE-NO-SELF-REFERENCE | EXPRESS · ENTITY IfcRelAggregates · WHERE NoSelfReference | verified | `ifc.aggregate_no_self_reference` | IfcRelAggregates 不得自引用 | IFC 模型 | `examples/mecha_room.ifc` | yimeng2026/ai-revit-refactored@bdc87b8a4905cd6d0fa2bbe8e9eb42109131c208 | 是（样例副本） | PASS/FAIL 只针对该条款的可机器检查子集；不等于条款全部满足 |
| IFC4-CONTEXT-NORTH2D | EXPRESS · ENTITY IfcGeometricRepresentationContext · WHERE North2D | verified | `ifc.context_north2d` | TrueNorth 必须是二维方向 | IFC 模型 | `examples/mecha_room.ifc` | yimeng2026/ai-revit-refactored@bdc87b8a4905cd6d0fa2bbe8e9eb42109131c208 | 是（样例副本） | PASS/FAIL 只针对该条款的可机器检查子集；不等于条款全部满足 |
| IFC4-CONTEXT-SAME-WCS | EXPRESS · RULE IfcRepresentationContextSameWCS · WR1 | verified | `ifc.context_same_wcs` | 多个几何上下文共享同一世界坐标系 | IFC 模型 | `examples/mecha_room.ifc` | yimeng2026/ai-revit-refactored@bdc87b8a4905cd6d0fa2bbe8e9eb42109131c208 | 是（样例副本） | PASS/FAIL 只针对该条款的可机器检查子集；不等于条款全部满足 |
| IFC4-GUID-CHARSET | 待核（IFC4 文档 IfcGloballyUniqueId 定义页在本环境不可达；EXPRESS 只规定定长 22，未规定字符集） | unverified | `ifc.guid_charset` | 观测 GlobalId 字符集 | IFC 模型 | `examples/mecha_room.ifc` | yimeng2026/ai-revit-refactored@bdc87b8a4905cd6d0fa2bbe8e9eb42109131c208 | 是（样例副本） | 条款未核到公开原文：只输出观测值，永不判定 |
| IFC4-GUID-LENGTH | EXPRESS · TYPE IfcGloballyUniqueId | verified | `ifc.guid_length` | GlobalId 定长 22 字符 | IFC 模型 | `examples/mecha_room.ifc` | yimeng2026/ai-revit-refactored@bdc87b8a4905cd6d0fa2bbe8e9eb42109131c208 | 是（样例副本） | PASS/FAIL 只针对该条款的可机器检查子集；不等于条款全部满足 |
| IFC4-GUID-UNIQUE | EXPRESS · ENTITY IfcRoot · UNIQUE UR1 | verified | `ifc.guid_unique` | GlobalId 全文件唯一 | IFC 模型 | `examples/mecha_room.ifc` | yimeng2026/ai-revit-refactored@bdc87b8a4905cd6d0fa2bbe8e9eb42109131c208 | 是（样例副本） | PASS/FAIL 只针对该条款的可机器检查子集；不等于条款全部满足 |
| IFC4-M-GEOMETRY-SEMANTICS | 待核（超出 EXPRESS 可机器检查子集） | unverified | （无机器检查项） | 人工或用专门工具确认几何、属性集与构件语义正确；本工具不做几何校验。 | IFC 交付包 | `examples/mecha_room.ifc` · `DELIVERY/` | yimeng2026/ai-revit-refactored@bdc87b8a4905cd6d0fa2bbe8e9eb42109131c208 | 否（人工核查） | 机器不判定，附人工核查要点 |
| IFC4-M-SPATIAL-CHAIN | 待核（IFC4 概念模板 Spatial Decomposition 的规范页在本环境不可达） | unverified | （无机器检查项） | 人工确认 IfcProject → IfcSite → IfcBuilding → IfcBuildingStorey 的分解层级与项目实际空间结构一致；本工具只检查 EXPRESS 的 WR41，不检查概念模板约定。 | IFC 交付包 | `examples/mecha_room.ifc` · `DELIVERY/` | yimeng2026/ai-revit-refactored@bdc87b8a4905cd6d0fa2bbe8e9eb42109131c208 | 否（人工核查） | 机器不判定，附人工核查要点 |
| IFC4-M-VIEW-DEFINITION | 待核（IFC4 MVD 与 FILE_DESCRIPTION 语义的规范页在本环境不可达） | unverified | （无机器检查项） | 人工确认头段声明的 ViewDefinition / MVD 与文件实际包含的实体集合相符。 | IFC 交付包 | `examples/mecha_room.ifc` · `DELIVERY/` | yimeng2026/ai-revit-refactored@bdc87b8a4905cd6d0fa2bbe8e9eb42109131c208 | 否（人工核查） | 机器不判定，附人工核查要点 |
| IFC4-PROJECT-CORRECT-CONTEXT | EXPRESS · ENTITY IfcProject · WHERE CorrectContext | verified | `ifc.project_correct_context` | 项目上下文不得含几何子上下文 | IFC 模型 | `examples/mecha_room.ifc` | yimeng2026/ai-revit-refactored@bdc87b8a4905cd6d0fa2bbe8e9eb42109131c208 | 是（样例副本） | PASS/FAIL 只针对该条款的可机器检查子集；不等于条款全部满足 |
| IFC4-PROJECT-HAS-NAME | EXPRESS · ENTITY IfcProject · WHERE HasName | verified | `ifc.project_has_name` | IfcProject 必须有 Name | IFC 模型 | `examples/mecha_room.ifc` | yimeng2026/ai-revit-refactored@bdc87b8a4905cd6d0fa2bbe8e9eb42109131c208 | 是（样例副本） | PASS/FAIL 只针对该条款的可机器检查子集；不等于条款全部满足 |
| IFC4-PROJECT-NO-DECOMPOSITION | EXPRESS · ENTITY IfcProject · WHERE NoDecomposition | verified | `ifc.project_no_decomposition` | IfcProject 不得被分解 | IFC 模型 | `examples/mecha_room.ifc` | yimeng2026/ai-revit-refactored@bdc87b8a4905cd6d0fa2bbe8e9eb42109131c208 | 是（样例副本） | PASS/FAIL 只针对该条款的可机器检查子集；不等于条款全部满足 |
| IFC4-SINGLE-PROJECT | EXPRESS · RULE IfcSingleProjectInstance · WR1 | verified | `ifc.single_project` | 最多一个 IfcProject | IFC 模型 | `examples/mecha_room.ifc` | yimeng2026/ai-revit-refactored@bdc87b8a4905cd6d0fa2bbe8e9eb42109131c208 | 是（样例副本） | PASS/FAIL 只针对该条款的可机器检查子集；不等于条款全部满足 |
| IFC4-SPATIAL-DECOMPOSITION-WR41 | EXPRESS · ENTITY IfcSpatialStructureElement · WHERE WR41 | verified | `ifc.spatial_decomposition` | 空间结构元素的分解约束 | IFC 模型 | `examples/mecha_room.ifc` | yimeng2026/ai-revit-refactored@bdc87b8a4905cd6d0fa2bbe8e9eb42109131c208 | 是（样例副本） | PASS/FAIL 只针对该条款的可机器检查子集；不等于条款全部满足 |
| IFC4-UNIT-ASSIGNMENT-WR01 | EXPRESS · ENTITY IfcUnitAssignment · WHERE WR01（调用 FUNCTION IfcCorrectUnitAssignment） | verified | `ifc.unit_assignment` | 单位指派中同一单位类型不得重复 | IFC 模型 | `examples/mecha_room.ifc` | yimeng2026/ai-revit-refactored@bdc87b8a4905cd6d0fa2bbe8e9eb42109131c208 | 是（样例副本） | PASS/FAIL 只针对该条款的可机器检查子集；不等于条款全部满足 |
| ISO10303-21-CLEAR-TEXT | 待核（未取得任何版本正文，条款号未核） | unverified | `ifc.step_encoding` | 观测 ISO-10303-21 交换结构 | IFC 模型 | `examples/mecha_room.ifc` | yimeng2026/ai-revit-refactored@bdc87b8a4905cd6d0fa2bbe8e9eb42109131c208 | 是（样例副本） | 条款未核到公开原文：只输出观测值，永不判定 |
| ISO10303-21-M-HEADER | 待核（未取得正文） | unverified | （无机器检查项） | 人工对照 ISO 10303-21 正文确认头段实体（FILE_DESCRIPTION / FILE_NAME / FILE_SCHEMA）与数据段结构完整、顺序正确。 | IFC 交付包 | `examples/mecha_room.ifc` · `DELIVERY/` | yimeng2026/ai-revit-refactored@bdc87b8a4905cd6d0fa2bbe8e9eb42109131c208 | 否（人工核查） | 机器不判定，附人工核查要点 |
| ISO19650-1-M-FRAMEWORK | 待核（条款号未核；仅核到公开摘要） | unverified | （无机器检查项） | 人工确认项目是否定义了信息的交换、记录、版本与组织方式，以及各参与方的职责；具体条款号与术语待核。 | IFC 交付包 | `examples/mecha_room.ifc` · `DELIVERY/` | yimeng2026/ai-revit-refactored@bdc87b8a4905cd6d0fa2bbe8e9eb42109131c208 | 否（人工核查） | 机器不判定，附人工核查要点 |
| ISO19650-1-M-LIFECYCLE | 待核（条款号未核；仅核到公开摘要） | unverified | （无机器检查项） | 人工确认信息管理安排覆盖资产全生命周期（摘要：applicable to the whole life cycle of any built asset）。 | IFC 交付包 | `examples/mecha_room.ifc` · `DELIVERY/` | yimeng2026/ai-revit-refactored@bdc87b8a4905cd6d0fa2bbe8e9eb42109131c208 | 否（人工核查） | 机器不判定，附人工核查要点 |
| ISO19650-2-M-CONTAINER-METADATA | 待核（条款号与术语未核；本仓不据此给出 PASS/FAIL） | unverified | （无机器检查项） | 人工确认信息容器的命名规则、状态与版本记录符合项目约定；本工具包 v0.1 不对该项做任何机器判定。 | IFC 交付包 | `examples/mecha_room.ifc` · `DELIVERY/` | yimeng2026/ai-revit-refactored@bdc87b8a4905cd6d0fa2bbe8e9eb42109131c208 | 否（人工核查） | 机器不判定，附人工核查要点 |
| ISO19650-2-M-PROCESS | 待核（条款号未核；仅核到公开摘要） | unverified | （无机器检查项） | 人工确认交付阶段的信息管理过程与每次信息交换的责任、时点与验收要求已定义并被遵循；具体条款号待核。 | IFC 交付包 | `examples/mecha_room.ifc` · `DELIVERY/` | yimeng2026/ai-revit-refactored@bdc87b8a4905cd6d0fa2bbe8e9eb42109131c208 | 否（人工核查） | 机器不判定，附人工核查要点 |

## 2. 药品数据完整性域（kit `gxp-data-integrity`）

| 条款 id | 条款定位 | 核验 | 检查项 | 判据 / 核查要点 | 团队产物 | 产物位置 | 钉版 | 本仓实跑 | 边界 |
|---|---|---|---|---|---|---|---|---|---|
| A11-12.1-SECURITY | Annex 11 §12.1 | verified | `gxp.a11_security` | 物理与/或逻辑访问控制 | ADMET 卡 / 记录 | `claims/*.claim.json` · `data/snapshots/*.meta.json` · `reports/admet_baseline_run.json` | yimeng2026/drug-line@62f11f33803212819f256546dfb7015f13b032f2 | 是（字段投影样例） | PASS/FAIL 只针对该条款的可机器检查子集；不等于条款全部满足 |
| A11-12.4-OPERATOR-IDENTITY | Annex 11 §12.4 | verified | `gxp.a11_operator_identity` | 记录操作者身份与日期时间 | ADMET 卡 / 记录 | `claims/*.claim.json` · `data/snapshots/*.meta.json` · `reports/admet_baseline_run.json` | yimeng2026/drug-line@62f11f33803212819f256546dfb7015f13b032f2 | 是（字段投影样例） | PASS/FAIL 只针对该条款的可机器检查子集；不等于条款全部满足 |
| A11-14b-SIGNATURE-LINK | Annex 11 §14(b) | verified | `gxp.a11_sig_link` | 电子签名与记录永久绑定 | ADMET 卡 / 记录 | `claims/*.claim.json` · `data/snapshots/*.meta.json` · `reports/admet_baseline_run.json` | yimeng2026/drug-line@62f11f33803212819f256546dfb7015f13b032f2 | 是（字段投影样例） | PASS/FAIL 只针对该条款的可机器检查子集；不等于条款全部满足 |
| A11-14c-SIGNATURE-TIME | Annex 11 §14(c) | verified | `gxp.a11_sig_time` | 电子签名含应用时间与日期 | ADMET 卡 / 记录 | `claims/*.claim.json` · `data/snapshots/*.meta.json` · `reports/admet_baseline_run.json` | yimeng2026/drug-line@62f11f33803212819f256546dfb7015f13b032f2 | 是（字段投影样例） | PASS/FAIL 只针对该条款的可机器检查子集；不等于条款全部满足 |
| A11-4.1-VALIDATION-DOC | Annex 11 §4.1 | verified | `gxp.a11_validation_doc` | 验证文档覆盖生命周期 | ADMET 卡 / 记录 | `claims/*.claim.json` · `data/snapshots/*.meta.json` · `reports/admet_baseline_run.json` | yimeng2026/drug-line@62f11f33803212819f256546dfb7015f13b032f2 | 是（字段投影样例） | PASS/FAIL 只针对该条款的可机器检查子集；不等于条款全部满足 |
| A11-4.2-CHANGE-CONTROL-DEVIATIONS | Annex 11 §4.2 | verified | `gxp.a11_change_control` | 变更控制与偏差报告 | ADMET 卡 / 记录 | `claims/*.claim.json` · `data/snapshots/*.meta.json` · `reports/admet_baseline_run.json` | yimeng2026/drug-line@62f11f33803212819f256546dfb7015f13b032f2 | 是（字段投影样例） | PASS/FAIL 只针对该条款的可机器检查子集；不等于条款全部满足 |
| A11-5-BUILT-IN-CHECKS | Annex 11 §5 | verified | `gxp.a11_builtin_checks` | 与外部系统交换数据时的内置校验 | ADMET 卡 / 记录 | `claims/*.claim.json` · `data/snapshots/*.meta.json` · `reports/admet_baseline_run.json` | yimeng2026/drug-line@62f11f33803212819f256546dfb7015f13b032f2 | 是（字段投影样例） | PASS/FAIL 只针对该条款的可机器检查子集；不等于条款全部满足 |
| A11-6-ACCURACY-CHECK | Annex 11 §6 | verified | `gxp.a11_accuracy_check` | 关键人工录入数据的附加核对 | ADMET 卡 / 记录 | `claims/*.claim.json` · `data/snapshots/*.meta.json` · `reports/admet_baseline_run.json` | yimeng2026/drug-line@62f11f33803212819f256546dfb7015f13b032f2 | 是（字段投影样例） | PASS/FAIL 只针对该条款的可机器检查子集；不等于条款全部满足 |
| A11-7.1-STORAGE | Annex 11 §7.1 | verified | `gxp.a11_storage` | 数据存储的物理与电子保护 | ADMET 卡 / 记录 | `claims/*.claim.json` · `data/snapshots/*.meta.json` · `reports/admet_baseline_run.json` | yimeng2026/drug-line@62f11f33803212819f256546dfb7015f13b032f2 | 是（字段投影样例） | PASS/FAIL 只针对该条款的可机器检查子集；不等于条款全部满足 |
| A11-7.2-BACKUP | Annex 11 §7.2 | verified | `gxp.a11_backup` | 定期备份与恢复能力检查 | ADMET 卡 / 记录 | `claims/*.claim.json` · `data/snapshots/*.meta.json` · `reports/admet_baseline_run.json` | yimeng2026/drug-line@62f11f33803212819f256546dfb7015f13b032f2 | 是（字段投影样例） | PASS/FAIL 只针对该条款的可机器检查子集；不等于条款全部满足 |
| A11-9-AUDIT-TRAIL-REASON | Annex 11 §9 | verified | `gxp.a11_audit_reason` | 变更或删除须记录理由 | ADMET 卡 / 记录 | `claims/*.claim.json` · `data/snapshots/*.meta.json` · `reports/admet_baseline_run.json` | yimeng2026/drug-line@62f11f33803212819f256546dfb7015f13b032f2 | 是（字段投影样例） | PASS/FAIL 只针对该条款的可机器检查子集；不等于条款全部满足 |
| A11-9-AUDIT-TRAIL-REVIEW | Annex 11 §9 | verified | `gxp.a11_audit_review` | 审计轨迹可读且定期审核 | ADMET 卡 / 记录 | `claims/*.claim.json` · `data/snapshots/*.meta.json` · `reports/admet_baseline_run.json` | yimeng2026/drug-line@62f11f33803212819f256546dfb7015f13b032f2 | 是（字段投影样例） | PASS/FAIL 只针对该条款的可机器检查子集；不等于条款全部满足 |
| A11-M-1-RISK-MANAGEMENT | Annex 11 §1 | verified | （无机器检查项） | 人工确认风险管理文档覆盖患者安全、数据完整性与产品质量。 | ADMET 卡 / 记录 | `claims/*.claim.json` · `data/snapshots/*.meta.json` · `reports/admet_baseline_run.json` | yimeng2026/drug-line@62f11f33803212819f256546dfb7015f13b032f2 | 是（字段投影样例） | 机器不判定，附人工核查要点 |
| A11-M-10-CHANGE-MGMT | Annex 11 §10 | verified | （无机器检查项） | 人工确认系统与配置变更按既定程序受控。 | ADMET 卡 / 记录 | `claims/*.claim.json` · `data/snapshots/*.meta.json` · `reports/admet_baseline_run.json` | yimeng2026/drug-line@62f11f33803212819f256546dfb7015f13b032f2 | 是（字段投影样例） | 机器不判定，附人工核查要点 |
| A11-M-11-PERIODIC-EVAL | Annex 11 §11 | verified | （无机器检查项） | 人工确认定期评估记录。 | ADMET 卡 / 记录 | `claims/*.claim.json` · `data/snapshots/*.meta.json` · `reports/admet_baseline_run.json` | yimeng2026/drug-line@62f11f33803212819f256546dfb7015f13b032f2 | 是（字段投影样例） | 机器不判定，附人工核查要点 |
| A11-M-17-ARCHIVING | Annex 11 §17 | verified | （无机器检查项） | 人工确认归档数据的可访问性、可读性与完整性检查记录。 | ADMET 卡 / 记录 | `claims/*.claim.json` · `data/snapshots/*.meta.json` · `reports/admet_baseline_run.json` | yimeng2026/drug-line@62f11f33803212819f256546dfb7015f13b032f2 | 是（字段投影样例） | 机器不判定，附人工核查要点 |
| FDA-DI-M-Q1e-BACKUP | Q1.e | verified | （无机器检查项） | 人工确认备份是原始记录的真实副本、在保留期内安全保存，且包含元数据。 | ADMET 卡 / 记录 | `claims/*.claim.json` · `data/snapshots/*.meta.json` · `reports/admet_baseline_run.json` | yimeng2026/drug-line@62f11f33803212819f256546dfb7015f13b032f2 | 是（字段投影样例） | 机器不判定，附人工核查要点 |
| FDA-DI-M-Q7-WHO-REVIEWS | Q7 | verified | （无机器检查项） | 人工确认审计轨迹审核由记录审核责任人执行。 | ADMET 卡 / 记录 | `claims/*.claim.json` · `data/snapshots/*.meta.json` · `reports/admet_baseline_run.json` | yimeng2026/drug-line@62f11f33803212819f256546dfb7015f13b032f2 | 是（字段投影样例） | 机器不判定，附人工核查要点 |
| FDA-DI-M-Q8-FREQUENCY | Q8 | verified | （无机器检查项） | 人工确认审计轨迹审核频率与法规要求或风险评估一致。 | ADMET 卡 / 记录 | `claims/*.claim.json` · `data/snapshots/*.meta.json` · `reports/admet_baseline_run.json` | yimeng2026/drug-line@62f11f33803212819f256546dfb7015f13b032f2 | 是（字段投影样例） | 机器不判定，附人工核查要点 |
| FDA-DI-M-Q9-TRUE-COPY | Q9 | verified | （无机器检查项） | 人工确认电子副本保留原始记录的内容、含义与全部元数据。 | ADMET 卡 / 记录 | `claims/*.claim.json` · `data/snapshots/*.meta.json` · `reports/admet_baseline_run.json` | yimeng2026/drug-line@62f11f33803212819f256546dfb7015f13b032f2 | 是（字段投影样例） | 机器不判定，附人工核查要点 |
| FDA-DI-Q1c-AUDIT-TRAIL-DEF | Q1.c | verified | `gxp.fda_audit_trail_def` | 审计轨迹可重建事件过程 | ADMET 卡 / 记录 | `claims/*.claim.json` · `data/snapshots/*.meta.json` · `reports/admet_baseline_run.json` | yimeng2026/drug-line@62f11f33803212819f256546dfb7015f13b032f2 | 是（字段投影样例） | PASS/FAIL 只针对该条款的可机器检查子集；不等于条款全部满足 |
| P11-11.10a-VALIDATION | 21 CFR 11.10(a) | verified | `gxp.p11_validation` | 系统验证声明 | ADMET 卡 / 记录 | `claims/*.claim.json` · `data/snapshots/*.meta.json` · `reports/admet_baseline_run.json` | yimeng2026/drug-line@62f11f33803212819f256546dfb7015f13b032f2 | 是（字段投影样例） | PASS/FAIL 只针对该条款的可机器检查子集；不等于条款全部满足 |
| P11-11.10b-COPIES | 21 CFR 11.10(b) | verified | `gxp.p11_copies` | 人可读与电子副本 | ADMET 卡 / 记录 | `claims/*.claim.json` · `data/snapshots/*.meta.json` · `reports/admet_baseline_run.json` | yimeng2026/drug-line@62f11f33803212819f256546dfb7015f13b032f2 | 是（字段投影样例） | PASS/FAIL 只针对该条款的可机器检查子集；不等于条款全部满足 |
| P11-11.10c-RETENTION | 21 CFR 11.10(c) | verified | `gxp.p11_retrieval` | 保留期内准确即时检索 | ADMET 卡 / 记录 | `claims/*.claim.json` · `data/snapshots/*.meta.json` · `reports/admet_baseline_run.json` | yimeng2026/drug-line@62f11f33803212819f256546dfb7015f13b032f2 | 是（字段投影样例） | PASS/FAIL 只针对该条款的可机器检查子集；不等于条款全部满足 |
| P11-11.10d-ACCESS | 21 CFR 11.10(d) | verified | `gxp.p11_access` | 访问控制与授权人员清单 | ADMET 卡 / 记录 | `claims/*.claim.json` · `data/snapshots/*.meta.json` · `reports/admet_baseline_run.json` | yimeng2026/drug-line@62f11f33803212819f256546dfb7015f13b032f2 | 是（字段投影样例） | PASS/FAIL 只针对该条款的可机器检查子集；不等于条款全部满足 |
| P11-11.10e-AUDIT-RETENTION | 21 CFR 11.10(e) | verified | `gxp.p11_audit_retention` | 审计轨迹保留期不短于记录保留期 | ADMET 卡 / 记录 | `claims/*.claim.json` · `data/snapshots/*.meta.json` · `reports/admet_baseline_run.json` | yimeng2026/drug-line@62f11f33803212819f256546dfb7015f13b032f2 | 是（字段投影样例） | PASS/FAIL 只针对该条款的可机器检查子集；不等于条款全部满足 |
| P11-11.10e-AUDIT-TRAIL | 21 CFR 11.10(e) | verified | `gxp.p11_audit_trail` | 安全、计算机生成、带时间戳的审计轨迹 | ADMET 卡 / 记录 | `claims/*.claim.json` · `data/snapshots/*.meta.json` · `reports/admet_baseline_run.json` | yimeng2026/drug-line@62f11f33803212819f256546dfb7015f13b032f2 | 是（字段投影样例） | PASS/FAIL 只针对该条款的可机器检查子集；不等于条款全部满足 |
| P11-11.10g-AUTHORITY | 21 CFR 11.10(g) | verified | `gxp.p11_authority` | 权限检查 | ADMET 卡 / 记录 | `claims/*.claim.json` · `data/snapshots/*.meta.json` · `reports/admet_baseline_run.json` | yimeng2026/drug-line@62f11f33803212819f256546dfb7015f13b032f2 | 是（字段投影样例） | PASS/FAIL 只针对该条款的可机器检查子集；不等于条款全部满足 |
| P11-11.50a1-NAME | 21 CFR 11.50(a)(1) | verified | `gxp.p11_sig_name` | 签名含签署人印刷姓名 | ADMET 卡 / 记录 | `claims/*.claim.json` · `data/snapshots/*.meta.json` · `reports/admet_baseline_run.json` | yimeng2026/drug-line@62f11f33803212819f256546dfb7015f13b032f2 | 是（字段投影样例） | PASS/FAIL 只针对该条款的可机器检查子集；不等于条款全部满足 |
| P11-11.50a2-DATETIME | 21 CFR 11.50(a)(2) | verified | `gxp.p11_sig_datetime` | 签名含签署日期与时间 | ADMET 卡 / 记录 | `claims/*.claim.json` · `data/snapshots/*.meta.json` · `reports/admet_baseline_run.json` | yimeng2026/drug-line@62f11f33803212819f256546dfb7015f13b032f2 | 是（字段投影样例） | PASS/FAIL 只针对该条款的可机器检查子集；不等于条款全部满足 |
| P11-11.50a3-MEANING | 21 CFR 11.50(a)(3) | verified | `gxp.p11_sig_meaning` | 签名含含义 | ADMET 卡 / 记录 | `claims/*.claim.json` · `data/snapshots/*.meta.json` · `reports/admet_baseline_run.json` | yimeng2026/drug-line@62f11f33803212819f256546dfb7015f13b032f2 | 是（字段投影样例） | PASS/FAIL 只针对该条款的可机器检查子集；不等于条款全部满足 |
| P11-11.70-LINKING | 21 CFR 11.70 | verified | `gxp.p11_sig_linking` | 签名与记录绑定 | ADMET 卡 / 记录 | `claims/*.claim.json` · `data/snapshots/*.meta.json` · `reports/admet_baseline_run.json` | yimeng2026/drug-line@62f11f33803212819f256546dfb7015f13b032f2 | 是（字段投影样例） | PASS/FAIL 只针对该条款的可机器检查子集；不等于条款全部满足 |
| P11-M-11.10f-SEQUENCING | 21 CFR 11.10(f) | verified | （无机器检查项） | 人工确认系统是否按流程强制步骤与事件顺序；本工具无法从记录级卡片判定。 | ADMET 卡 / 记录 | `claims/*.claim.json` · `data/snapshots/*.meta.json` · `reports/admet_baseline_run.json` | yimeng2026/drug-line@62f11f33803212819f256546dfb7015f13b032f2 | 是（字段投影样例） | 机器不判定，附人工核查要点 |
| P11-M-11.10h-DEVICE | 21 CFR 11.10(h) | verified | （无机器检查项） | 人工确认数据输入来源的有效性检查机制。 | ADMET 卡 / 记录 | `claims/*.claim.json` · `data/snapshots/*.meta.json` · `reports/admet_baseline_run.json` | yimeng2026/drug-line@62f11f33803212819f256546dfb7015f13b032f2 | 是（字段投影样例） | 机器不判定，附人工核查要点 |
| P11-M-11.10i-TRAINING | 21 CFR 11.10(i) | verified | （无机器检查项） | 人工确认相关人员的教育、培训与经验记录。 | ADMET 卡 / 记录 | `claims/*.claim.json` · `data/snapshots/*.meta.json` · `reports/admet_baseline_run.json` | yimeng2026/drug-line@62f11f33803212819f256546dfb7015f13b032f2 | 是（字段投影样例） | 机器不判定，附人工核查要点 |
| P11-M-11.10j-POLICIES | 21 CFR 11.10(j) | verified | （无机器检查项） | 人工确认书面政策存在且被执行。 | ADMET 卡 / 记录 | `claims/*.claim.json` · `data/snapshots/*.meta.json` · `reports/admet_baseline_run.json` | yimeng2026/drug-line@62f11f33803212819f256546dfb7015f13b032f2 | 是（字段投影样例） | 机器不判定，附人工核查要点 |
| P11-M-11.10k-DOC-CONTROL | 21 CFR 11.10(k) | verified | （无机器检查项） | 人工确认系统文档的分发、访问、使用与修订控制。 | ADMET 卡 / 记录 | `claims/*.claim.json` · `data/snapshots/*.meta.json` · `reports/admet_baseline_run.json` | yimeng2026/drug-line@62f11f33803212819f256546dfb7015f13b032f2 | 是（字段投影样例） | 机器不判定，附人工核查要点 |
| P211-211.180a-RETENTION | 21 CFR 211.180(a) | verified | `gxp.p211_retention` | 批记录保留至有效期后至少 1 年 | ADMET 卡 / 记录 | `claims/*.claim.json` · `data/snapshots/*.meta.json` · `reports/admet_baseline_run.json` | yimeng2026/drug-line@62f11f33803212819f256546dfb7015f13b032f2 | 是（字段投影样例） | PASS/FAIL 只针对该条款的可机器检查子集；不等于条款全部满足 |
| P211-211.180c-AVAILABILITY | 21 CFR 211.180(c) | verified | `gxp.p211_availability` | 保留期内可随时供授权检查 | ADMET 卡 / 记录 | `claims/*.claim.json` · `data/snapshots/*.meta.json` · `reports/admet_baseline_run.json` | yimeng2026/drug-line@62f11f33803212819f256546dfb7015f13b032f2 | 是（字段投影样例） | PASS/FAIL 只针对该条款的可机器检查子集；不等于条款全部满足 |
| P211-211.180d-ORIGINAL-OR-TRUE-COPY | 21 CFR 211.180(d) | verified | `gxp.p211_original_or_copy` | 原始记录或真实副本 | ADMET 卡 / 记录 | `claims/*.claim.json` · `data/snapshots/*.meta.json` · `reports/admet_baseline_run.json` | yimeng2026/drug-line@62f11f33803212819f256546dfb7015f13b032f2 | 是（字段投影样例） | PASS/FAIL 只针对该条款的可机器检查子集；不等于条款全部满足 |
| P211-211.68b-AUTHORIZED-CHANGES | 21 CFR 211.68(b) | verified | `gxp.p211_authorized_changes` | 变更只能由授权人员发起 | ADMET 卡 / 记录 | `claims/*.claim.json` · `data/snapshots/*.meta.json` · `reports/admet_baseline_run.json` | yimeng2026/drug-line@62f11f33803212819f256546dfb7015f13b032f2 | 是（字段投影样例） | PASS/FAIL 只针对该条款的可机器检查子集；不等于条款全部满足 |
| P211-211.68b-BACKUP | 21 CFR 211.68(b) | verified | `gxp.p211_backup` | 数据备份文件 | ADMET 卡 / 记录 | `claims/*.claim.json` · `data/snapshots/*.meta.json` · `reports/admet_baseline_run.json` | yimeng2026/drug-line@62f11f33803212819f256546dfb7015f13b032f2 | 是（字段投影样例） | PASS/FAIL 只针对该条款的可机器检查子集；不等于条款全部满足 |
| P211-211.68b-IO-VERIFICATION | 21 CFR 211.68(b) | verified | `gxp.p211_io_verification` | 输入输出准确性核对 | ADMET 卡 / 记录 | `claims/*.claim.json` · `data/snapshots/*.meta.json` · `reports/admet_baseline_run.json` | yimeng2026/drug-line@62f11f33803212819f256546dfb7015f13b032f2 | 是（字段投影样例） | PASS/FAIL 只针对该条款的可机器检查子集；不等于条款全部满足 |
| P211-M-211.180e-ANNUAL-REVIEW | 21 CFR 211.180(e) | verified | （无机器检查项） | 人工确认年度评估记录与书面程序。 | ADMET 卡 / 记录 | `claims/*.claim.json` · `data/snapshots/*.meta.json` · `reports/admet_baseline_run.json` | yimeng2026/drug-line@62f11f33803212819f256546dfb7015f13b032f2 | 是（字段投影样例） | 机器不判定，附人工核查要点 |
| P211-M-211.180f-NOTIFICATION | 21 CFR 211.180(f) | verified | （无机器检查项） | 人工确认通报程序与记录。 | ADMET 卡 / 记录 | `claims/*.claim.json` · `data/snapshots/*.meta.json` · `reports/admet_baseline_run.json` | yimeng2026/drug-line@62f11f33803212819f256546dfb7015f13b032f2 | 是（字段投影样例） | 机器不判定，附人工核查要点 |
| P211-M-211.68a-CALIBRATION | 21 CFR 211.68(a) | verified | （无机器检查项） | 人工确认设备校准/检查程序与书面记录。 | ADMET 卡 / 记录 | `claims/*.claim.json` · `data/snapshots/*.meta.json` · `reports/admet_baseline_run.json` | yimeng2026/drug-line@62f11f33803212819f256546dfb7015f13b032f2 | 是（字段投影样例） | 机器不判定，附人工核查要点 |

## 3. 音乐域（kit `midi-musicxml`）

| 条款 id | 条款定位 | 核验 | 检查项 | 判据 / 核查要点 | 团队产物 | 产物位置 | 钉版 | 本仓实跑 | 边界 |
|---|---|---|---|---|---|---|---|---|---|
| MXML-DURATION-POSITIVE | musicxml.xsd · simpleType positive-divisions | verified | `music.duration_positive` | duration 与 divisions 必须为正 | MusicXML 导出 | `scoreir/export_musicxml.py`（仓内无已提交 `.musicxml`） | yimeng2026/score-universal-ir@b55358dd4f46f32327d45f1b16f48c5d21942651 | 否（仓内无该类产物） | PASS/FAIL 只针对该条款的可机器检查子集；不等于条款全部满足 |
| MXML-M-SEMANTICS | 待核（超出 XSD 约束范围） | unverified | （无机器检查项） | 人工或用专门工具确认每小节时值合计与拍号一致、声部与谱表引用正确等语义问题。 | MusicXML 导出 | `scoreir/export_musicxml.py`（仓内无已提交 `.musicxml`） | yimeng2026/score-universal-ir@b55358dd4f46f32327d45f1b16f48c5d21942651 | 否（仓内无该类产物） | 机器不判定，附人工核查要点 |
| MXML-M-XSD-VALIDATION | 待核（本工具未实现完整 XSD 校验） | unverified | （无机器检查项） | 用支持 XML Schema 的校验器（如 lxml / xmlschema）对 musicxml.xsd 做完整校验；本工具只覆盖上表列出的子集。 | MusicXML 导出 | `scoreir/export_musicxml.py`（仓内无已提交 `.musicxml`） | yimeng2026/score-universal-ir@b55358dd4f46f32327d45f1b16f48c5d21942651 | 否（仓内无该类产物） | 机器不判定，附人工核查要点 |
| MXML-MEASURE-NUMBER | musicxml.xsd · attributeGroup measure-attributes | verified | `music.measure_number` | measure 必须有 number 属性 | MusicXML 导出 | `scoreir/export_musicxml.py`（仓内无已提交 `.musicxml`） | yimeng2026/score-universal-ir@b55358dd4f46f32327d45f1b16f48c5d21942651 | 否（仓内无该类产物） | PASS/FAIL 只针对该条款的可机器检查子集；不等于条款全部满足 |
| MXML-NO-NAMESPACE | musicxml.xsd · xs:annotation | verified | `music.no_namespace` | 文档元素不得落在命名空间内 | MusicXML 导出 | `scoreir/export_musicxml.py`（仓内无已提交 `.musicxml`） | yimeng2026/score-universal-ir@b55358dd4f46f32327d45f1b16f48c5d21942651 | 否（仓内无该类产物） | PASS/FAIL 只针对该条款的可机器检查子集；不等于条款全部满足 |
| MXML-NOTE-DURATION-REQUIRED | musicxml.xsd · complexType note（含文档注释） | verified | `music.note_duration` | duration 的有无规则 | MusicXML 导出 | `scoreir/export_musicxml.py`（仓内无已提交 `.musicxml`） | yimeng2026/score-universal-ir@b55358dd4f46f32327d45f1b16f48c5d21942651 | 否（仓内无该类产物） | PASS/FAIL 只针对该条款的可机器检查子集；不等于条款全部满足 |
| MXML-NOTE-ORDER | musicxml.xsd · complexType note | verified | `music.note_order` | note 子元素顺序 | MusicXML 导出 | `scoreir/export_musicxml.py`（仓内无已提交 `.musicxml`） | yimeng2026/score-universal-ir@b55358dd4f46f32327d45f1b16f48c5d21942651 | 否（仓内无该类产物） | PASS/FAIL 只针对该条款的可机器检查子集；不等于条款全部满足 |
| MXML-PART-ID | musicxml.xsd · attributeGroup part-attributes / complexType score-part | verified | `music.part_id` | part 与 score-part 必须有 id 属性 | MusicXML 导出 | `scoreir/export_musicxml.py`（仓内无已提交 `.musicxml`） | yimeng2026/score-universal-ir@b55358dd4f46f32327d45f1b16f48c5d21942651 | 否（仓内无该类产物） | PASS/FAIL 只针对该条款的可机器检查子集；不等于条款全部满足 |
| MXML-PART-ID-REFERENCE | musicxml.xsd · part/@id 为 xs:IDREF，score-part/@id 为 xs:ID | verified | `music.part_id_reference` | part/@id 必须解析到 score-part/@id | MusicXML 导出 | `scoreir/export_musicxml.py`（仓内无已提交 `.musicxml`） | yimeng2026/score-universal-ir@b55358dd4f46f32327d45f1b16f48c5d21942651 | 否（仓内无该类产物） | PASS/FAIL 只针对该条款的可机器检查子集；不等于条款全部满足 |
| MXML-PART-LIST-REQUIRED | musicxml.xsd · complexType part-list | verified | `music.part_list` | part-list 必需且至少一个 score-part | MusicXML 导出 | `scoreir/export_musicxml.py`（仓内无已提交 `.musicxml`） | yimeng2026/score-universal-ir@b55358dd4f46f32327d45f1b16f48c5d21942651 | 否（仓内无该类产物） | PASS/FAIL 只针对该条款的可机器检查子集；不等于条款全部满足 |
| MXML-PART-REQUIRED | musicxml.xsd · 元素 score-partwise / part / measure | verified | `music.part_measures` | part 与 measure 的最少数量 | MusicXML 导出 | `scoreir/export_musicxml.py`（仓内无已提交 `.musicxml`） | yimeng2026/score-universal-ir@b55358dd4f46f32327d45f1b16f48c5d21942651 | 否（仓内无该类产物） | PASS/FAIL 只针对该条款的可机器检查子集；不等于条款全部满足 |
| MXML-ROOT-ELEMENT | musicxml.xsd · 全局元素 score-partwise / score-timewise | verified | `music.root_element` | 文档根元素 | MusicXML 导出 | `scoreir/export_musicxml.py`（仓内无已提交 `.musicxml`） | yimeng2026/score-universal-ir@b55358dd4f46f32327d45f1b16f48c5d21942651 | 否（仓内无该类产物） | PASS/FAIL 只针对该条款的可机器检查子集；不等于条款全部满足 |
| MXML-SCORE-HEADER-ORDER | musicxml.xsd · xs:group name="score-header" | verified | `music.header_order` | 头部子元素顺序 | MusicXML 导出 | `scoreir/export_musicxml.py`（仓内无已提交 `.musicxml`） | yimeng2026/score-universal-ir@b55358dd4f46f32327d45f1b16f48c5d21942651 | 否（仓内无该类产物） | PASS/FAIL 只针对该条款的可机器检查子集；不等于条款全部满足 |
| MXML-SCORE-PART-NAME | musicxml.xsd · complexType score-part | verified | `music.score_part_name` | score-part 必须有 part-name | MusicXML 导出 | `scoreir/export_musicxml.py`（仓内无已提交 `.musicxml`） | yimeng2026/score-universal-ir@b55358dd4f46f32327d45f1b16f48c5d21942651 | 否（仓内无该类产物） | PASS/FAIL 只针对该条款的可机器检查子集；不等于条款全部满足 |
| SMF-DIVISION | 待核（未取得 RP-001 正文，条款号未核） | unverified | `music.smf_division` | 观测时间分辨率字段 | MIDI 文件 | `dist/bloom-native/bian.mid` | yimeng2026/score-universal-ir@b55358dd4f46f32327d45f1b16f48c5d21942651 | 是（样例副本，仅观测） | 条款未核到公开原文：只输出观测值，永不判定 |
| SMF-END-OF-TRACK | 待核（未取得 RP-001 正文，条款号未核） | unverified | `music.smf_end_of_track` | 观测轨尾标记 | MIDI 文件 | `dist/bloom-native/bian.mid` | yimeng2026/score-universal-ir@b55358dd4f46f32327d45f1b16f48c5d21942651 | 是（样例副本，仅观测） | 条款未核到公开原文：只输出观测值，永不判定 |
| SMF-HEADER-CHUNK | 待核（未取得 RP-001 正文，条款号未核） | unverified | `music.smf_header` | 观测 MThd 头块 | MIDI 文件 | `dist/bloom-native/bian.mid` | yimeng2026/score-universal-ir@b55358dd4f46f32327d45f1b16f48c5d21942651 | 是（样例副本，仅观测） | 条款未核到公开原文：只输出观测值，永不判定 |
| SMF-M-SPEC-TEXT | 待核（未取得 RP-001 正文） | unverified | （无机器检查项） | 取得 RP-001 正文后，人工核对本工具对头块、轨块、变长增量时间与元事件的解析假设，再决定是否把 SMF 检查项升级为 verified。 | MIDI 文件 | `dist/bloom-native/bian.mid` | yimeng2026/score-universal-ir@b55358dd4f46f32327d45f1b16f48c5d21942651 | 是（样例副本，仅观测） | 机器不判定，附人工核查要点 |
| SMF-TRACK-CHUNK | 待核（未取得 RP-001 正文，条款号未核） | unverified | `music.smf_tracks` | 观测 MTrk 轨块 | MIDI 文件 | `dist/bloom-native/bian.mid` | yimeng2026/score-universal-ir@b55358dd4f46f32327d45f1b16f48c5d21942651 | 是（样例副本，仅观测） | 条款未核到公开原文：只输出观测值，永不判定 |


## 3.5 归属域（kit `deed-quota`）

规范来源：`evidence-schema` docs/41（SID v1.2 提案；自布规范，非外部标准）。
本域检查宣告卡片的归属算术层：ground 字段义务、ground 句无损形态、R4 推理禁令。

| clause_id | locator | verification | check_id | 判据 |
| --- | --- | --- | --- | --- |
| `DQ-GROUND-FIELD` | docs/41 §7 | verified | `dq.ground_field` | 宣告专名必须携带 ground 句 |
| `DQ-GROUND-LOSSLESS` | docs/41 §3 | verified | `dq.ground_lossless` | ground 句无损：主语指称+动作词，无合并残留形容词 |
| `DQ-R4-PROHIBITION` | docs/41 §2 | verified | `dq.r4_claim` | 禁止统计→理解推理（R4 层不存在） |

人工核查：`DQ-THRESHOLD-GOV`（阈值治理，NOT_VERIFIED 恒定，见 prereg §4.4）。


## 4. Lean 证明（TOE-SYLVA / PFE / FLORA）

**三个域的条款都不适用于 Lean 证明产物，本仓不对其做任何条款符合性判定。** 这不是遗漏，是边界：

| 问题 | 回答 |
|---|---|
| IFC / ISO 19650 条款 | 约束的是 BIM 交换文件与信息管理过程，与形式化证明无关 |
| 21 CFR 11 / 211 / Annex 11 条款 | 约束的是 GMP 记录与计算机化系统；Lean 证明不是 GMP 记录，也不是受监管系统 |
| MusicXML / SMF 条款 | 约束的是乐谱与 MIDI 交换文件，与形式化证明无关 |

相邻的、**可以**说的两件事（都不构成条款映射）：

1. **证据等级**：`evidence-schema` 的五级量表里，`lake build` + `#print axioms` 回执对应 `machine_checked`；
   其边界（形式化命题与自然语言命题不等价、公理未被核验）由 `evidence-schema/docs/01-evidence-levels.md`
   与 `docs/formalization-assurance-alignment.md` 规定。本仓的 PASS/FAIL 同样停在 `machine_checked`。
2. **Annex 11 §4 Validation 只是「可能相关」**：验证文档应覆盖生命周期相关步骤。Lean 证明可以作为
   某个软件组件的**验证证据之一**，但它既不是验证文档，也不等于该条款被满足——本仓**不**把它写进
   `gxp-data-integrity` 的任何检查项。

待核项：`TOE-SYLVA` 与 `PFE` 的钉版提交取自 `evidence-schema/docs/08-coverage-matrix.md` 登记的提交
（`TOE-SYLVA@423836ba6f0c82dfa32dc4dc3f3fb094fbd70a26`、`PFE@eea60642e75a030326d67ecb93364b59907a8af5`）；
`FLORA` 的提交本环境未核，标 **待核**。

## 5. 本仓实跑结果（来自已提交的期望回执）

来源：`kits/*/expected/*.receipt.json`，由 `python tools/verify_samples.py --write` 生成。
这些数字描述的是**本仓夹具与团队产物副本**上的复算结果，不是对任何项目的评价。

| kit | 样例 | 类型 | 输入 sha256 | PASS | FAIL | NOT_VERIFIED | FAIL 明细 | core_sha256 |
|---|---|---|---|---|---|---|---|---|
| `gxp-data-integrity` | `card_missing_evidence.json` | 合成夹具 | c48e46eaef536b92 | 0 | 0 | 46 | — | 4d8ebf3758705591 |
| `gxp-data-integrity` | `card_ok.json` | 合成夹具 | 550b68c6c827ce59 | 30 | 0 | 16 | — | a5d234e4af8089ab |
| `gxp-data-integrity` | `card_team_drug_line_projection.json` | 合成夹具 | 0a491c132569a6b5 | 0 | 0 | 46 | — | 4b6e6d7ff7e07e62 |
| `gxp-data-integrity` | `card_violations.json` | 合成夹具 | 3b79697cd76bc71b | 0 | 30 | 16 | `gxp.a11_accuracy_check`, `gxp.a11_audit_reason`, `gxp.a11_audit_review`, `gxp.a11_backup`, `gxp.a11_builtin_checks`, `gxp.a11_change_control`, `gxp.a11_operator_identity`, `gxp.a11_security`, `gxp.a11_sig_link`, `gxp.a11_sig_time`, `gxp.a11_storage`, `gxp.a11_validation_doc`, `gxp.fda_audit_trail_def`, `gxp.p11_access`, `gxp.p11_audit_retention`, `gxp.p11_audit_trail`, `gxp.p11_authority`, `gxp.p11_copies`, `gxp.p11_retrieval`, `gxp.p11_sig_datetime`, `gxp.p11_sig_linking`, `gxp.p11_sig_meaning`, `gxp.p11_sig_name`, `gxp.p11_validation`, `gxp.p211_authorized_changes`, `gxp.p211_availability`, `gxp.p211_backup`, `gxp.p211_io_verification`, `gxp.p211_original_or_copy`, `gxp.p211_retention` | e9a800a2a84a82db |
| `ifc-iso19650` | `minimal_ok.ifc` | 合成夹具 | 824ce0f52b49e64a | 11 | 0 | 10 | — | f4e05273b0844378 |
| `ifc-iso19650` | `team_ai_revit_mecha_room.ifc` | 团队产物副本 | 639f25a360f89a99 | 9 | 2 | 10 | `ifc.context_north2d`, `ifc.spatial_decomposition` | 6e0b019a26fe108a |
| `ifc-iso19650` | `unsupported_ifc4x3.ifc` | 合成夹具 | c37604e3eaa6d8ab | 0 | 0 | 21 | — | 18b606a7f78b358b |
| `ifc-iso19650` | `violations.ifc` | 合成夹具 | 23efda015fb7f5d2 | 1 | 10 | 10 | `ifc.aggregate_no_self_reference`, `ifc.context_north2d`, `ifc.guid_length`, `ifc.guid_unique`, `ifc.project_correct_context`, `ifc.project_has_name`, `ifc.project_no_decomposition`, `ifc.single_project`, `ifc.spatial_decomposition`, `ifc.unit_assignment` | c212b299ca36e178 |
| `midi-musicxml` | `bad_root.xml` | 合成夹具 | 5f5a6373907ef26e | 1 | 1 | 17 | `music.root_element` | 7a5ba17d47ff068b |
| `midi-musicxml` | `minimal_ok.musicxml` | 合成夹具 | 4dc573e8abdc912b | 12 | 0 | 7 | — | a011040b448c0a11 |
| `midi-musicxml` | `team_score_bian.mid` | 团队产物副本 | 45720a14c9837500 | 0 | 0 | 19 | — | 3ec487836fd670f6 |
| `midi-musicxml` | `timewise.musicxml` | 合成夹具 | f9c762079d0b3d6a | 12 | 0 | 7 | — | aa96d9a4ab48f0f7 |
| `midi-musicxml` | `violations.musicxml` | 合成夹具 | ca71709838089e8b | 2 | 10 | 7 | `music.duration_positive`, `music.header_order`, `music.measure_number`, `music.no_namespace`, `music.note_duration`, `music.note_order`, `music.part_id_reference`, `music.part_list`, `music.part_measures`, `music.score_part_name` | a57b252592cf41a9 |

## 6. 团队产物上的真实发现

### 6.1 `ai-revit-refactored/examples/mecha_room.ifc`（IFC4，IfcOpenShell 0.9.0 导出）

| 检查项 | 结果 | 事实 | 依据 |
|---|---|---|---|
| `ifc.context_north2d` | FAIL | `#4=IFCGEOMETRICREPRESENTATIONCONTEXT(...TrueNorth=#3)`，而 `#3=IFCDIRECTION((0.,1.,0.))` 有 **3 个**分量 | `IFC4-CONTEXT-NORTH2D`（EXPRESS WHERE North2D 要求 `HIINDEX(TrueNorth.DirectionRatios) = 2`） |
| `ifc.spatial_decomposition` | FAIL | 两个 `IfcSpace`（`#626`、`#669`）没有出现在任何 `IfcRelAggregates` 的 `RelatedObjects` 里 | `IFC4-SPATIAL-DECOMPOSITION-WR41`（要求 `HIINDEX(Decomposes) = 1`） |
| 其余 9 项 | PASS | 86 个 `IfcRoot` 实例的 `GlobalId` 均为 22 字符且互不重复；单项目、项目有 `Name`、单位类型无重复等 | 见 §1 |

本仓不评价这两项 FAIL 对项目的影响，也不提出修改方案；只记录「按已核条款的可机器检查子集，本工具在该文件上观察到什么」。

### 6.2 `score-universal-ir/dist/bloom-native/bian.mid`

四个 SMF 检查项全部 `NOT_VERIFIED(clause_unverified)`，只输出观测值：头块长度 6、`format=1`、
声明 `ntrks=61` 且实际 61 个 `MTrk` 块、`division=480`（非 SMPTE）、61 轨全部以轨尾元事件结束、无解析错误。
**这些观测值不是符合性判定**：RP-001 正文未取得，本工具对 `.mid` 的解析依赖未核的结构假设。

### 6.3 `drug-line` 产物的字段投影

投影卡片只填了能从 `data/snapshots/caco2_wang.meta.json` 直接读到的 `record.sha256`
（`59b851ec…`）与 `created_at`（`2026-12-15T10:54:26Z`），其余字段留空，因此 30 个机器检查项全部
`NOT_VERIFIED(input_missing)`。这是 gap 报告：记录级数据完整性证据（审计轨迹、签名、保留期、
访问控制等）在当前 `drug-line` 产物中不存在，本工具不做替代推断。

## 7. 边界

- **不构成认证**：本文件与本工具的回执都不是认证、审计结论或法律意见。
- **不编造条款号**：所有条款 id 都能在 `standards/catalog.yaml` 找到来源；核不到的写「待核」。
- **PASS 不等于条款满足**：检查项只覆盖条款的可机器检查子集，且该子集是本仓解释。
- **NOT_VERIFIED 不等于通过**：未验证项清单见 `reports/not_verified.json`。
- **团队产物不是本仓的证据**：团队产物只作为被检查对象出现，其正确性由各自仓库负责。
