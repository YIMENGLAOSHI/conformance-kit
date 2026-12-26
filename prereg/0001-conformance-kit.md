# 预注册 0001：跨领域「标准即代码」符合性工具包 v0.1

- 编号：`0001-conformance-kit`
- 状态：**预注册**（本文件先于任何检查脚本、样例结果与回执提交，见 git 历史）
- 范围：IFC/ISO 19650、药品数据完整性/GxP、MIDI/MusicXML 三个域的符合性检查工具包
- 变更规则：结果与本文件不一致时，**不得**修改本文件去迁就结果；必须新开预注册编号

## 0. 目的

把三个领域的公开标准条款变成**可机器检查、可复算、可追溯**的符合性工具包：

1. `standards/catalog.yaml`：标准条目与条款登记（id、名称、版本、发布机构、来源链接、适用范围、可机器检查条款、人工核查条款）。
2. `kits/<domain>/`：每个域一个可执行 kit（检查脚本、样例输入、期望输出、失败信息模板、`NOT_VERIFIED` 处理）。
3. 统一 CLI：`python -m conformance.run --kit <domain> --input <path> --receipt <out.json>`，回执含标准版本、条款、输入哈希、结果、时间。
4. `docs/STANDARDS-MAP.md`：条款 → 检查项 → 团队仓库产物的映射。
5. 测试 + CI：三个 kit 的样例必须可复算，回执必须确定。

本预注册只回答一个问题：

> 在**只允许引用可公开核到的条款原文**这一约束下，三个域各自能机器判定到什么程度？不能判定的部分如何诚实地落到 `NOT_VERIFIED` 与人工核查清单？

## 1. 硬边界（不可协商）

- **不冒充认证机构。** 本工具包不是认证、不是审计结论、不构成合规证明；回执与文档必须显式写明这一点。
- **不编造标准号与条款号。** 条款必须能追溯到公开来源；核不到的写 `unverified`，并在 locator 里写「待核」。
- **不输出、不存储任何访问令牌。** 仓库内不得出现令牌形态字符串（由 `tests/test_no_secrets.py` 扫描）。
- **只有 `verified` 条款允许产出 PASS/FAIL。** `title_only` 与 `unverified` 条款的检查项一律 `NOT_VERIFIED`，可以附带 `observed` 观测值，但观测值**不是**判定。
- **人工核查条款永远是 `NOT_VERIFIED`（`reason=manual_review`）**，附人工核查要点。
- **样例是夹具，不是证据。** `synthetic: true` 的样例回执证据等级上限为 `executed`（对齐 `evidence-schema` 不变量 4）。

## 2. 状态口径（预注册，事后不得放宽）

| 状态 | 含义 | 不应推断为 |
| --- | --- | --- |
| `PASS` | 输入提供了该检查项所需数据，且在本工具对该条款的**可机器检查子集**解释下未发现违反 | 条款全部满足；产品合规；已认证 |
| `FAIL` | 输入提供了所需数据，且在该解释下发现违反 | 违法；产品不合格；不可修复 |
| `NOT_VERIFIED` | 本工具无法判定（原因见 `reason`） | 通过；不通过；可以忽略 |

`NOT_VERIFIED` 的 `reason` 枚举（预注册）：

| reason | 含义 |
| --- | --- |
| `clause_unverified` | 条款未核到公开原文（`title_only` / `unverified`），禁止产出 PASS/FAIL |
| `manual_review` | 人工核查条款，机器不判定 |
| `input_missing` | 输入没有提供该检查项所需的数据 |
| `not_applicable` | 该检查项不适用于此输入类型（例如对 `.mid` 跑 MusicXML 检查） |
| `unsupported` | 本工具不支持该构造（例如非 IFC4 的 `FILE_SCHEMA`、压缩 `.mxl`） |
| `parse_error` | 输入无法被本工具解析 |
| `not_implemented` | 检查项已登记但未实现 |

退出码（预注册）：

| 退出码 | 含义 |
| --- | --- |
| 0 | 没有 `FAIL`（可以含 `NOT_VERIFIED`） |
| 1 | 至少一项 `FAIL` |
| 2 | 用法或 I/O 错误 |
| 3 | 仅在 `--strict` 下：没有 `FAIL` 但存在 `NOT_VERIFIED` |

## 3. 条款核验三级

| 级别 | 含义 | 允许的检查结果 |
| --- | --- | --- |
| `verified` | 条款原文（或规范性定义）已从公开来源逐字核对，记录了 `source_url`、`retrieved` 与 `quote` | PASS / FAIL / NOT_VERIFIED |
| `title_only` | 条款号与标题可核，正文未核（付费标准） | 仅 NOT_VERIFIED |
| `unverified` | 未能从公开来源核对 | 仅 NOT_VERIFIED |

