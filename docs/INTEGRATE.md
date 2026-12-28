# 接入：把 conformance-kit 当依赖用

面向**第三方仓**：你要在自己的 CI 里跑这套检查、产出可复算回执，并让别人不用信任你也能重算。
回执格式本身见 [`RECEIPT.md`](RECEIPT.md)；本页只讲**怎么接、怎么钉、坑在哪**。

## 0. 三十秒跑通（零依赖）

```bash
git clone --branch v0.1.2 --depth 1 https://github.com/YIMENGLAOSHI/conformance-kit
cd conformance-kit

python -m conformance.run --kit midi-musicxml \
  --input kits/midi-musicxml/samples/minimal_ok.musicxml --receipt /tmp/m.json
python -m conformance.run --verify-receipt /tmp/m.json
```

期望：`core_sha256 = 224e27656078efab4e67b2b42bba8620524731dc1c41d37d897f53bff1d15482`，退出码 `0`。

注意这个值只在 `v0.1.2` 上成立：`core.engine.version` 参与哈希，换成 `v0.1.1`（`81b3bde`）你会得到
`dc71890590f975b3…`，换成 `v0.1.0`（`c64241e`）会得到 `a011040b448c0a11…`——三个都对，只是版本不同。

选 MIDI / MusicXML 作示例，是因为它是三个域里输入最小、最容易造样例的一个：
一份几十行的 XML 就能覆盖 12 个机器检查项，不需要 IFC 的 STEP 体量。

## 1. 钉版本：用 sha，不用 tag

**tag 会移动，sha 不会。** 想让"三个月后还能重算出同一个数"，钉 sha：

```yaml
- uses: actions/checkout@v4
  with:
    repository: YIMENGLAOSHI/conformance-kit
    ref: <v0.1.2 的 sha>        # v0.1.2
    path: deps/conformance-kit
```

```bash
# 本地等价写法
git init deps/conformance-kit && cd deps/conformance-kit
git remote add origin https://github.com/YIMENGLAOSHI/conformance-kit
git fetch --depth 1 origin <sha> && git checkout <sha>
```

sha 自己取，别抄别人的（tag 若被移动，抄来的数会静默过期）：

```bash
git ls-remote https://github.com/YIMENGLAOSHI/conformance-kit 'refs/tags/v0.1.2^{}'
```

约定：**机器读 sha，人读注释里的 tag**。`v0.1.2` 对应的 sha 写在 release 页正文里。
如果你需要**哈希长期不变**，钉 `v0.1.0` 的 `c64241e808f46b69632b0ffff2cd571fb69cdda5` 也完全合理——
版本号一动，`core` 哈希必然全变，这是设计使然，不是 bug。

两串哈希到底差在哪、两串为什么都真、自己怎么各复算一遍：
[`VERSION-PINNING.md`](VERSION-PINNING.md)。那条主张本身也进了引用登记，改一个值 CI 就红。

## 2. 在你自己的仓里放什么

| 位置 | 放什么 | 是否提交 |
|---|---|---|
| `deps/conformance-kit/` | 钉住的 kit 副本（或 CI 里 checkout 到该路径） | 不提交（CI 拉取） |
| 输入 | 你要检查的产物，如 `data/card.json`、`out/model.ifc` | 提交 |
| `compliance/receipts/*.json` | 回执 | **提交** |
| 复算脚本 | 一条能重算出同一 `core_sha256` 的命令 | 提交 |

不要提交：带绝对路径或当前时间戳的中间产物、`pytest` 副产物（如 `reports/verification_status.json`）。
回执本身不含路径与时间戳在 `core` 内，所以**提交回执是安全的**——它不泄露你的机器布局。

## 3. 最小 CI 步骤

```yaml
env:
  PYTHONPATH: deps/conformance-kit

steps:
  - run: python -m conformance.run --kit gxp-data-integrity \
           --input data/card.json --receipt compliance/receipts/card.json
  - run: python -m conformance.run --verify-receipt compliance/receipts/card.json
  - run: git diff --exit-code compliance/receipts   # 回执必须与提交的一致
```

