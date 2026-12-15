# 证据分级（对齐 `evidence-schema` 五级量表）

规范版本：1.0.0 · 对齐对象：[`evidence-schema` · `mappings/levels.json`](https://github.com/yimeng2026/evidence-schema) ·
[`docs/01-evidence-levels.md`](https://github.com/yimeng2026/evidence-schema/blob/main/docs/01-evidence-levels.md)

本文件回答：**一份 conformance-kit 回执最多能声称什么。**

## 1. 回执的证据等级

| 回执内容 | `core.evidence.level` | 依据 |
|---|---|---|
| 对非合成输入产出至少一项 PASS/FAIL | `machine_checked` | 确定性校验器 + 固定输入 + 机器可读回执（`attestation.kind = machine_receipt`） |
| 只有 `NOT_VERIFIED` | `executed` | 工具真实运行并留下输出，但不构成对条款的判定 |
| `input.synthetic = true`（夹具 / 字段投影） | `executed` | `evidence-schema` 不变量 4：mock / 自算示例最高只能到 `executed` |

任何情况下都**不得**声称 `numerically_reproduced` 或 `externally_validated`：
本工具不做数值复现，也没有独立第三方验证。

## 2. `machine_checked` 的范围

`machine_checked` 只覆盖这个狭窄命题：

> 在本工具、该版本、该目录版本、该输入哈希下，本工具对该条款**可机器检查子集**的判定是 PASS/FAIL。

它**不**覆盖：

- 条款被完整满足（检查项只覆盖子集）；
- 标准原文与本工具的形式化判定等价（本工具的子集解释是本仓解释）；
- 物理真实、业务正确、监管合规；
- 同一输入在其他工具或其他条款解释下的结果。

## 3. 与 `evidence-schema` 记录的关系

本仓回执**不是** `evidence-schema` 的证据记录（`*.evidence.json`）。若要把回执升级成记录，
需要由使用方补齐 `evidence-record.schema.json` 要求的字段，缺一不可：

| 字段 | 本回执里的对应物 | 备注 |
|---|---|---|
| `machineCheck.tool` / `version` | `core.engine.name` / `core.engine.version` | 直接可用 |
| `machineCheck.sourceSha256` | `core.input.sha256` | 被检查对象哈希 |
| `machineCheck.receiptSha256` | `core_sha256` | 回执 core 的内容哈希 |
| `machineCheck.receiptPayload` | 回执文件本身 | 需引用可定位路径 |
| `machineCheck.command` / `cwd` | 外层信封 `command` / `cwd` | **不在 core 内**，不参与 `core_sha256` |
| `attestation.kind` | `core.evidence.attestation.kind = machine_receipt` | 非 mock |
| 公理 / 假设 / 依赖披露 | `core.disclosures` + `core.catalog.sha256` | 本工具无公理，披露项列出解析假设与能力边界 |

升级时必须保留 `disclosures`：它们说明解析假设（如 ISO 10303-21 正文未核）与能力边界。

## 4. 不可越级的硬边界

1. **合成夹具不越级**：`synthetic: true` 的回执最高 `executed`。
2. **未核条款不产出判定**：`title_only` / `unverified` 条款的检查项只能 `NOT_VERIFIED`，
   其 `evidence.observed` 是观测值，不是结论。
3. **人工核查条款不产出判定**：永远是 `NOT_VERIFIED(manual_review)`。
4. **观测值不升级**：`evidence.observed_is_not_a_verdict = true` 的条目不得被引用为符合性证据。
5. **本工具不认证**：任何回执都不构成认证、审计结论或法律意见。

## 5. 团队产物的证据地位

团队仓库产物（IFC、MIDI、ADMET 记录、Lean 证明）在本仓只作为**被检查对象**出现：

- 本仓不对它们的正确性负责，也不把它们当作本仓结论的证据；
- 产物副本的来源、提交与哈希登记在样例的 `.meta.json` 与 [`UPSTREAM.md`](../UPSTREAM.md)；
- 产物上的 FAIL/NOT_VERIFIED 只描述「本工具在该产物上观察到什么」，不评价项目。

Lean 证明与本仓三个域的条款**没有映射关系**；其证据地位由 `evidence-schema` 与
`evidence-schema/docs/formalization-assurance-alignment.md` 规定（见 [`docs/STANDARDS-MAP.md`](STANDARDS-MAP.md) §4）。
