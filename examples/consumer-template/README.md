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

**2. 生成你自己的回执，把 core 填进锁**

```bash
git clone --filter=blob:none --no-checkout https://github.com/YIMENGLAOSHI/conformance-kit deps/conformance-kit
git -C deps/conformance-kit checkout <你锁里的 sha>

PYTHONPATH=deps/conformance-kit python -m conformance.run \
  --kit midi-musicxml --input path/to/your.xml --receipt receipts/your.json --quiet

python -c "import json;print(json.load(open('receipts/your.json'))['core_sha256'])"
```

把打印出的 64 位值写进锁里那一行的 `core_sha256`，`input` 写你跑它时用的同一个相对路径
（路径会进 `core.input`，换路径等于换锁）。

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
