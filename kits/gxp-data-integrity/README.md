# kit `gxp-data-integrity`

药品数据完整性 / GxP 域符合性检查：**记录级「数据完整性卡片」与 21 CFR Part 11、21 CFR Part 211、
EU GMP Annex 11、FDA 数据完整性指南（2018）条款的一致性**。

> 本 kit 不构成认证，也不判断质量体系是否实际有效；只判「卡片声明」与条款可机器检查子集是否一致。
> FDA 数据完整性指南自述为 nonbinding recommendations，绑定到它的检查项是口径检查。

## 输入：数据完整性卡片（`conformance-kit/data-integrity-card/1`）

JSON 对象。**缺字段一律 `NOT_VERIFIED(input_missing)`，不记 FAIL**；只有卡片声明了某项却与条款不符才记 FAIL。

| 顶层字段 | 关键子字段 | 关联条款 |
|---|---|---|
| `record` | `id` `type` `sha256` `created_at` `created_by` `original` `true_copy.method` | 11.70、211.180(d) |
| `batch` | `id` `expiration_date` | 211.180(a) |
| `retention` | `record_until` `audit_trail_until` | 11.10(c)(e)、211.180(a) |
| `validation` | `report_ref` `version` `lifecycle_steps_covered` `change_control_refs` `deviations` | 11.10(a)、Annex 11 §4.1/§4.2 |
| `copies` | `human_readable` `electronic` | 11.10(b) |
| `retrieval` | `ready_retrieval` `throughout_retention` | 11.10(c) |
| `availability` | `establishment` `readily_available` | 211.180(c) |
| `access_control` | `mechanism` `authorized_users[].id/role` `role_permissions` | 11.10(d)(g)、211.68(b)、Annex 11 §12.1 |
| `audit_trail` | `computer_generated` `secure` `entries[]` `review.reviewer/at` | 11.10(e)、Annex 11 §9/§12.4、FDA Q1.c |
| `audit_trail.entries[]` | `seq` `action` `actor` `at` `field` `old_value` `new_value` `reason` `authority` | 同上 |
| `signatures[]` | `id` `printed_name` `executed_at` `meaning` `actor` `record_sha256` `authority` | 11.50(a)、11.70、Annex 11 §14 |
| `backup` | `exists` `location` `restore_checked_at` | 211.68(b)、Annex 11 §7.2 |
| `io_verification` | `method` `frequency` `basis` | 211.68(b) |
| `storage` | `physical` `electronic` `accessibility_checked_at` | Annex 11 §7.1 |
| `system_interfaces` | `exchanges_data` `builtin_checks` | Annex 11 §5 |
| `manual_entries[]` | `field` `critical` `verification.method/by/at` | Annex 11 §6 |

## 检查项（30 个机器检查项 + 16 条人工核查条款）

机器检查项与条款一一对应，id 见 `python -m conformance.run --describe-kit gxp-data-integrity`。
全部 30 条绑定的条款都是 `verified`（原文取自 eCFR 与欧盟委员会 PDF）。

人工核查条款（11.10(f)(h)(i)(j)(k)、211.68(a)、211.180(e)(f)、Annex 11 §1/§10/§11/§17、
FDA Q1.e/Q7/Q8/Q9）在每次运行里自动追加为 `NOT_VERIFIED(reason=manual_review)` 并附核查要点。

## 样例

| 样例 | 类型 | 预期 |
|---|---|---|
| `samples/card_ok.json` | 合成夹具 | 30 PASS / 0 FAIL / 16 NOT_VERIFIED |
| `samples/card_violations.json` | 合成夹具 | 0 PASS / 30 FAIL / 16 NOT_VERIFIED |
| `samples/card_missing_evidence.json` | 合成夹具 | 46 NOT_VERIFIED（`input_missing` × 45 + `not_applicable` × 1） |
| `samples/card_team_drug_line_projection.json` | **团队产物投影** | 46 NOT_VERIFIED（gap 报告） |

`card_team_drug_line_projection.json` 是本仓对 `drug-line` 产物的**字段投影**（不是 drug-line 的原始产物）：
只填了能从 `data/snapshots/caco2_wang.meta.json` 直接读到的 `record.sha256` 与 `created_at`，
其余一律留空——因此结果是「全部未验证」，这本身就是 gap 报告：记录级数据完整性证据尚不存在。

## NOT_VERIFIED 的处理

| reason | 何时出现 |
|---|---|
| `manual_review` | 16 条人工核查条款 |
| `input_missing` | 卡片缺少该检查项需要的块或字段 |
| `not_applicable` | 条款不适用（如声明不与其他系统交换数据时的 Annex 11 §5；没有 modify/delete 动作时的 §9 理由要求） |
| `parse_error` | 卡片不是合法 JSON，或日期不是 `YYYY-MM-DD` |

## 能力边界

- 只判声明一致性：卡片写「备份存在」而实际不存在，本工具查不出来。
- 不替代质量体系审计、不替代法规符合性评估、不提供法规咨询。
- Annex 11 是欧盟指南；21 CFR Part 11/211 是美国法规；本工具不判断管辖适用性。

## 运行

```bash
python -m conformance.run --kit gxp-data-integrity --input kits/gxp-data-integrity/samples/card_ok.json --receipt /tmp/gxp.json
python kits/gxp-data-integrity/check.py --input kits/gxp-data-integrity/samples/card_violations.json
```

## 生成物（禁止手改）

- `expected/*.receipt.json`：`python tools/verify_samples.py --write`
- `messages.json`：失败信息模板（手写，测试校验占位符与覆盖）
