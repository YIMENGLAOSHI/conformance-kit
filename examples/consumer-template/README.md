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

`init_lock.py` 晚于两个早期发布版本（`v0.1.0` 的 `tools/` 只有 3 个脚本、`v0.1.1` 有 4 个；`v0.1.2` 起才有），
所以钉 `v0.1.0`/`v0.1.1` 时"检出你钉的 sha、用它自己的 `init_lock`"是 `No such file`。取两份：

```bash
# 代码：钉住的那份，算 core 用它
git clone --filter=blob:none --no-checkout https://github.com/YIMENGLAOSHI/conformance-kit deps/conformance-kit
git -C deps/conformance-kit checkout <你锁里的 sha>
# 工具：当前 main，生成器要比被算的东西新
git clone --depth 1 https://github.com/YIMENGLAOSHI/conformance-kit deps/kit-tool

PYTHONPATH=deps/kit-tool python deps/kit-tool/tools/init_lock.py \
  --kit-root deps/conformance-kit \
  --entry midi-musicxml=data/music.xml \
  --entry gxp-data-integrity=data/card.json
```

它会：跑每个输入 → 把回执写到 `compliance/receipts/` → 把算出的 `core_sha256` 写进
`conformance.lock.json`，`pin` 自动取 `--kit-root` 那份检出的 sha 与版本。

几条硬规矩（都是为了防止无意中改掉证据）：

- `input` 必须是**相对路径**（绝对路径会泄露机器布局，换台机器也跑不了）；
- 输入变了而你没加 `--force`，它**拒绝写入**，只把"旧值 → 新值"摆出来让你先解释清楚；
- 值没变就不重写文件；一次只跑一个 kit 时，锁里其他条目不会被抹掉；
- 回执命名不是 `{kit}-{stem}.json`（比如你已经用了 `<stem>.receipt.json`）就加
  `--receipt-pattern "{stem}.receipt.json"`，别为了迁就工具去改历史文件名；
- `--pin-commit` **不能**写成和这份代码 HEAD 不同的提交，写了会被拒绝。core 来自 A、pin 写 B
  是给锁留一处假话。要钉别的提交：`git -C deps/conformance-kit worktree add <目录> <sha>`，
  再用 `--kit-root <目录>` 指过去。

想钉某个发布，就 `git -C deps/conformance-kit checkout <发布 tag 的 sha>` 再生成——
pin 会自动等于它，不用手写。

不用工具也可以手抄回执里的 `core_sha256`——但要记住：**输入路径会进 `core.input`**，
锁里的 `input` 必须和生成回执时用的是同一个字符串，换路径等于换锁。

**3. 本地先跑一遍，再交给 CI**

```bash
PYTHONPATH=deps/kit-tool python deps/kit-tool/tools/verify_lock.py \
  --lock conformance.lock.json --kit-root deps/conformance-kit --rerun --strict
```

三条 `PASS` 之后提交。CI 里跑的是同一条命令，只多两样东西。

**CI 里要取两份 kit。** `conformance.yml` 第 1 份按锁里的 sha 检出（当 `--kit-root`，重算用它），
第 2 份只要当前 main 的 `tools/`（当检查器）。分开取不是讲究：`v0.1.0` 里还没有 `verify_lock.py`，
工具跟着钉住的检出走就会 `No such file`。你现在**必须在 CI 里再加 `--kit-root`**，指向前一份检出。

如果 CI 里是**按锁里的 `pin` 检出 kit**（推荐这样，别在 CI 里再写一遍 sha），再加一个
`--check-pin`：它核"跑着的这套代码，提交号就是锁里那个"。`--rerun` 只证明"这套代码能算出
锁里的值"——万一 CI 检错了提交、而两个提交行为恰好一样，`--rerun` 仍会绿，`--check-pin` 不会。

```bash
python .../tools/verify_lock.py --lock conformance.lock.json --kit-root <钉住的检出> \
  --rerun --strict --check-pin
```

有三个细节值得知道：

- 如果你的回执**已经提交在库里**，`init_lock` 只在 core 真变了时才重写它（`generated_at`
  每次都不同，core 相同就保留原字节）——所以"跑一下看看"不会弄脏工作树。
- 你钉的那个提交比 `verify_lock.py` 出现得早也没关系：模板默认把工具和 kit 代码分开放，
  工具可以用新的，代码必须是钉的那个。
- **升级钉版之后多跑一条**：`verify_stale.py` 沿你锁文件自己的提交历史往回找上一版，
  把那一版里被换掉、却还留在文档/回执里的值逐条报 `文件:行号`。锁和回执有闸门守，
  文档里抄着的那几串值没有——这是升级最容易漏的一处。**提交之后照样能跑**（它看的是历史，
  不是 `HEAD`），所以可以挂进 CI；CI 里记得 `fetch-depth: 0`，浅克隆它只会报 `NOT_VERIFIED`。
  ```bash
  python .../tools/verify_stale.py --lock conformance.lock.json --strict
  ```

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