最后一步是关键：**回执是产物，不是日志**。重跑后 `git diff` 有差异，说明你的输入或环境变了，
不能靠"再提交一次新回执"糊过去——那等于把证据换成新的。

退出码：

| 码 | 含义 | CI 里怎么处理 |
|---|---|---|
| 0 | 没有 `FAIL`（可以含 `NOT_VERIFIED`） | 通过 |
| 1 | 至少一项 `FAIL` | 失败 |
| 2 | 用法 / I/O 错误（不写回执） | 失败 |
| 3 | 仅 `--strict`：无 `FAIL` 但存在 `NOT_VERIFIED` | 按你的口径决定 |

`NOT_VERIFIED` 是**设计输出**，不是失败：它表示"这条条款原文没拿到，机器不敢判"。
把 `NOT_VERIFIED` 当红的仓，最后一定会去改断言——那是把诚实换成了绿灯。

## 3.5 用锁文件记住你钉的版本（推荐）

上一节靠 `git diff --exit-code` 守"回执没被悄悄换掉"。它够用，但有个空档：
**换了 kit 版本、或换了输入，再提交一份新回执**，`git diff` 是干净的，没人知道哈希为什么变了。

补法是一份 `conformance.lock.json`：

```json
{
  "schema": "conformance-kit/lock/1",
  "pin": {"repo": "YIMENGLAOSHI/conformance-kit", "commit": "<40 位 sha>", "version": "0.1.1"},
  "entries": [
    {"kit": "midi-musicxml", "input": "data/your.xml",
     "receipt": "compliance/receipts/your.json",
     "core_sha256": "<你第一次跑出来的值>"}
  ]
}
```

然后用 `tools/verify_lock.py` 核两遍：回执自洽（重算 == 自报）、重算 == 锁里登记；
加 `--rerun` 再直接重跑一遍比哈希——核的是"还能不能算出来"，不只是"文件没被改"。

锁别手抄，用 `tools/init_lock.py` 生成。**这个脚本晚于两个早期发布版本**（`v0.1.0` 的 `tools/`
只有 3 个脚本、`v0.1.1` 有 4 个，生成/核锁这几件都在其后才加；`v0.1.2` 起才有），
所以钉 `v0.1.0`/`v0.1.1` 时"检出那个 sha、用它自己的 `init_lock`"是 `No such file`。照 `verify_lock` 那样取两份：

```bash
# 代码：钉住的那份（算 core 用它）
git clone --filter=blob:none --no-checkout https://github.com/YIMENGLAOSHI/conformance-kit deps/conformance-kit
git -C deps/conformance-kit checkout <你锁里的 sha>
# 工具：当前 main（检查器/生成器要比被检查的东西新）
git clone --depth 1 https://github.com/YIMENGLAOSHI/conformance-kit deps/kit-tool

PYTHONPATH=deps/kit-tool python deps/kit-tool/tools/init_lock.py \
  --kit-root deps/conformance-kit \
  --entry midi-musicxml=data/your.xml --entry gxp-data-integrity=data/card.json
```

它会跑一遍、把回执写到 `compliance/receipts/`、把 `core_sha256` 写进锁；`pin` 自动等于
`--kit-root` 那份检出的 HEAD 与版本。
输入变了而你没给 `--force`，它拒绝写入并把"旧值 → 新值"摆出来——先解释清楚，再强制更新。
回执命名不合默认的 `{kit}-{stem}.json` 时用 `--receipt-pattern`（例如 `"{stem}.receipt.json"`），
不必为了迁就工具去改历史文件名；已经提交在库里的回执，core 没变就一个字节都不动。

**`--pin-commit` 不能写成别的提交。** 给了和这份代码 HEAD 不同的 sha，它直接拒绝：
core 来自 A、pin 写 B 的锁是假话，下游 `--check-pin` 会红，但红在别人仓里、查不出是写锁
这一步错的。要钉别的提交就去 `git worktree add <目录> <sha>`，再用 `--kit-root` 指过去。