本工具对「条款可机器检查子集」的解释是**本仓解释**，不是标准原文的等价形式化；这一限制写入每份回执的 `disclosures`。

## 4. 预注册的检查项清单

每个检查项声明 `check_id` 与其绑定的 `clause_id`（条款 id 必须存在于 `standards/catalog.yaml`）。检查项与条款的绑定关系以代码为准，`tests/test_catalog.py` 断言：检查项引用的条款都存在；目录里每个可机器检查条款都至少被一个检查项覆盖（不出现孤儿条款）。

### 4.1 `ifc-iso19650`

| check_id | clause_id | 判据（预注册） |
| --- | --- | --- |
| `ifc.step_encoding` | `ISO10303-21-CLEAR-TEXT` | 观测 ISO-10303-21 交换结构；条款未核 → NOT_VERIFIED |
| `ifc.guid_length` | `IFC4-GUID-LENGTH` | 每个 `IfcRoot` 子类实例的 `GlobalId` 恰为 22 字符 |
| `ifc.guid_charset` | `IFC4-GUID-CHARSET` | 观测 `GlobalId` 字符集；条款未核 → NOT_VERIFIED |
| `ifc.guid_unique` | `IFC4-GUID-UNIQUE` | `GlobalId` 在全文件 `IfcRoot` 实例中唯一 |
| `ifc.single_project` | `IFC4-SINGLE-PROJECT` | 全文件 `IfcProject` 实例数 ≤ 1 |
| `ifc.project_has_name` | `IFC4-PROJECT-HAS-NAME` | 每个 `IfcProject` 的 `Name` 存在 |
| `ifc.project_no_decomposition` | `IFC4-PROJECT-NO-DECOMPOSITION` | `IfcProject` 不作为任何 `IfcRelAggregates` 的 `RelatedObjects` |
| `ifc.project_correct_context` | `IFC4-PROJECT-CORRECT-CONTEXT` | `IfcProject.RepresentationContexts` 中不得有 `IfcGeometricRepresentationSubContext` |
| `ifc.aggregate_no_self_reference` | `IFC4-AGGREGATE-NO-SELF-REFERENCE` | `IfcRelAggregates` 的 `RelatingObject` 不出现在自身 `RelatedObjects` 中 |
| `ifc.spatial_decomposition` | `IFC4-SPATIAL-DECOMPOSITION-WR41` | 空间结构元素恰被一个 `IfcRelAggregates` 分解，且 `RelatingObject` 是 `IfcProject` 或空间结构元素 |
| `ifc.context_north2d` | `IFC4-CONTEXT-NORTH2D` | `IfcGeometricRepresentationContext.TrueNorth` 若存在，其 `DirectionRatios` 恰为 2 个 |
| `ifc.context_same_wcs` | `IFC4-CONTEXT-SAME-WCS` | 多个几何表达上下文必须共享同一 `WorldCoordinateSystem` 与 `Precision`；需要几何比较时记 `NOT_VERIFIED` |
| `ifc.unit_assignment` | `IFC4-UNIT-ASSIGNMENT-WR01` | `IfcUnitAssignment` 内同一 `UnitType`（非 `USERDEFINED`）不得重复；`IfcMonetaryUnit` ≤ 1 |

### 4.2 `gxp-data-integrity`

输入是「数据完整性卡片」（记录级 JSON 投影）。字段缺失一律 `NOT_VERIFIED(input_missing)`，不得记 FAIL。

