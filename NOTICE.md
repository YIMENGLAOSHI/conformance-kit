# NOTICE

本仓库是**规范与工具仓库**：只放标准目录、检查器、样例与映射，不放业务代码。

## 1. 标准文本

- 本仓**不复制任何标准全文**。`standards/catalog.yaml` 里的 `quote` 字段是短原文摘录，
  只用于可追溯性（指明本工具判定依据的是哪句话），版权归各自发布机构所有。
  单条 `quote` 不超过 600 字符；本版最长为 484 字符（`P211-M-211.180f-NOTIFICATION`），
  这两个数字由 `tests/test_quotes.py` 对着目录与 17 份回执核。
- 各标准的名称、版本与状态取自其发布机构的公开页面（链接见 `standards/catalog.yaml` 的 `source_urls`）。
- **未随仓分发**的规范文件：buildingSMART IFC4 ADD2 TC1 的 EXPRESS 源文件、MusicXML 4.0 的 XSD、
  EU GMP Annex 11 与 FDA 数据完整性指南的 PDF。它们只被**读取**用于核对条款原文；钉版哈希登记在
  [`UPSTREAM.md`](UPSTREAM.md)。

## 2. 派生内容

| 派生内容 | 来源 | 说明 |
|---|---|---|
| `kits/ifc-iso19650/schema/ifc4_add2_tc1_entities.json` | buildingSMART International · IFC4 ADD2 TC1 EXPRESS（`buildingSMART/Standards-builds`） | 由 `tools/extract_ifc_schema.py` 生成的**结构索引**：实体名、抽象标志、直接超类型、属性顺序（可选/派生标记）、WHERE/UNIQUE 规则名。**不含 EXPRESS 原文**。EXPRESS 源文件版权归 buildingSMART International Limited；其版权声明允许在软件开发中使用并注明出处。 |
| `conformance/step.py` | ISO 10303-21 明文编码的公开示例与团队产物 | 本仓自写的解析器；ISO 10303-21 正文未取得，解析假设写入回执 `disclosures`。 |
| `conformance/receipt.py` 的规范化哈希算法 | [`ria-lint`](https://github.com/yimeng2026/ria-lint) · `src/ria_lint/receipt.py` | 沿用 `sort_keys + ensure_ascii=False + 紧凑分隔符 + UTF-8` 的 `sha_obj` 约定，未复制代码。 |
| 证据等级口径 | [`evidence-schema`](https://github.com/yimeng2026/evidence-schema) · `mappings/levels.json` | 沿用五级量表与「mock / 自算示例不得越级」不变量，未复制 schema。 |

## 3. 团队产物副本

以下文件是**逐字节副本**，只作为被检查对象；版权归原仓库作者（MIT）：

| 本仓路径 | 来源 |
|---|---|
| `kits/ifc-iso19650/samples/team_ai_revit_mecha_room.ifc` | `yimeng2026/ai-revit-refactored` · `examples/mecha_room.ifc` |
| `kits/midi-musicxml/samples/team_score_bian.mid` | `yimeng2026/score-universal-ir` · `dist/bloom-native/bian.mid` |

来源提交与 SHA-256 登记在各自样例的 `.meta.json` 与 [`UPSTREAM.md`](UPSTREAM.md)；
`tests/test_samples_recompute.py` 断言副本与登记哈希一致。

`kits/gxp-data-integrity/samples/card_team_drug_line_projection.json` **不是**副本，而是本仓对
`yimeng2026/drug-line` 产物的**字段投影**（只填了能从其 `data/snapshots/caco2_wang.meta.json`
直接读到的两个值），文件内已注明。

## 4. 本仓原创内容

以下内容为本仓原创，采用 MIT 许可证：

- `standards/catalog.yaml` 的条目组织与核验记录；
- `conformance/` 下的全部代码；
- `kits/*/messages.json`、合成样例与期望回执；
- `prereg/`、`docs/`、`tests/`、`tools/`、`reports/`。

## 5. 边界

- 本仓不认可任何标准发布机构之外的个人解读，也不认可团队仓库的任何科学、工程或合规主张。
- 样例中的厂商、人员、编号与数值均为虚构夹具数据。
- 本仓不是认证机构，不提供认证、审计或法律服务。