**kit 检出是脏的就别生成锁。** `conformance/`、`kits/`、`tools/` 下有未提交改动时它直接拒绝：
`pin.commit` 的语义是"这串哈希是从这个提交算出来的"，脏的时候 core 来自"HEAD + 你的改动"，
锁却会把 pin 写成 HEAD。于是之后在干净检出上 `--rerun` 必然对不上，而报出来的是
"输入或 kit 版本变了"——**方向指错了**，人会去翻输入，翻很久才发现是生成锁那天没提交。
改 README/CHANGELOG 不算（不影响哈希），不拦。

两条容易被忽略的核验项：

- **`--check-pin`**：核"跑着的这套代码，提交号就是锁里那个"。`--rerun` 只证明"这套代码能算出
  锁里的值"；CI 里若检错了提交而两者行为一样，`--rerun` 仍会绿。消费方 CI 应当两个都开。
  在 kit 仓内自验模板时**不要**开（HEAD 已经往前走，模板钉的是历史提交）。
  它判三条：`pin.commit` 必须是 40 位完整 sha；那个提交必须还在检出里（force-push 之后钉版
  就是空话）；锁里的 `version` 必须等于钉住那份代码的版本（版本参与 core 哈希）。
- **`--kit-root <检出>`**：用哪份 kit 代码重跑。默认是本文件所在仓。需要"用人家钉的那个提交去
  重算"时用它——本仓的周更作业就是这样替消费方核锁的（见下）。

现成可拷的模板（含 workflow）：[`examples/consumer-template/`](../examples/consumer-template/)。
本仓 CI 每次都拿它自验一次（锁 + 重跑），所以它不会烂在仓库里。

真实消费方是 `drug-line`：它的仓根有一份 `conformance.lock.json`（钉 `c64241e` / v0.1.0）。
**它自己不核这份锁**——消费方仓的 CI 只 checkout 自己，拿不到核验器；核它的是本仓
`.github/workflows/cross-repo.yml`：设了每周一 03:17 UTC 的 cron，把 `drug-line` 拉下来，按锁里钉的提交建一个 worktree，
用那份代码重跑三个输入，并核"跑的确实是钉的提交"。这就是"枢纽"的具体含义：
不是发一份规范，而是**替消费方验一遍他说的话**——理想节奏是每周一次。

先说清一件事：这条 cron **至今没有产出过一次 `schedule` 运行**（截至 2026-12-28，4 次运行全是手动触发）。
`ci.yml` 里那道跨仓作业只 checkout 自己，别的仓那几条恒为 `NOT_VERIFIED`，`drug-line` 锁的 `--rerun`
也只在这里跑——也就是说，cron 不跑，这些核验就只在有人手动触发时才成立。需要时手动触发，
判断标准与手动命令写在那个工作流的头注释里。

升级 kit 时锁必须一起改，并且要在提交信息里说清"哪几行 core 变了、为什么"——
版本参与哈希，换了版本必然换哈希，这不是需要遮掩的事。

## 3.6 升级钉版：一次真做过的演练

升级不是"改个 sha 再跑一遍"。三件事会同时变：`pin`、每份回执里的 `core.engine.version`、
每串 `core_sha256`。少改一处，门禁就会红——这是它该有的样子，但你得知道会红在哪。

本仓拿 `drug-line` 做过一次完整演练（0.1.0 → 0.1.1；2026-12-28 又用 `0.1.2` 复演了一次。
两次都在沙盒副本里做的，没推任何东西）：

| 步骤 | 实测 |
| --- | --- |
| 只把 `pin` 改到新提交、不给 `--force` | `init_lock` 拒绝写入，摆出三行 `旧core → 新core`，工作树干净 |
| 加 `--force` 重跑 | 锁 + 三份回执一起更新；用新版本代码核：`entries=4 pass=4` |
| 升级后跑本仓自己的门禁（`receipt --check`） | `回执 OK` |
| **只改锁、忘了回执** | 三份回执全部 `FAIL`，报 `core_sha256=<旧值> ≠ 锁里登记 <新值>`（0.1.2 复演时是 `b746e648…` 对 `189d436f…`） |
| **锁和回执都改完、文档忘了改** | 自有门禁 `verify_stale --strict` 报 6 处 `文件:行号`，退出码 1 |

