# UPSTREAM —— 上游来源登记

本文件登记本仓读取过的**标准来源**与**团队产物**（钉版提交与哈希），以及本仓沿用的**上游约定**。
标准侧的版本变化记录在 [`standards/CHANGELOG.md`](standards/CHANGELOG.md)。

## 1. 标准来源（核验日期 2026-12-15；归属域条目 2026-12-21）

| 目录 id | 版本 | 来源链接 | 本环境取得的文件与 SHA-256 | 核验级别 |
|---|---|---|---|---|
| `ifc4-add2-tc1` | IFC4 ADD2 TC1 | https://raw.githubusercontent.com/buildingSMART/Standards-builds/main/IFC/RELEASE/IFC4/ADD2_TC1/EXPRESS/IFC4.exp （git blob `c455f1cc48997c4d672228d58ec41d12504cb685`） | `IFC4.exp` · `a3e46d39a85c2b683e7167572165d74b4ff6f8ef7e7c1e7f314a4980a63c9edb` | verified（EXPRESS 原文） |
| `iso-16739-1-2018` | ISO 16739-1:2018（Edition 1, 2018-11，已撤回） | https://www.iso.org/standard/70303.html | 仅公开页面 | verified（仅摘要） |
| `iso-16739-1-2024` | ISO 16739-1:2024（Edition 2, 2024-03） | https://www.iso.org/standard/84123.html | 仅公开页面 | title_only |
| `iso-10303-21` | 1994 第 1 版已撤回；现行版本待核 | https://www.iso.org/standard/20580.html | 仅条目页 | unverified |
| `iso-19650-1-2018` | ISO 19650-1:2018（Edition 1, 2018-12） | https://www.iso.org/standard/68078.html | 仅公开页面 | title_only |
| `iso-19650-2-2018` | ISO 19650-2:2018（Edition 1, 2018-12） | https://www.iso.org/standard/68080.html | 仅公开页面 | title_only |
| `us-21cfr11` | eCFR current（Title 21 up to date as of 2026-12-11） | https://www.ecfr.gov/current/title-21/chapter-I/subchapter-A/part-11 | §11.10 / §11.50 / §11.70 页面 | verified |
| `us-21cfr211` | eCFR current（Title 21 up to date as of 2026-12-10） | https://www.ecfr.gov/current/title-21/chapter-I/subchapter-C/part-211 | §211.68 / §211.180 页面 | verified |
| `eu-gmp-annex11` | revision 1（2011-06-30 起适用） | https://health.ec.europa.eu/system/files/2016-11/annex11_01-2011_en_0.pdf | `annex11_01-2011_en_0.pdf` · `8ec11211ba33bf88ad4e71acc6bf60fd0e7823cfa495b116872e2c287e4aebbb` | verified |
| `fda-di-guidance-2018` | December 2018 | https://www.fda.gov/media/119267/download | `Data Integrity and Compliance With Drug CGMP Q&A` · `1b5074c592ed75035022566b6e151c219b5b6349414beaf4229e73117a0997c6` | verified |
| `musicxml-4.0` | 4.0（2021-06-01） | https://www.w3.org/2021/06/musicxml40/ · XSD 取自 https://raw.githubusercontent.com/w3c/musicxml/gh-pages/schema/musicxml.xsd | `musicxml.xsd` · `4ff8897da018229286deca9ae4f6d34a45bf80bef3616fd985cb22d5c82db211` | verified（XSD） |
| `midi-smf-1.0` | RP-001 v1.0 | https://midi.org/standard-midi-files-specification/ | **未取得正文** | unverified |
| `sid-attribution-v1.2` | proposal-2026-12-21（SID v1.2 提案 · docs/41，`evidence-schema` PR #61 已合并） | https://github.com/YIMENGLAOSHI/evidence-schema/blob/main/docs/41-sid-doctrine-v1.2-proposal.md | 仅 GitHub 正文（未落盘副本） | verified（生态自布规范原文） |

