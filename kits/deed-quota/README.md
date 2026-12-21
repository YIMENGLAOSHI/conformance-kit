# deed-quota kit —— 归属域（attribution）宣告卡片的可判定子集

规范来源：`evidence-schema` docs/41（SID v1.2 提案，main 在册）；条款登记于
`standards/catalog.yaml` 域 `attribution`。本 kit 判**宣告文档的算术/语法层一致性**，
不判断任何人的实际认知——这条自我限制本身就是 R4 禁令的应用。

## 输入：announcement-card（JSON）

```json
{
  "subject": "Dr. L",
  "ground": "Dr. L 证明了蛋白 P 在衰老细胞中累积",
  "claims": ["报道其获奖与访谈"],
  "reach": {"views": 14000000},
  "text": "自由文本（新闻稿正文摘录）"
}
```

## 检查项

| check_id | 条款 | 判定 |
|---|---|---|
| `dq.ground_field` | DQ-GROUND-FIELD | `subject` 非空而 `ground` 缺失→NOT_VERIFIED(input_missing)；为空→FAIL；无 subject→PASS（义务不触发） |
| `dq.ground_lossless` | DQ-GROUND-LOSSLESS | ground 须含主语指称+动作词，且不含合并残留形容词（iconic/legendary/传奇/顶流…） |
| `dq.r4_claim` | DQ-R4-PROHIBITION | `claims[]` 与 `text` 中禁止『触达/曝光/阅读量 … 说明/证明 … 理解/认知』模式（统计→理解推理） |

## 运行

```bash
python kits/deed-quota/check.py --input kits/deed-quota/samples/card_ok.json
python -m conformance.run --kit deed-quota --input <card.json> --receipt out.json
python -m conformance.run --verify-receipt out.json
```

## 边界（不构成认证）

- 动作词表与残留形容词表是**词表起点**，不是完备集；按域扩充走 catalog CHANGELOG。
- 阈值类治理决定（空洞比 ε 等）在 manual clause `DQ-THRESHOLD-GOV`，本 kit 不判。
- 判定为 PASS 只说明"宣告文档语法合规"，不说明认识真实发生（R4）。