会一起变的地方（0.1.2 复演时实测）。这里不写"共 N 处"这种总和：三类落点的数法不同
（回执按文件、文档按出现位置、登记按条目），加总只会造出一个没人在核的数：

| 位置 | 谁会发现你漏了 |
| --- | --- |
| 3 份 `compliance/receipts/*.receipt.json` | `verify_lock`（回执与锁不一致）、本仓 `receipt --check` |
| `conformance.lock.json` 的 `pin` 与三串 core | `init_lock` 拒绝写入；`--check-pin` |
| 引用这些哈希的文档（复演时 2 份、6 处） | 本仓 `verify_stale --strict`——注意**不是** `--scan`：它只要求"这串登记过"，不要求"这串还有效"（见 3.7） |
| kit 侧 `citations.json` 里登记的那几条（复演时 4 条） | kit 的 `citations` 作业与周更跨仓作业 |

一条经验：**先把文档里的数字改成"待重算"，再跑工具填值**。反过来的话，你会有一段时间
文档写着旧值而锁已是新值，那段时间 `--scan` 是红的，容易被人当成"工具又抽风"。

另一条：升级要一次做完。分两次提交（先锁后回执）会留下一个中间状态，
如果 CI 挂在中间那次提交上，后来的人分不清是"没改完"还是"改错了"。

### 3.7 升级之后：把"漏没漏"交给命令，别靠记性

上面那张清单里，锁和回执有闸门守着，**文档里抄着的那几串值没有**：
`verify_citations --scan` 只要求"这串值被登记过"，不要求"它还是当前的真值"。
于是升级完、锁和回执都对，文档还写着旧值，所有闸门却都是绿的——直到有人照着文档复算。

`tools/verify_stale.py` 补这一格：找出"已经被换掉的 core"，在整个工作树里搜一遍，逐条报
`文件:行号`。它有两种找法，差别不是偏好，是**能不能在提交之后仍然看得见**。

**第一种（默认）：沿这个锁文件自己的提交历史往回走。**

```bash
# 升级前、升级后、很久以后，都可以跑
python <kit>/tools/verify_stale.py --lock conformance.lock.json
# 也可以显式给上一版
python <kit>/tools/verify_stale.py --lock conformance.lock.json --previous-lock /tmp/old.lock.json
```

第一版只取 `git show HEAD:<锁>`，于是有个洞：**升级一提交，它就瞎了**——HEAD 的锁成了新锁，
"被换掉的值"再也无从知道，而那之后才是文档被反复阅读的时间。现在改成沿文件自己的历史
往回找第一版 core 与当前不同的锁，升级前后都成立。实测（`drug-line` 锁改 0.1.1 并**提交**、
回执与文档故意不动）：旧写法报"没有 core 被换掉"（假绿），现在报 `retired=3 hits=9`，
点名三份回执的 `core_sha256` 行加两份文档的六行。

**第二种（本仓自己用）：拿 kit 的退役登记表。**

```bash
python <kit>/tools/verify_stale.py --retired <kit>/retired.json --pin-version 0.1.2 \
  --allow retired-allow.json
```

`retired.json` 由 `tools/build_retired.py` 从**发布标签**算出（不是手写）：每个样例的 core
在哪些版本里是期望值、从哪个版本起不是。它比"回看一版"看得更远——两个版本以前的旧值也抓得到。
但它只包含 **kit 自己样例**的 core，消费方的 core 由消费方的输入决定，kit 不可能知道；
所以**消费方用第一种，不要指望这张表替你说你的仓**。

三个约定要记住：