说明：`sid-attribution-v1.2` 是本生态自布的规范（`evidence-schema` 的 docs/41），不是外部标准；它的 `verified` 只表示逐字引文与那份文件一致。

说明：上述文件只在核验时被读取，**不随仓分发**（EXPRESS 派生的结构索引除外，见 [`NOTICE.md`](NOTICE.md)）。

## 2. 团队产物（被检查对象）

| 本仓样例 | 来源仓 | 路径 | 提交 | SHA-256 |
|---|---|---|---|---|
| `kits/ifc-iso19650/samples/team_ai_revit_mecha_room.ifc` | `YIMENGLAOSHI/ai-revit-refactored` | `examples/mecha_room.ifc` | `bdc87b8a4905cd6d0fa2bbe8e9eb42109131c208` | `639f25a360f89a999b3c09c73543a90d3737f05bb9a4a5b140c6c6876cde353a` |
| `kits/midi-musicxml/samples/team_score_bian.mid` | `YIMENGLAOSHI/score-universal-ir` | `dist/bloom-native/bian.mid` | `b55358dd4f46f32327d45f1b16f48c5d21942651` | `45720a14c9837500f18a000e69183934f42a33ca9660abd01c10046b7b631f85` |
| `kits/gxp-data-integrity/samples/card_team_drug_line_projection.json`（字段投影，非副本） | `YIMENGLAOSHI/drug-line` | `data/snapshots/caco2_wang.meta.json` · `data/snapshots/caco2_wang.csv` · `reports/admet_baseline_run.json` | `62f11f33803212819f256546dfb7015f13b032f2` | `09f05e02128231a8d0a476e855dbf8c2077336a6d34c65fa871585f0c9fab87c` · `59b851ecd9b2801302fc71fa692e26c442030cab92c801a32afed68d80b07305` · `e7f7e436d3f23ef515c1a23687be84764d805431fa021e8bb94e49582b1a222e` |

`tests/test_samples_recompute.py::test_team_artifact_copies_match_recorded_sha256` 断言副本与登记哈希一致。

## 3. 沿用的上游约定

| 约定 | 来源 | 本仓用法 |
|---|---|---|
| 五级科学证据量表与「mock / 自算示例不得越级」 | `YIMENGLAOSHI/evidence-schema` · `mappings/levels.json` · `docs/01-evidence-levels.md`（提交 `0b994ddcc5bae1b40f719008984af12b8acd3e1e`） | 回执 `core.evidence.level` 的取值与上限，见 [`docs/EVIDENCE-LEVELS.md`](docs/EVIDENCE-LEVELS.md) |
| 确定性回执（core + `core_sha256`，时间戳在 core 之外） | `YIMENGLAOSHI/ria-lint` · `src/ria_lint/receipt.py`（提交 `92a11d2d5d34f52d1625241ed65b1e69e46835dc`） | `conformance/receipt.py` 的规范化哈希算法（未复制代码） |
| 「生成物禁止手写表体」「预注册先于结果」「NOT_VERIFIED 不伪装成通过」 | `YIMENGLAOSHI/drug-line` · `README.md` · `prereg/0001-admet-baseline.md` | 本仓的 `prereg/`、`tools/`、`reports/` 约定 |
| 「step `name:` 裸冒号会让 workflow 解析失败」 | `YIMENGLAOSHI/evidence-schema` · `docs/10-ci-and-yaml-gotchas.md` | CI workflow 的 step 名一律加引号 |

## 4. 不在上游之列

- 本仓**不**把任何团队仓库的结论当作本仓的证据；团队产物只是被检查对象。
- `TOE-SYLVA` / `PFE` / `FLORA` 的 Lean 证明与本仓三个域的条款没有映射关系（见
  [`docs/STANDARDS-MAP.md`](docs/STANDARDS-MAP.md) §4）；其钉版提交取自
  `evidence-schema/docs/08-coverage-matrix.md` 的登记，`FLORA` 的提交本环境未核，标**待核**。
