# 两套回执语义对照：`conformance-kit/receipt/1` vs `external-receipt-package-v3`

本文只做一件事：说清本账号里**并存的两套回执**各证什么、为什么不能互相替代。
不含新约定，也不改变任何已有回执的语义。

起因是一次真实误记：把 `drug-line` 的 kit 钉版 `1ffd9e2` 记成了 `TOE-SYLVA` 的钉版，
并据此推出"升版要连带走一串回执"。核实后 `TOE-SYLVA` 全树与完整历史里都没有这个 sha。
两套东西长得像（都叫回执、都用 `core_sha256`、都拒绝把未核写成通过），但证的是两件不同的事。
**长得像的地方最容易串味，所以写下来。**

## 1. 一句话定位

| | 证的对象 | 一句话 |
|---|---|---|
| `conformance-kit/receipt/1` | **一个输入 × 一批条款** | 机器按条款判这个文件，逐条给 PASS / FAIL / NOT_VERIFIED |
| `external-receipt-package-v3` | **一批请求 × 一个状态机** | 机器判"8 张请求单齐备、引用哈希三方对齐、签名栏确实空着" |

前者是**判定**，后者是**完整性 + 未伪造**。前者能说"这文件不满足条款 11.10e"，
后者能说"这 8 条都还没被外部确认，而且没人偷偷把它们写成已确认"。

## 2. 结构对照

| 维度 | kit `receipt/1` | TOE `external-receipt-package-v3` |
|---|---|---|
| 顶层键 | `schema` `core` `core_sha256` `generated_at` `input_path` `command` `cwd` `boundary` | `generated_at` `command` `cwd` `summary` `core` `core_sha256` |
| `core` 装什么 | `engine` `kit` `catalog` `standards` `clauses` `input` `checks` `summary` `evidence` `disclosures` `boundary` | `schema` `index_file` `checklist_file` `expected_ids` `excluded_ids` `requests` `receipt_hashes` `form_fields` `status` |
| 哈希算法 | `sha256(canonical_json(core))`：`sort_keys=True`、`ensure_ascii=False`、分隔符 `(",",":")`、UTF-8 | **同算法**（`canonical()` 实现一致） |
| 时间戳 | 外层 `generated_at`，**不入哈希** | 同；CI 用固定 epoch 重新生成后 `diff -u` |
| 路径 / 命令行 | 外层 `input_path` `command` `cwd`，**不入哈希** | 同；`cwd` 固定 `"."` |
| 判定词表 | `PASS` / `FAIL` / `NOT_VERIFIED` + `reason` | `external_receipt_confirmed` (bool)、`eligible_to_promote`、`current_verdict` |
| 谁生成 | kit CLI（`conformance/run.py`） | 各仓自带探针（如 `framework/external_receipt_probe.py`） |
| 失败即红 | 退出码 0/1/2，`--strict` 才 3 | `all_green=false` 时退出码 1 |

两边共同的确定性做法值得记一笔：**时间、路径、命令行一律放外层信封，不进哈希**。
这样同一输入在任何机器重跑，`core_sha256` 都一样；要整份字节一致，再额外固定 `generated_at`
（kit 样例固定 `1970-01-01T00:00:00Z`，TOE 的 CI 也是这么做的）。

## 3. 为什么不能互证

| 拿到一条 | 它能证明 | 它**不能**证明 |
|---|---|---|
| kit 的一条 `PASS` | 该条款的机器判定在这个输入上成立 | 这条结论被同行/外部确认过 |
| kit 的 `NOT_VERIFIED` | 机器不判这一条（附 `reason`） | 这一条实际上是错的 |
| TOE 的 `all_green` | 8 张请求单齐备、哈希三方对齐、签名栏为空 | 8 条条款判定本身正确 |
| TOE 的 `external_receipt_confirmed=false` | 尚未收到外部签字 | 永远收不到 |

所以：**能互引，不能互代。**
TOE 可以引用某仓的 kit 回执，证明"这张请求单背后的门禁输出是可复算的"；
kit 不能引用 TOE 的回执去证明"某标准某条款符合性"——那不在它的判定范围里。

两套东西共享的只有最低层那一条：**只证"机器按写下来的规则判过"，且绝不把未核写成通过。**
这也是它们看起来像的原因。

## 4. 该用哪套

| 你要证的事 | 用哪套 | 原因 |
|---|---|---|
| 一个文件是否符合某标准某条款 | kit | 逐条款，带 `quote`、`locator`、来源链接 |
| 一条研究结论是否已被外部确认 | TOE 式 | 状态机 + 签名栏；签名只能人来填，机器不许代填 |
| 输出可被第三方复算（不装任何工具） | 两者都是 `core_sha256` | 8 行标准库即可重算 |
| 同一份提交在不同平台字节一致 | 两者都要 `.gitattributes` + `newline="\n"` | 见 §5 |
| 一条"某仓钉了某物"的事实 | 回那个仓 `git grep`；登记行可交给 `tools/verify_citations.py` | 回执只证它自己那次判定，不证别处的引用 |

## 5. 两边都踩过的同一个坑

平台相关的字节会污染证据，且**伪装成通过**：

- kit：`core.autocrlf=true` 把 `standards/catalog.yaml` 检出成 CRLF，目录哈希从 `8fa4a87d…` 变 `e079e21c…`；
- TOE：探针 `Path.write_text(encoding="utf-8")` 在 Windows 写 CRLF，重新生成 8925 B 而已提交 blob 8747 B，
  本机跑 CI 那段 `diff -u` 是拿 CRLF 比 CRLF——**通过，但从未与仓库字节对齐**。

两处都用同一套办法收口：写盘显式 `newline="\n"` + 顶层 `.gitattributes` 固定 `eol=lf`。
判据一句话：**一个"逐字节一致"的断言，必须说清比的是哪两个字节。**
两侧同时受同一个平台习惯影响时，它退化成自证。

## 6. 复算入口

kit：

```bash
# 全部样例的期望回执复算
python tools/verify_samples.py

# 单个回执：core_sha256 = sha256(canonical_json(core))
python -m conformance.run --kit <kit-id> --input <file> --receipt out.json
```

TOE 式（以 `TOE-SYLVA` 为例）：

```bash
python framework/external_receipt_probe.py --selftest
python framework/external_receipt_probe.py --verify-receipt framework/external_receipt_results.json
```

两者都只读已提交字节、都不采信文件自报的哈希字段——这一点是两套回执可以直接对话的基础。

引用本身也有机器守：`citations.json` 登记"谁钉了谁、那串哈希该等于什么"，`python tools/verify_citations.py --check` 逐条核；查不到本地检出时报 `NOT_VERIFIED`，不联网猜、也不降级成通过。`--self-test` 会篡改一条登记的哈希，验证它确实会变红。`--scan` 补另一半短板——把 `*.md` 里所有 64 位哈希挑出来，减去已登记与 `external` 白名单，剩下的就是"写了却没人核"的；`--strict-scan` 让它变成硬闸门。