| check_id | clause_id | 判据（预注册） |
| --- | --- | --- |
| `gxp.p11_validation` | `P11-11.10a-VALIDATION` | 声明系统验证证据（报告引用 + 版本） |
| `gxp.p11_copies` | `P11-11.10b-COPIES` | 声明可生成人可读与电子两份副本 |
| `gxp.p11_retrieval` | `P11-11.10c-RETENTION` | 声明记录在保留期内可准确、即时检索 |
| `gxp.p11_access` | `P11-11.10d-ACCESS` | 声明访问控制机制，且授权人员清单非空 |
| `gxp.p11_audit_trail` | `P11-11.10e-AUDIT-TRAIL` | 审计轨迹为计算机生成、带时间戳；每条含操作者、动作、时间；修改/删除保留旧值（不掩盖既有信息） |
| `gxp.p11_audit_retention` | `P11-11.10e-AUDIT-RETENTION` | 审计轨迹保留期 ≥ 记录保留期 |
| `gxp.p11_authority` | `P11-11.10g-AUTHORITY` | 每条审计/签名动作声明权限依据，且该角色被授权执行该动作 |
| `gxp.p11_sig_name` | `P11-11.50a1-NAME` | 每个签名含签署人印刷姓名 |
| `gxp.p11_sig_datetime` | `P11-11.50a2-DATETIME` | 每个签名含签署日期与时间 |
| `gxp.p11_sig_meaning` | `P11-11.50a3-MEANING` | 每个签名含含义（审核/批准/责任/作者） |
| `gxp.p11_sig_linking` | `P11-11.70-LINKING` | 每个签名绑定到记录哈希，且与记录哈希一致 |
| `gxp.p211_authorized_changes` | `P211-211.68b-AUTHORIZED-CHANGES` | 审计轨迹中的每个操作者都在授权人员清单内 |
| `gxp.p211_io_verification` | `P211-211.68b-IO-VERIFICATION` | 声明输入/输出准确性核对的方法、频率与依据 |
| `gxp.p211_backup` | `P211-211.68b-BACKUP` | 声明备份文件存在 |
| `gxp.p211_retention` | `P211-211.180a-RETENTION` | 记录保留期 ≥ 批有效期 + 1 年 |
| `gxp.p211_availability` | `P211-211.180c-AVAILABILITY` | 声明记录在保留期内可随时供授权检查 |
| `gxp.p211_original_or_copy` | `P211-211.180d-ORIGINAL-OR-TRUE-COPY` | 声明为原始记录，或声明真实副本及其方式 |
| `gxp.a11_validation_doc` | `A11-4.1-VALIDATION-DOC` | 声明验证文档覆盖生命周期相关步骤 |
| `gxp.a11_change_control` | `A11-4.2-CHANGE-CONTROL-DEVIATIONS` | 声明变更控制记录与偏差报告 |
| `gxp.a11_builtin_checks` | `A11-5-BUILT-IN-CHECKS` | 声明与外部系统交换数据时的内置校验 |
| `gxp.a11_accuracy_check` | `A11-6-ACCURACY-CHECK` | 每条标记为关键的人工录入数据都有附加准确性核对 |
| `gxp.a11_storage` | `A11-7.1-STORAGE` | 声明物理与电子两种保护手段，以及可访问性/可读性/准确性检查 |
| `gxp.a11_backup` | `A11-7.2-BACKUP` | 声明定期备份，以及备份完整性与恢复能力的检查 |
| `gxp.a11_audit_reason` | `A11-9-AUDIT-TRAIL-REASON` | 每条修改/删除的 GMP 相关数据都有记录在案的理由 |
| `gxp.a11_audit_review` | `A11-9-AUDIT-TRAIL-REVIEW` | 声明审计轨迹可读且已被定期审核（审核人 + 时间） |
| `gxp.a11_security` | `A11-12.1-SECURITY` | 声明物理与/或逻辑访问控制 |
| `gxp.a11_operator_identity` | `A11-12.4-OPERATOR-IDENTITY` | 每条审计条目记录操作者身份与日期时间 |
| `gxp.a11_sig_link` | `A11-14b-SIGNATURE-LINK` | 签名与记录永久绑定 |
| `gxp.a11_sig_time` | `A11-14c-SIGNATURE-TIME` | 签名含应用时间与日期 |
| `gxp.fda_audit_trail_def` | `FDA-DI-Q1c-AUDIT-TRAIL-DEF` | 审计轨迹含操作者、时间、动作与新旧值，足以重建事件过程 |

### 4.3 `midi-musicxml`

| check_id | clause_id | 判据（预注册） |
| --- | --- | --- |
| `music.root_element` | `MXML-ROOT-ELEMENT` | 根元素为 `score-partwise` 或 `score-timewise` |
| `music.header_order` | `MXML-SCORE-HEADER-ORDER` | 头部子元素顺序符合 `score-header` 序列 |
| `music.part_list` | `MXML-PART-LIST-REQUIRED` | 恰有一个 `part-list`，位于所有 `part` 之前，且至少一个 `score-part` |
| `music.score_part_name` | `MXML-SCORE-PART-NAME` | 每个 `score-part` 含 `part-name` |
| `music.part_measures` | `MXML-PART-REQUIRED` | `score-partwise` 至少一个 `part`，每个 `part` 至少一个 `measure` |
| `music.measure_number` | `MXML-MEASURE-NUMBER` | 每个 `measure` 有 `number` 属性 |
| `music.part_id` | `MXML-PART-ID` | 每个 `part` 有 `id` 属性；每个 `score-part` 有 `id` 属性 |
| `music.part_id_reference` | `MXML-PART-ID-REFERENCE` | `part/@id` 必须解析到某个 `score-part/@id` |
| `music.note_order` | `MXML-NOTE-ORDER` | `note` 子元素顺序符合 XSD 序列 |
| `music.note_duration` | `MXML-NOTE-DURATION-REQUIRED` | 非 grace 音符必须有 `duration`；grace 音符不得有 `duration` |
| `music.duration_positive` | `MXML-DURATION-POSITIVE` | `duration` 与 `divisions` 取值 > 0 |
| `music.no_namespace` | `MXML-NO-NAMESPACE` | MusicXML 4.0 XSD 无命名空间；文档元素不得落在命名空间内 |
| `music.smf_header` | `SMF-HEADER-CHUNK` | 观测 `MThd` 头块；条款未核 → NOT_VERIFIED |
| `music.smf_tracks` | `SMF-TRACK-CHUNK` | 观测 `MTrk` 轨块；条款未核 → NOT_VERIFIED |
| `music.smf_end_of_track` | `SMF-END-OF-TRACK` | 观测轨尾元事件；条款未核 → NOT_VERIFIED |
| `music.smf_division` | `SMF-DIVISION` | 观测 division 字段；条款未核 → NOT_VERIFIED |

