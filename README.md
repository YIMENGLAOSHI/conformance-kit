# conformance-kit

> [!NOTE]
> **📌 仓库状态** · 🟢 活跃 · `Python`（运行期零第三方依赖） · **标准与合规工具**
> 🏠 [账户主页](https://github.com/YIMENGLAOSHI) ｜ 🗂 [全目录 garden-index](https://github.com/YIMENGLAOSHI/garden-index)

**跨领域「标准即代码」符合性工具包：把公开标准条款变成可机器检查、可复算、可追溯的检查项与证据回执。**

当前发布 **`v0.1.2`**（附注标签，`refs/tags/v0.1.2^{}` → `855afbcd46993e4988282333dfa082a2193d6afb`）：
[release 说明](https://github.com/YIMENGLAOSHI/conformance-kit/releases/tag/v0.1.2) ｜ 变更 [`CHANGELOG.md`](CHANGELOG.md)。
`core.engine.version` 参与哈希，所以 0.1.2 的 17 份期望回执里，13 份的 core 与 0.1.1、0.1.0 都不同
（另外 4 份是 0.1.2 才加的归属域样例，旧版本里没有对应值，谈不上"不同"）——**要哈希不变就继续钉 `v0.1.0` 的
`c64241e808f46b69632b0ffff2cd571fb69cdda5`**，三个版本都成立，只是指不同时刻的能力。
两串哈希差在哪、两段复算命令：[`docs/VERSION-PINNING.md`](docs/VERSION-PINNING.md)（这条主张本身也进了引用登记）。
标签现在也被守着：`releases.json` 登记"哪个 tag 该在哪"，CI 的"标签指向校验"作业问远端核一遍——
标签被移动而没同步登记，就红。同一张表还写明"哪几篇文档把这串 sha 写在正文里"，工具双向核：
登记了的篇篇得真有这串，正文里写着这串的篇篇得登记（`CHANGELOG.md` 就因为漏登记被抓出来过一次）。

本仓库覆盖四个域：**IFC / ISO 19650**、**药品数据完整性 / GxP**、**MIDI / MusicXML**、**归属与认识（deed quota / R4）**。
它**不是认证机构**，不给出认证结论或法律意见；它只回答「在只引用可公开核到的条款原文这一约束下，
每个条款能机器判定到什么程度，不能判定的部分如何诚实地落到 `NOT_VERIFIED` 与人工核查清单」。

## 交付物

| # | 交付物 | 文件 |
|---|---|---|
| ① | 标准目录（id、名称、版本、发布机构、来源链接、适用范围、可机器检查条款、人工核查条款） | [`standards/catalog.yaml`](standards/catalog.yaml) · 说明 [`docs/CATALOG.md`](docs/CATALOG.md) · 版本变更记录 [`standards/CHANGELOG.md`](standards/CHANGELOG.md) |
| ② | 三个可执行 kit（检查脚本、样例、期望输出、失败信息模板、`NOT_VERIFIED` 处理） | [`kits/ifc-iso19650/`](kits/ifc-iso19650/) · [`kits/gxp-data-integrity/`](kits/gxp-data-integrity/) · [`kits/midi-musicxml/`](kits/midi-musicxml/) |
| ③ | 统一 CLI + 确定性回执 | [`conformance/run.py`](conformance/run.py) · 回执规范 [`docs/RECEIPT.md`](docs/RECEIPT.md) · 与账号内另一套回执的对照 [`docs/RECEIPT-SCHEMAS.md`](docs/RECEIPT-SCHEMAS.md) |
| ④ | 条款 → 检查项 → 团队产物映射 | [`docs/STANDARDS-MAP.md`](docs/STANDARDS-MAP.md) |
| ⑤ | 测试 + CI（样例可复算、回执确定性） | [`tests/`](tests/) · [`tools/verify_samples.py`](tools/verify_samples.py) · [`.github/workflows/ci.yml`](.github/workflows/ci.yml) |
| ⑥ | 第三方接入说明（钉版本、最小示例、跨平台约定） | [`docs/INTEGRATE.md`](docs/INTEGRATE.md) · [`.gitattributes`](.gitattributes) |
| ⑦ | 消费方钉版模板（锁文件 + 一条命令生成 + CI 门禁 + 升级残留检查，可整目录拷走；核验器可按锁里钉的提交去重算） | [`examples/consumer-template/`](examples/consumer-template/) · [`tools/init_lock.py`](tools/init_lock.py) · [`tools/verify_lock.py`](tools/verify_lock.py) · [`tools/verify_stale.py`](tools/verify_stale.py) |
| ⑧ | 跨仓引用校验（谁钉了谁、那串哈希是否真对得上；外加扫描没登记的引用） | [`citations.json`](citations.json) · [`tools/verify_citations.py`](tools/verify_citations.py) |
| ⑨ | 发布标签校验（哪个 tag 该指向哪个提交，问远端核；离线也能判形态；登记里"哪几篇文档把这串 sha 写在正文"也双向核） | [`releases.json`](releases.json) · [`tools/verify_releases.py`](tools/verify_releases.py) · [`docs/VERSION-PINNING.md`](docs/VERSION-PINNING.md) |
| ⑩ | 退役 core 登记（哪些值在哪个版本作废，从标签算出而非手写；配套"故意保留旧值"的豁免表） | [`retired.json`](retired.json) · [`retired-allow.json`](retired-allow.json) · [`tools/build_retired.py`](tools/build_retired.py) |

另有：预注册 [`prereg/0001-conformance-kit.md`](prereg/0001-conformance-kit.md)、证据分级
[`docs/EVIDENCE-LEVELS.md`](docs/EVIDENCE-LEVELS.md)、上游登记 [`UPSTREAM.md`](UPSTREAM.md)、
归属与边界 [`NOTICE.md`](NOTICE.md)。

## 快速开始

```bash
# 无需安装任何运行期依赖（Python 3.9+ 标准库）

python -m conformance.run --list-kits

# 统一 CLI：检查 + 回执
python -m conformance.run --kit ifc-iso19650 \
  --input kits/ifc-iso19650/samples/minimal_ok.ifc --receipt /tmp/ifc.json

# 每个 kit 也有自己的入口
python kits/gxp-data-integrity/check.py --input kits/gxp-data-integrity/samples/card_ok.json
python kits/midi-musicxml/check.py --input kits/midi-musicxml/samples/team_score_bian.mid

# 重算回执 core_sha256
python -m conformance.run --verify-receipt /tmp/ifc.json

# 复算全部样例 + 回执确定性（CI 门禁）
python tools/verify_samples.py

# 表体生成器漂移检查
python tools/build_tables.py --check

# 退役 core 登记与发布标签是否一致（改了样例或标签却忘了重算，这里就红）
python tools/build_retired.py --check

# 仓里还有没有"已经作废的 core"（版本对照表那种故意留的，登记在 retired-allow.json；
# --strict 下豁免表里的死条目也会判红——它已经和仓里的现实脱钩了）
python tools/verify_stale.py --retired retired.json --pin-version 0.1.2 --allow retired-allow.json --strict

# 测试（需要 pytest；PyYAML 可选，缺失时交叉校验用例 skip 并记 NOT_VERIFIED）
python -m pytest -q
```

退出码：0 没有 `FAIL`；1 至少一项 `FAIL`；2 用法或 I/O 错误；3 仅在 `--strict` 下（没有 `FAIL` 但存在 `NOT_VERIFIED`）。

## 接入（第三方）

把本仓当依赖用只要三件事：**钉住一个 sha**、跑一次、**把回执提交进你的仓**。
完整说明见 [`docs/INTEGRATE.md`](docs/INTEGRATE.md)（含最轻的 MIDI 示例、要提交什么、跨平台坑）。
先用最轻的域试一遍：

```bash
git clone --branch v0.1.2 --depth 1 https://github.com/YIMENGLAOSHI/conformance-kit
cd conformance-kit

python -m conformance.run --kit midi-musicxml \
  --input kits/midi-musicxml/samples/minimal_ok.musicxml --receipt /tmp/m.json
python -m conformance.run --verify-receipt /tmp/m.json
# 期望 core_sha256 = 224e27656078efab4e67b2b42bba8620524731dc1c41d37d897f53bff1d15482
```

版本钉 sha 而不是 tag（tag 会移动，sha 不会）：

```bash
git ls-remote https://github.com/YIMENGLAOSHI/conformance-kit 'refs/tags/v0.1.2^{}'
```

已按此方式接入的仓：[`drug-line`](https://github.com/YIMENGLAOSHI/drug-line)（钉 sha + 回执逐字节复算门禁，
一条命令可外部复算，见其 `docs/REPRODUCE.md`）。

## 状态口径

| 状态 | 含义 | 不应推断为 |
|---|---|---|
| `PASS` | 输入提供了所需数据，且在本工具对该条款**可机器检查子集**的解释下未发现违反 | 条款全部满足；产品合规；已认证 |
| `FAIL` | 输入提供了所需数据，且在该解释下发现违反 | 违法；产品不合格；不可修复 |
| `NOT_VERIFIED` | 本工具无法判定（`reason` 说明原因） | 通过；不通过；可以忽略 |

`NOT_VERIFIED` 的 `reason`：`clause_unverified`（条款未核到原文）、`manual_review`（人工核查条款）、
`input_missing`、`not_applicable`、`unsupported`、`parse_error`、`not_implemented`。

**硬规则**：只有 `verification = verified` 的条款允许产出 PASS/FAIL；未核条款的检查项只能输出观测值
（`evidence.observed`），观测值不是判定。人工核查条款永远是 `NOT_VERIFIED(manual_review)`。

## 当前覆盖（数字取自 `reports/`，由 `tests/test_doc_counts.py` 逐行核对）

| 域 | kit | 标准 | 机器条款（已核 / 未核） | 人工条款 | 机器检查项 | 样例 |
|---|---|---|---|---|---|---|
| BIM：IFC 与 ISO 19650 | `ifc-iso19650` | 6 | 13（11 / 2） | 8 | 13 | 4 |
| 药品数据完整性 / GxP | `gxp-data-integrity` | 4 | 30（30 / 0） | 16 | 30 | 4 |
| 音乐：MIDI 与 MusicXML | `midi-musicxml` | 2 | 16（12 / 4） | 3 | 16 | 5 |
| 归属声明（自布规范） | `deed-quota` | 1 | 3（3 / 0） | 1 | 3 | 4 |
| 合计 | 4 | 13 | 62（56 / 6） | 28 | 62 | 17 |

未验证项见 [`reports/not_verified.json`](reports/not_verified.json)：17 条条款未核到原文
（6 条机器条款 + 11 条人工条款）、28 条人工核查条款、样例上 236 条 `NOT_VERIFIED` 结果。
明细表：[`reports/clause_coverage.md`](reports/clause_coverage.md)、[`reports/sample_results.md`](reports/sample_results.md)、
[`reports/standards_index.md`](reports/standards_index.md)。

## 仓库结构

```text
conformance-kit/
├── README.md
├── LICENSE                      MIT
├── SECURITY.md
├── NOTICE.md                    标准文本与团队产物的归属与边界
├── UPSTREAM.md                  上游标准来源与团队产物钉版登记
├── CHANGELOG.md
├── prereg/0001-conformance-kit.md   预注册（先于任何检查脚本与结果提交）
├── standards/
│   ├── catalog.yaml             条款唯一事实源
│   └── CHANGELOG.md             标准版本变更记录
├── conformance/                 统一 CLI 与检查器（零依赖）
│   ├── run.py                   python -m conformance.run
│   ├── catalog.py               目录加载与查询
│   ├── yamlmini.py              受限 YAML 子集解析器
│   ├── result.py                状态口径、检查项登记、上下文
│   ├── messages.py              失败信息模板渲染（严格占位符）
│   ├── receipt.py               确定性回执
│   ├── step.py                  ISO 10303-21 明文编码解析器
│   └── kits/                    三个域的检查项实现
├── kits/<domain>/
│   ├── check.py                 kit 入口（转发到统一 CLI）
│   ├── messages.json            失败信息模板
│   ├── samples/                 样例输入 + .meta.json
│   ├── expected/                期望回执（脚本生成）
│   └── README.md
├── docs/                        STANDARDS-MAP / EVIDENCE-LEVELS / CATALOG / RECEIPT / RECEIPT-SCHEMAS / INTEGRATE
├── citations.json               跨仓引用登记（被 verify_citations.py 逐条核）
├── releases.json                发布标签登记（被 verify_releases.py 逐条核）
├── retired.json                 已退役 core 登记（从发布标签算出，被 build_retired.py --check 核）
├── retired-allow.json           豁免登记：故意保留旧值的位置，每条必须写为什么
├── examples/consumer-template/  消费方钉版模板：锁 + CI 门禁 + README（可整目录拷走）
├── tools/
│   ├── verify_samples.py        样例复算 + 回执确定性
│   ├── verify_citations.py      跨仓引用校验（查不到来源报 NOT_VERIFIED）
│   ├── verify_releases.py       发布标签校验（标签形态 + 指向；取不到远端报 NOT_VERIFIED）
│   ├── verify_lock.py           锁校验（回执自洽 + 与锁一致；--rerun 重跑比哈希；--check-pin 核跑的是不是钉的提交）
│   ├── verify_stale.py          升级残留检查（锁的历史 / 退役登记表里的 core 不许还留在仓里）
│   ├── build_retired.py         从发布标签算出 retired.json（把"哪些值退役了"交给机器）
│   ├── init_lock.py             生成/更新锁（自动取 pin，不手抄哈希）
│   ├── build_tables.py          生成 reports/ 表体
│   └── extract_ifc_schema.py    从钉版 EXPRESS 生成实体结构索引
├── reports/                     脚本生成，禁止手改
└── tests/                       pytest
```

## 生成物（禁止手写表体）

| 文件 | 生成方式 |
|---|---|
| `kits/*/expected/*.receipt.json` | `python tools/verify_samples.py --write` |
| `reports/*.md`、`reports/*.json` | `python tools/build_tables.py` |
| `kits/ifc-iso19650/schema/ifc4_add2_tc1_entities.json` | `python tools/extract_ifc_schema.py --from-file <钉版 IFC4.exp>` |
| `examples/consumer-template/conformance.lock.json` | `python tools/init_lock.py --entry kit=input`（拷走后要换成自己的输入重新跑） |

手写文件：`standards/catalog.yaml`、`prereg/`、`docs/`、`kits/*/messages.json`、样例输入与 `.meta.json`、测试。
`tests/test_docs_consistency.py` 与 `tests/test_catalog.py` 负责防止文档、预注册、目录与代码漂移。

## 边界

- **不构成认证**：本仓库不是认证机构，回执与文档都不是认证结论或法律意见。
- **不编造标准号与条款号**：条款必须能追溯到公开来源；核不到的一律 `unverified` 并在 locator 写「待核」。
- **PASS 不等于条款满足**：检查项只覆盖条款的可机器检查子集，且该子集是本仓解释（写入回执 `disclosures`）。
- **不实现完整校验**：不实现完整 XSD 校验、不实现 IFC 几何校验、不实现 SMF 条款判定；能力边界一律显式记 `NOT_VERIFIED`。
- **样例是夹具**：`synthetic: true` 的样例回执证据等级上限为 `executed`；团队产物副本只是被检查对象。
- **不使用、不输出任何访问令牌**，见 [`SECURITY.md`](SECURITY.md) 与 `tests/test_no_secrets.py`。

## 与团队仓库的关系

| 仓库 | 关系 |
|---|---|
| [`evidence-schema`](https://github.com/YIMENGLAOSHI/evidence-schema) | 五级证据量表与「不可越级」不变量；本仓回执的证据等级对齐它 |
| [`ria-lint`](https://github.com/YIMENGLAOSHI/ria-lint) | 确定性回执（core + `core_sha256`，时间戳在 core 之外）的做法来源 |
| [`ai-revit-refactored`](https://github.com/YIMENGLAOSHI/ai-revit-refactored) | IFC 产物被检查对象（`examples/mecha_room.ifc`，钉版提交见 `UPSTREAM.md`） |
| [`score-universal-ir`](https://github.com/YIMENGLAOSHI/score-universal-ir) | MIDI 产物被检查对象（`dist/bloom-native/bian.mid`）；MusicXML 导出器为映射目标 |
| [`drug-line`](https://github.com/YIMENGLAOSHI/drug-line) | ADMET 记录被检查对象（字段投影样例） |

## CI 与贡献约定

- 改 `standards/catalog.yaml` 或任何检查项后：重跑 `python tools/verify_samples.py --write` 与
  `python tools/build_tables.py`，并同步 `prereg/`（不一致时**新开预注册编号**，不改旧预注册）。
- 改 `.github/workflows/*.yml` 后先本地 `python -c "import yaml,sys; yaml.safe_load(open(sys.argv[1]))" <file>`：
  step `name:` 里的裸冒号会让整个 workflow 解析失败（表现为 0‑jobs 秒失败）。
- 新增条款必须同时给出 `source_url`、`retrieved`；标 `verified` 必须给 `quote`（测试强制）。
- 跨仓引用分两道：`ci.yml` 的 `citations` 作业管**本仓文档里那些哈希有没有登记**（`--scan --strict-scan`），
  它只 checkout 自己，所以别的仓那些条目在那里只能是 `NOT_VERIFIED`；
  `cross-repo.yml` 设了每周一 03:17 UTC 的 cron，把 `drug-line`、`TOE-SYLVA` 拉下来，用 `--check --strict`
  真核一遍。那个工作流红了不代表引用写错，而是"这次核不动"——兄弟仓拉不下来，或钉的提交在对方仓里没了。
  **但这条 cron 至今没有产出过一次 `schedule` 运行**（截至 2026-12-28，该工作流 4 次运行全是手动触发，
  包括本该在当天 03:17 UTC 触发的那一次）。这不是小事：`ci.yml` 只 checkout 自己，别的仓那几条在那里
  恒为 `NOT_VERIFIED`，`drug-line` 锁的 `--rerun` 也只在 `cross-repo.yml` 里有——cron 不跑，
  这几件事就只在有人手动触发时才成立。判断标准与手动命令写在那个工作流的头注释里。

## 许可证

[MIT](LICENSE)。标准文本的版权归各自发布机构所有，本仓只引用短原文用于可追溯性，不复制标准全文；
详见 [NOTICE.md](NOTICE.md)。