- **第一次生成锁、或浅克隆（`fetch-depth: 1`）时，它报 `NOT_VERIFIED`**，不是 `PASS`。
  "没得比"和"比过了没问题"不是一回事；`--strict` 下前者会让构建失败。CI 里要 `fetch-depth: 0`。
- 它只查 64 位十六进制的整串。写成 `d48659d5…` 这种截断形式不会被它抓到——**截断值不参与核验**，
  要么写全、要么写"见 `conformance.lock.json`"。
- 有些旧值是**故意**要留的（"两个版本差在哪"的对照表）。那种位置登记在 `retired-allow.json`，
  每条必须写 `why`；工具每次都会打印"豁免了几处"——
  豁免表是用来留痕的，不是用来让检查变绿的。
- 登记了却**已经不再命中**的条目（值被改成新的、文件被删了）会被逐条打印出来，
  并在 `--strict` 下让退出码变 1。这不是找茬：死条目留在表里，下一次真需要豁免的东西
  就混在里面没人看得出哪条还算数。要么删掉它，要么把路径/值改准。

本仓 CI 会用它核随模板发出去的那份锁、核本仓自己的文档，并核 `retired.json` 与标签是否一致；
周更作业也会用它核 `drug-line`。


### 3.8 把自己的门禁装在自己仓里（别只靠枢纽的周更）

上面每一条都要求有人**按时**去跑。核 `drug-line` 的那步在 kit 仓的 `cross-repo.yml` 里，设了每周一一次的 cron——
也就是说：**drug-line 的锁还成不成立，取决于另一个仓有没有按时运行**。那个作业停了、被归档了、
权限变了，drug-line 的锁就静默腐烂，而且没人会知道。

这不是假设，是已经发生的事：那个 cron 自建立起一次都没触发过（4 次运行全是手动）。
眼下没造成假绿——本仓 `ci.yml` 只 checkout 自己，别的仓那几条在那里报 `NOT_VERIFIED` 而不是假装通过；
但"报不出结论"和"没人去看"是一回事：这段时间里 `drug-line` 的锁成不成立，实际上没有人核过。
所以下面这段不是"最佳实践建议"，是补洞。

所以消费方得能在自己仓里自证。`examples/consumer-template/conformance.yml` 就是这段 YAML，三步：

1. 按锁里的 `pin.commit` 检出 kit 的**代码**（重算必须用这份）；
2. 另取一份 kit 的**当前 main**，只要 `tools/`（检查器要比被检查的东西新）；
3. 跑 `verify_lock --kit-root <钉住的检出> --rerun --strict --check-pin`。

**第 1、2 步分开是必须的，不是讲究。** 实测：`drug-line` 钉的 `c64241e`（v0.1.0）里**根本没有**
`verify_lock.py`——锁这套机制本身就晚于它。工具若也跟着钉住的检出取，这一步直接 `No such file`。
模板的第一版就是这么写的，改掉了。

不想取两份也可以：把 `tools/verify_lock.py`（要盯文档就再加 `verify_stale.py`）拷进你仓的 `tools/`。
它们只是调度，不参与哈希；代价是这份拷贝会变旧，得你自己记得换。

#### 一个必须知道的坑：`--kit-root` 会不会真的换掉代码

第一版 `verify_lock.py` 在模块级写了 `from conformance.console import ...`。而 `--kit-root` 要等
`main()` 解析完参数才知道指向哪份代码——那一刻之前，`sys.modules` 里已经有**本文件所在仓**的
`conformance` 了；之后再往 `sys.path` 前面插也没用，导入只发生一次。

于是"用钉住的版本重算"静默变成"用我手边的版本重算"。两个方向都实测过：

- 工具取自新版（0.1.1）、`--kit-root` 指 0.1.0：三份回执全判红，看着像消费方乱改了输入——**假红，冤枉人**；
- 工具与钉版同版本时：连"版本不一致"那句提示都不会出现（它比的是自己）——**假绿，门禁白装**。

