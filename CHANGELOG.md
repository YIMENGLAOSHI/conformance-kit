## [Unreleased] — deed-quota kit（归属域，自布规范）

### Added

- `conformance/kits/deed_quota.py` + `kits/deed-quota/`：宣告卡片三条款（DQ-GROUND-FIELD / DQ-GROUND-LOSSLESS / DQ-R4-PROHIBITION）与四张合成判例；规范来源 evidence-schema docs/41（自布，proposal 在册）。
- `standards/catalog.yaml` 新增域 `attribution`（含人工条款 DQ-THRESHOLD-GOV）；prereg §4.4 预注册判定表；STANDARDS-MAP §3.5。

# CHANGELOG

本文件记录**本仓库**的变更；标准版本与来源的变更记录在 [`standards/CHANGELOG.md`](standards/CHANGELOG.md)。

## 0.1.0 — 2026-12-15

首个版本。

### 预注册与目录（先于实现提交）

- `prereg/0001-conformance-kit.md`：预注册检查项清单、状态口径、条款核验三级、停止条件、证据分级上限。
- `standards/catalog.yaml`：3 个域、12 个标准、86 条条款（59 条可机器检查 + 27 条人工核查）。

### 实现

- 统一 CLI `python -m conformance.run --kit <domain> --input <path> --receipt <out.json>`；
  辅助模式 `--list-kits` / `--describe-kit` / `--verify-receipt`。
- 确定性回执：core 与 `core_sha256`（时间戳、路径、命令行在 core 之外）。
- 三个 kit：`ifc-iso19650`（13 个机器检查项）、`gxp-data-integrity`（30 个）、
  `midi-musicxml`（16 个，其中 4 个 SMF 项只输出观测值）。
- 零依赖：受限 YAML 解析器、STEP 解析器、失败信息模板渲染器全部基于标准库。

### 样例与复算

- 13 个样例（9 个合成夹具 + 2 个团队产物副本 + 1 个团队产物字段投影 + 1 个不支持模式夹具）。
- `tools/verify_samples.py`：两次运行逐字节一致 + 与期望回执逐字节比对 + 独立重算 `core_sha256`。
- `tools/build_tables.py`：生成 `reports/` 表体与未验证项清单。

### 已知边界

- ISO 19650-1/-2、ISO 10303-21、Standard MIDI Files 1.0 的条款级正文未取得，相关条目一律 `unverified`。
- MusicXML 只覆盖 XSD 的已列子集，不等于完整 XSD 校验。
- IFC 只支持 `FILE_SCHEMA` 为 `IFC4` 的文件，不声称覆盖 IFC4.3 / ISO 16739-1:2024。
