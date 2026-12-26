# 回执规范 `conformance-kit/receipt/1`

回执是一次检查运行的**可复算证据**：它记录标准版本、条款、输入哈希、逐项结果与时间，
并带一个可由第三方重算的内容哈希。

> 回执不构成认证、审计结论或法律意见（`boundary` 字段固定写明）。

## 1. 结构

```json
{
  "schema": "conformance-kit/receipt/1",
  "core": { "...可复算内容..." },
  "core_sha256": "…",
  "generated_at": "2026-12-15T15:30:00Z",
  "input_path": "kits/ifc-iso19650/samples/minimal_ok.ifc",
  "command": "python -m conformance.run --kit … --input … --receipt …",
  "cwd": "/path/to/repo",
  "boundary": "本回执由 conformance-kit 自动生成，……不构成认证……"
}
```

**确定性约定**：`core` 不含时间戳、路径与命令行；`core_sha256 = sha256(canonical_json(core))`，
`canonical_json` 与 `ria-lint` 的 `sha_obj` 同算法（`sort_keys=True`、`ensure_ascii=False`、
分隔符 `(",", ":")`、UTF-8）。时间戳、路径、命令行与工作目录放在**外层信封**，不参与哈希。

因此：

- 同一输入重跑 → `core_sha256` 必然一致；
- 固定 `--generated-at` 且 `command` / `cwd` 相同时 → 整份回执逐字节一致（`tools/verify_samples.py` 断言）。

## 2. `core` 字段

| 字段 | 说明 |
|---|---|
| `engine` | `{"name": "conformance-kit", "version": "0.1.1"}` |
| `kit` | `{"id", "version", "artifact_kind"}` |
| `catalog` | 目录 `schema` / `catalog_version` / `sha256`（目录变更会改变 core 哈希） |
| `standards` | 本次涉及的标准的 id、名称、版本、发布机构、状态、核验级别、来源链接 |
| `clauses` | 本次涉及的条款：id、类型、locator、来源链接、`quote`（原文）、核验级别 |
| `input` | `name`、`sha256`、`bytes`、`synthetic`、旁挂 `meta`（含团队产物来源与钉版哈希） |
| `checks` | 逐项结果，按 `(check_id, clause_id)` 排序 |
| `summary` | `total` / `pass` / `fail` / `not_verified` / `machine_checks` / `manual_checks` |
| `evidence` | `level`（`machine_checked` / `executed`）、`ceiling`、`attestation`、说明 |
| `disclosures` | 解析假设与能力边界（如 ISO 10303-21 正文未核、SMF 条款未核） |
| `boundary` | 固定边界声明 |

### `checks[]` 条目

| 字段 | 说明 |
|---|---|
| `check_id` | 检查项 id；人工核查条款用条款 id |
| `clause_id` | 绑定的条款 id |
| `kind` | `machine` / `manual` |
| `status` | `PASS` / `FAIL` / `NOT_VERIFIED` |
| `reason` | 仅 `NOT_VERIFIED` 时出现，取值见预注册 §2 |
| `message` | 由 `kits/<kit>/messages.json` 模板渲染，单行 |
| `evidence` | 结构化证据；未核条款的检查项把观测值放在 `evidence.observed` 并标 `observed_is_not_a_verdict` |

## 3. 复算与校验

```bash
# 重算 core_sha256（不依赖写入路径）
python -m conformance.run --verify-receipt /tmp/ifc.json

# 复算全部样例 + 确定性 + 与已提交期望回执逐字节比对
python tools/verify_samples.py
```

篡改 `core` 的任何字段都会让 `--verify-receipt` 报 `RECEIPT TAMPER`。

## 4. 期望回执的固定值

`kits/<kit>/expected/*.receipt.json` 由 `python tools/verify_samples.py --write` 生成，生成时固定：

- `generated_at = "1970-01-01T00:00:00Z"`（仅用于逐字节复算比对）；
- `command` = 指向该期望文件的规范命令；
- `cwd = "."`（仓内相对），`input_path` 为仓内相对路径。

这样期望文件与机器无关，可在 CI 中逐字节比对。

## 5. 退出码与回执的关系

| 退出码 | 条件 |
|---|---|
| 0 | `summary.fail == 0`（可以含 `NOT_VERIFIED`） |
| 1 | `summary.fail > 0` |
| 2 | 用法或 I/O 错误（**不写回执**） |
| 3 | 仅 `--strict`：`summary.fail == 0` 且 `summary.not_verified > 0` |

内部异常不伪装成 `NOT_VERIFIED`：检查项抛出的异常会让 CLI 退出 2 且不写回执。
