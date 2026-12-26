# 消费方扣版模板（钉住，且被 CI 守着）

这个目录解决一件事：**你在自己的仓里钉了 kit 的某个版本，半年后怎么知道它没变味。**

答案不是"相信回执文件没被改"，而是把"我记住的那串 `core_sha256`"写进 `conformance.lock.json`，
让 CI 每次核两遍：

1. 回执文件里**重算**出来的 core，必须等于它自己写的 `core_sha256`（防手改）；
2. 重算值必须等于锁里登记的值（防换输入、防悄悄升版本）。

加 `--rerun` 再往下一层：直接用锁里的 `kit` 与 `input` 重跑一遍，比"新算出来的 core"与锁——
这时核的是**能不能真的复算出来**，不只是"文件没被动过"。

## 三步接入

**1. 拷两个文件到你的仓根**

- `conformance.lock.json`（把 `pin.commit` 换成你要钉的 40 位 sha）
- `conformance.yml` → 放到 `.github/workflows/conformance.yml`

**2. 用一条命令生成锁（别手抄 64 位哈希）**

```bash
git clone --filter=blob:none --no-checkout https://github.com/YIMENGLAOSHI/conformance-kit deps/conformance-kit
git -C deps/conformance-kit checkout <你锁里的 sha>

PYTHONPATH=deps/conformance-kit python deps/conformance-kit/tools/init_lock.py \
  --entry midi-musicxml=data/music.xml \
  --entry gxp-data-integrity=data/card.json
```

它会：跑每个输入 → 把回执写到 `compliance/receipts/` → 把算出的 `core_sha256` 写进
`conformance.lock.json`，`pin` 自动取当前检出的 sha 与版本。

几条硬规矩（都是为了防止无意中改掉证据）：

- `input` 必须是**相对路径**（绝对路径会泄露机器布局，换台机器也跑不了）；
- 输入变了而你没加 `--force`，它**拒绝写入**，只把"旧值 → 新值"摆出来让你先解释清楚；
- 值没变就不重写文件；一次只跑一个 kit 时，锁里其他条目不会被抹掉。

想钉某个发布，就先 `git -C deps/conformance-kit checkout <发布 tag 的 sha>` 再生成；
或者直接 `--pin-commit <40 位 sha>`。

不用工具也可以手抄回执里的 `core_sha256`——但要记住：**输入路径会进 `core.input`**，
锁里的 `input` 必须和生成回执时用的是同一个字符串，换路径等于换锁。

**3. 本地先跑一遍，再交给 CI**

```bash
PYTHONPATH=deps/conformance-kit python deps/conformance-kit/tools/verify_lock.py \
  --lock conformance.lock.json --rerun --strict
```

三条 `PASS` 之后提交。CI 里跑的是同一条命令。

## 几个容易踩的点

- **钉 sha，不钉 tag。** tag 会移动（本仓 `v0.1.0` 就移动过一次）。锁里写 40 位提交 sha。
- **升级 kit 时锁必须一起改。** 回执的 `core.engine.version` 参与哈希，换版本一定换哈希——
  这不是 bug，是"版本本身被哈希"的设计。升级的正确动作是：改 `pin`、重跑、把新 core 写进锁、
  在提交信息里说清"哪几行 core 变了、为什么"。
- **锁不是白名单。** 它不判断"你的数据合规"，只回答"同样的输入 + 同样的 kit，是否还得出同一串哈希"。
- **`--strict` 的意义**：取不到远端（例如 CI 没网）时 `NOT_VERIFIED` 会让构建失败，
  而不是悄悄跳过。你要的是"没核就是没核"，不是"没核也算过"。

## 和 `citations.json` 的区别

| 文件 | 在哪 | 回答什么问题 |
| --- | --- | --- |
| `citations.json` | kit 仓 | "谁引用了谁、那串哈希应等于什么"——引用本身可核 |
| `conformance.lock.json` | 你的仓 | "我钉住的版本，产出的回执还是不是那串"——消费方的门禁 |

两者都不联网猜数：查不到就说 `NOT_VERIFIED`。