### 4.4 `deed-quota`

输入是「宣告卡片」（announcement-card JSON）。规范来源为生态自布文档
`evidence-schema` docs/41（SID v1.2 提案，main 在册）；本 kit 只判语料层，
不判断任何主体的实际认知（R4 自洽）。

| check_id | clause_id | 判据（预注册） |
| --- | --- | --- |
| `dq.ground_field` | `DQ-GROUND-FIELD` | `subject` 非空而 `ground` 为空 → FAIL；`ground` 字段缺失 → NOT_VERIFIED(input_missing)；无专名宣告 → PASS（义务不触发） |
| `dq.ground_lossless` | `DQ-GROUND-LOSSLESS` | ground 句须含主语指称与动作词（发现/证明/提出/…），且不含合并残留形容词（iconic/legendary/传奇/顶流/…）；无 ground 可检时 PASS（状态由上一条款判） |
| `dq.r4_claim` | `DQ-R4-PROHIBITION` | `claims[]` 与 `text` 中禁止「统计名词 +（说明|证明|意味着|表明|可见）+ 认知名词」推理模式；命中即 FAIL |

人工核查条款：`DQ-THRESHOLD-GOV`（空洞比阈值的设定与修订属域治理决定，
任何阈值变更须重跑历史样本并披露判定翻转数）。

## 5. 样例与期望输出

- 每个 kit 至少三类样例：**合规**（预期无 FAIL）、**违规**（预期指定 FAIL）、**未核/不适用**（预期指定 NOT_VERIFIED）。
- 期望输出（`kits/<domain>/expected/*.receipt.json`）由脚本生成后提交，**禁止手写表体**；`tools/verify_samples.py` 在 CI 中复算并逐字节比对。
- 回执确定性判据：同一输入两次运行，`core_sha256` 必须一致；固定 `--generated-at` 后整份回执必须逐字节一致。

## 6. 停止条件

1. 任何检查项引用了目录里不存在的条款 → 停止，先修目录或检查项。
2. 任何 `title_only` / `unverified` 条款产出 PASS 或 FAIL → 停止，这是硬边界被破坏。
3. 样例复算与期望输出不一致 → 停止；不得改期望去迁就实现，除非新开预注册。
4. 目录里的条款原文与来源不一致 → 停止，先降级为 `unverified` 再继续。
5. 无法取得权威文本（如需注册的规范下载）→ 记 `unverified`，**不**用二手转述顶替。

## 7. 排除项

- 不做认证、不做法律结论、不做合规咨询。
- 不实现完整 XSD 校验、不实现完整 IFC 几何校验；能力边界一律显式记 `NOT_VERIFIED`。
- 不把团队仓库产物当作本仓的证据来源：团队产物只作为**被检查对象**出现在样例与映射里，其正确性由各自仓库负责。

## 8. 证据分级（对齐 `evidence-schema` 五级量表）

| 本工具产出 | 最高可声称 | 依据 |
| --- | --- | --- |
| 对真实输入的 PASS/FAIL 回执 | `machine_checked` | 确定性校验器 + 固定输入 + 机器回执；范围仅限「本工具对该条款子集的判定」 |
| 仅含 `NOT_VERIFIED` 的回执 | `executed` | 工具真实运行并留下输出，但不构成对条款的判定 |
| `synthetic: true` 样例回执 | `executed` | `evidence-schema` 不变量 4：mock/自算示例不得越级 |

任何情况下都**不得**声称 `numerically_reproduced` 或 `externally_validated`。

## 9. 复现命令

```bash
python -m pytest -q                                   # 单元测试（含目录/检查项一致性、令牌扫描）
python tools/verify_samples.py                        # 复算四个 kit 的样例 + 回执确定性
python tools/build_tables.py --check                  # 表体生成器漂移检查
python -m conformance.run --kit ifc-iso19650 --input kits/ifc-iso19650/samples/minimal_ok.ifc --receipt /tmp/r.json
```
