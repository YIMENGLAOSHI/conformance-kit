# 标准版本与来源变更记录

本文件记录**标准侧**的变化：版本、状态、来源可达性、核验级别的升降。
本仓自身的变更见 [`../CHANGELOG.md`](../CHANGELOG.md)。

规则：

- 条款从 `unverified` 升为 `verified` 必须在同一个提交里补上 `source_url`、`retrieved` 与逐字 `quote`；
- 条款降级（例如发现原文与引用不符）必须立即改目录并重跑生成器；
- 不确定的一律写「待核」，不猜版本号与条款号。

## 2026-12-15 — 初始登记（catalog 1.0.0）

| 标准 | 登记版本 | 状态 | 核验 | 备注 |
|---|---|---|---|---|
| buildingSMART IFC4 ADD2 TC1 | IFC4 ADD2 TC1（EXPRESS 自带 Issue date 2017-10-29） | published | verified（EXPRESS 原文） | 文档站 `standards.buildingsmart.org` 在本环境返回 403，原文取自官方 GitHub 仓库 `buildingSMART/Standards-builds` |
| ISO 16739-1:2018 | Edition 1, 2018-11 | **withdrawn**（2024-03-22） | verified（仅公开摘要） | 由 ISO 16739-1:2024（Edition 2, 2024-03）取代；本工具包不声称覆盖 IFC4.3 |
| ISO 16739-1:2024 | Edition 2, 2024-03 | published（Stage 60.60） | title_only | 现行版；本工具包不声称覆盖 IFC4.3 / 本版 |
| ISO 10303-21 | 1994 第 1 版已撤回；现行版本**待核** | edition_unverified | unverified | 本环境只核到 ISO 10303-21:1994 条目页，未取得任何版本正文 |
| ISO 19650-1:2018 | Edition 1, 2018-12 | published（2024 复审确认，Stage 90.92 待修订） | title_only | 条款级正文付费；预计由 ISO/DIS 19650-1 取代 |
| ISO 19650-2:2018 | Edition 1, 2018-12 | published（2024 复审确认，Stage 90.92 待修订） | title_only | 条款级正文付费；预计由 ISO/DIS 19650-2 取代 |
| 21 CFR Part 11 | eCFR current（Title 21 up to date as of 2026-12-11） | in_force | verified（§11.10 / §11.50 / §11.70） | eCFR 自述 authoritative but unofficial |
| 21 CFR Part 211 | eCFR current（Title 21 up to date as of 2026-12-10） | in_force | verified（§211.68 / §211.180） | 同上 |
| EU GMP Annex 11 | revision 1（SANCO/C8/AM/sl/ares(2010)1064599；2011-06-30 起适用） | in_force | verified | 欧盟委员会另有修订征求意见稿，本目录**不引用**该草案 |
| FDA 数据完整性问答指南 | December 2018（Final Level 1，Docket FDA-2018-D-3984） | published | verified | 文件自述 nonbinding recommendations |
| MusicXML | 4.0（Final Community Group Report, 2021-06-01） | published | verified（XSD） | 规范页自述：不是 W3C Standard，也不在 W3C Standards Track |
| Standard MIDI Files 1.0（RP-001） | RP-001 v1.0（文件名标注 96-1-4） | published | **unverified** | 规范 PDF 需加入 MIDI Association 下载，本环境 Google Drive 不可达；无任何条款原文被核对 |

### 待核清单（下一次核验的优先项）

1. **ISO 19650-1/-2 条款号与正文**：取得正式文本或公开目录后，把 ISO 19650 的人工条款升级为可核条款。
2. **ISO 10303-21 正文**：取得后决定 `ifc.step_encoding` 是否可升级为可判定检查项。
3. **SMF RP-001 正文**：取得后核对本工具对头块、轨块、变长增量时间与元事件的解析假设，再决定四个 SMF 项是否升级。
4. **IFC4 文档站**：若可访问，核对 `IfcGloballyUniqueId` 字符集与 Spatial Decomposition 概念模板。
5. **ISO 16739-1:2024 / IFC4.3**：若要支持 IFC4.3，需要另立 kit 与目录条目，并重新核验全部条款。

### 变更记录

- 2026-12-15：建立本文件；上述版本与状态按当日公开页面登记。