现在模块导入时不加载任何 `conformance`（编码兜底改成文件内自带的小函数），`--kit-root` 生效前
不碰这个包。`tests/test_kit_root_isolation.py` 盯这一条：导入本模块后 `sys.modules` 里不许出现
`conformance`；`--kit-root` 指到一份改了版本号的副本时，输出里必须出现那份副本的版本号。


## 4. 回执契约（三条就够）

1. `core` 里不含时间戳、路径、命令行；它们在外层信封，不参与哈希。
2. `core_sha256 = sha256(canonical_json(core))`（`sort_keys=True`、`ensure_ascii=False`、UTF-8）。
3. 同一输入重跑 → `core_sha256` 必然一致；改 `core` 任何字段再声称"重跑过" → `--verify-receipt` 报 `RECEIPT TAMPER`。

## 5. 跨平台：最容易踩的坑

回执里的哈希都是**字节**哈希（`catalog.sha256`、`input.sha256`）。任何"检出时被转换"或"写盘时被转换"，
都会让同一份提交在不同平台算出不同的 `core_sha256`。两个已经踩过的实例：

- **检出转 CRLF**：Windows 上 `core.autocrlf=true` 会把 `standards/catalog.yaml` 与文本样本转成 CRLF，
  `catalog.sha256` 从 `8fa4a87d…` 变成 `e079e21c…`。本仓已用 [`.gitattributes`](../.gitattributes)
  钉死 `* text=auto eol=lf`；你复制 kit 到别处时也要 `git clone -c core.autocrlf=false`。
- **写盘转 CRLF**：Python 默认文本模式在 Windows 把 `\n` 写成 `\r\n`，回执字节就与 Linux 不同。
  `dump_receipt()` 已固定 `newline="\n"`。你自己写回执时同样要显式指定。

判据一句话：**"本地过、CI 不过"的哈希差异，先查换行符。**

CI 同时跑 `ubuntu-latest` 与 `windows-latest`，其中 Windows 作业会断言工作树无 CRLF、回执无 `\r`。

## 6. 和别的回执怎么并存

本账号里还有一套自建回执（形如 `external-receipt-package-v3`），长得像但不是一回事：
本 kit 证"一个输入 × 一批条款"的逐条判定，那套证"一批请求 × 一个状态机"的完整性与未伪造。
两者能互引、不能互代，字段级对照与选用规则见 [`RECEIPT-SCHEMAS.md`](RECEIPT-SCHEMAS.md)。
如果你在自己仓里也有一套回执，建议照那一页的六个维度写清楚"证什么 / 不证什么"——
回执之间串味，比回执算错更难发现。

还有一层是**引用**：你在文档里写下"钉的是某个提交、那串哈希是这个"，这句话
同样需要机器守。把登记行写进 `citations.json`，`python tools/verify_citations.py --check`
会在本地有检出时逐条核；核不动的报 `NOT_VERIFIED`，不会假装通过。

登记表靠人写，于是还漏一半：**没登记的引用等于没人看**。补这一半用扫描——

```bash
python tools/verify_citations.py --scan                 # 列出文档里既没登记、也不在白名单的哈希
python tools/verify_citations.py --scan --strict-scan    # 有未登记的就退出码 3
```

扫的是 `*.md` 里所有 64 位十六进制串，减去已登记值和 `citations.json` 里
`external` 段的那些。`external` 只对仓内确实复算不了的东西开口（上游标准源文件、
别人仓里的 notebook 单元等），每条必须写清为什么核不了；连"这是什么"都还没弄清的，
标 `status: "UNRESOLVED"` 单列一类，扫描会把它算作可见但不冒充已核。
这条闸门对本仓自己也开着——往 `docs/` 里贴一串来源不明的哈希，CI 就红。

## 7. 边界

本工具不构成认证、审计结论或法律意见，`boundary` 字段固定写明这一点。
它给的是"在只引用可公开核到的条款原文这一约束下，能否机器判定、判定到什么级别"，
证据分级见 [`EVIDENCE-LEVELS.md`](EVIDENCE-LEVELS.md)。用它对外说话时，别把 `PASS` 说成"合规"。
