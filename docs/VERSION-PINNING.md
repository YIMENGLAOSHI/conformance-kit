# 版本与钉法：同一个样例，三串哈希，都真

先说结论：

- **同一份样例、同一台机器、同一份工具代码**，在 `v0.1.0` / `v0.1.1` / `v0.1.2` 上算出来的 `core_sha256` 各不相同。
- 前两个版本之间只差**版本号被算进了哈希**（`core.engine.version` 与 `core.kit.version`），不是数据变了、不是结果变了。
- `v0.1.2` 与 `v0.1.1` 另外还差**规范目录的哈希**（`core.catalog.sha256`）：`deed-quota`（归属域）把
  `attribution` 域加进了 `standards/catalog.yaml`，而目录本身是被哈希的输入之一。这也不是"结果变了"，
  是"被判的东西多了一个域"。
- 所以三串哈希**都是真的**，各自属于一个版本。哪一串对，取决于你钉了哪个提交。

如果你只想知道"我该钉哪个"，跳到 [怎么选](#怎么选)。

## 实测：差几个字段，其余逐字段相同

以最轻的 MIDI 示例 `kits/midi-musicxml/samples/minimal_ok.musicxml` 为例，
把三个提交里的期望回执取出来逐字段对比（`git cat-file` 取字节，不跑工具）：

| 项 | 值 |
| --- | --- |
| 三份文件字节数 | `24632` / `24632` / `24632` |
| 扁平化后字段数 | `403` / `403` / `403` |
| `v0.1.0` vs `v0.1.1` 不同的字段 | **3 个**（其余 400 个逐字段相同） |
| `v0.1.1` vs `v0.1.2` 不同的字段 | **4 个**（其余 399 个逐字段相同） |

把那两列差异合并起来是 **4 项**（`v0.1.0` vs `v0.1.1` 只差其中 3 项，`core.catalog.sha256` 那格当时未变）：

| 字段 | `v0.1.0` | `v0.1.1` | `v0.1.2` |
| --- | --- | --- | --- |
| `core.engine.version` | `0.1.0` | `0.1.1` | `0.1.2` |
| `core.kit.version` | `0.1.0` | `0.1.1` | `0.1.2` |
| `core.catalog.sha256` | `8fa4a87d…` | `8fa4a87d…`（未变） | `e1777d52…`（加了 attribution 域） |
| `core_sha256` | `a011040b448c0a1193114e07245e6f7c2299c82ac091f669ef0423e99df4c6cf` | `dc71890590f975b3af4a2a270fd01d808f3a396386aeaf93d98cd5b8b46369a3` | `224e27656078efab4e67b2b42bba8620524731dc1c41d37d897f53bff1d15482` |

前几个是输入（被哈希的对象里写着版本、写着目录哈希），最后一格是前几个的后果。
判定项、依据、`PASS`/`FAIL`/`NOT_VERIFIED` 的分布、`boundary` 的边界声明——一个字都没动。

## 自己复算一遍

`v0.1.0`（`c64241e808f46b69632b0ffff2cd571fb69cdda5`）：

```bash
git clone --branch v0.1.0 --depth 1 https://github.com/YIMENGLAOSHI/conformance-kit /tmp/kit-010
cd /tmp/kit-010
python -m conformance.run --kit midi-musicxml \
  --input kits/midi-musicxml/samples/minimal_ok.musicxml --receipt /tmp/m010.json
# 期望 core_sha256 = a011040b448c0a1193114e07245e6f7c2299c82ac091f669ef0423e99df4c6cf
```

`v0.1.1`（`81b3bde31fdb15781e852ecc2059f32a52514976`）：

```bash
git clone --branch v0.1.1 --depth 1 https://github.com/YIMENGLAOSHI/conformance-kit /tmp/kit-011
cd /tmp/kit-011
python -m conformance.run --kit midi-musicxml \
  --input kits/midi-musicxml/samples/minimal_ok.musicxml --receipt /tmp/m011.json
# 期望 core_sha256 = dc71890590f975b3af4a2a270fd01d808f3a396386aeaf93d98cd5b8b46369a3
```

`v0.1.2`（`855afbcd46993e4988282333dfa082a2193d6afb`）：

```bash
git clone --branch v0.1.2 --depth 1 https://github.com/YIMENGLAOSHI/conformance-kit /tmp/kit-012
cd /tmp/kit-012
python -m conformance.run --kit midi-musicxml \
  --input kits/midi-musicxml/samples/minimal_ok.musicxml --receipt /tmp/m012.json
# 期望 core_sha256 = 224e27656078efab4e67b2b42bba8620524731dc1c41d37d897f53bff1d15482
```

三串都算得出来，就说明"三串都是真的"这句话不是替自己解释，是可验证的。

### 这三条命令真跑过一次（2026-12-28）

不是"照文档推一遍"，是按上面三条命令各克隆一个浅检出、各跑一次 `conformance.run`，三个结果与表里逐字相同：
`a011040b…`（`v0.1.0`）、`dc718905…`（`v0.1.1`）、`224e2765…`（`v0.1.2`）。

顺带把"规范目录本身被哈希"这件事也核到了字节：`standards/catalog.yaml` 在 `v0.1.0` 与 `v0.1.1` 上都是
59215 字节、sha256 `8fa4a87d…`，在 `v0.1.2` 上是 62290 字节、sha256
`e1777d52b3d7dbc7d488dce5b982b4349b91018d37f5c99f38d5fbed0747e712`——与两份回执里的
`core.catalog.sha256` 一致。

这一步与 `citations.json` 核的不是同一件事，两者都要有：`citations` 核的是"仓里存的那个值，
在那个提交上真实成立"（取字节比对，不跑工具）；这里核的是"那个提交的工具，确实会算出这个值"。
前者能证明记录没编，后者能证明记录不是"手写了一个自己都不信的数"。

## 怎么选

| 你要的 | 钉什么 | 代价 |
| --- | --- | --- |
| 哈希长期不变、回执能和几个月前的对上 | `v0.1.0` 的 `c64241e808f46b69632b0ffff2cd571fb69cdda5` | 拿不到引用登记、扫描闸门、跨仓核验、锁与 pin 校验这些后续能力 |
| 引用可核、跨仓核验进 CI，但锁的生成与 pin 校验还是旧的 | `v0.1.1` 的 `81b3bde31fdb15781e852ecc2059f32a52514976` | 没有 `init_lock`（这个版本的 `tools/` 里没有它，生成锁得借新版工具 + `--kit-root`），`--check-pin` 仍只判一半 |
| 当前能力（`--check-pin` 判三条、`init_lock` 脏树拒写、`init_lock --kit-root`、pin 不许乱写） | `v0.1.2` 的 `855afbcd46993e4988282333dfa082a2193d6afb` | 你的回执 core 会与 0.1.0/0.1.1 的对不上，因为版本字段与规范目录都变了 |

**钉 40 位 sha，不要只写标签名。** 标签会移动：`v0.1.0` 就因为 Windows 作业红过而重指过一次
（`442598d` → `c64241e`），过程写在那次的 release 正文里。

不过"标签会移动"这句话本身也被守着了：`releases.json` 登记每个已发布标签**应当**指向哪个提交，
CI 里的"标签指向校验"作业每次问一次远端——远端没有该标签、剥出来的提交不是登记值、
或者标签被换成了轻量形态（`refs/tags/<tag>^{}` 会取不到东西），三种都红。
移动标签不算错，移动了却不同步这里才算错：那意味着所有写着旧 sha 的地方都已经过期。

第四件也核：登记里还写着"哪几篇文档把这个标签和这串 sha 写在一起"，工具做**双向**核对——
登记了的篇篇正文里得真有这串 40 位 sha（只提标签名不算，名字不会因为移动而变），
反过来正文里写着这串 sha 的篇篇都得登记。这条是补上去的：字段原来只被要求"非空"，
于是 `CHANGELOG.md` 三条标签都把 sha 写在一起、一篇也没登记，而所有闸门都是绿的。

`--check-pin` 把上面这些**当场判掉**，判三条（三种不同的错，不合并成一句）：

- `pin.commit` 必须是 **40 位完整 sha**。写短 sha 时，"比字符串"会得到"两个一模一样的串不相等"
  这种没法照着排查的话；写标签名则等于没钉（标签会移动）。
- 那个提交必须**还在**你的 kit 检出里。force-push 之后"钉版"就是一句空话——这时报的应该是
  "这个提交不存在"，而不是"你 clone 错了提交"。
- 锁里写的 `version` 必须等于**钉住那份代码**的版本号。版本参与 core 哈希，对不上就是锁写错了。

## 这条主张本身也被机器核

`citations.json` 里有一条 `kit-versions-differ-only-in-version`，
三个产物是**同一个路径、三个提交**、三串哈希：

```json
{"kind": "receipt_core", "path": "kits/midi-musicxml/expected/minimal_ok.musicxml.receipt.json",
 "core_sha256": "a011040b…", "commit": "c64241e…"},
{"kind": "receipt_core", "path": "kits/midi-musicxml/expected/minimal_ok.musicxml.receipt.json",
 "core_sha256": "dc718905…", "commit": "81b3bde…"},
{"kind": "receipt_core", "path": "kits/midi-musicxml/expected/minimal_ok.musicxml.receipt.json",
 "core_sha256": "224e2765…", "commit": "855afbc…"}
```

`tools/verify_citations.py` 会分别到这三个提交里取字节重算。任一侧对不上，CI 的 `citations` 作业就红；
哪天有人为了"让几处一致"把其中一个值改掉，也会红。

在这个文件里，0.1.0 与 0.1.1 的串（现在都已退役）是**故意留着**的：它的主题就是"几个版本差在哪"。
本仓的残留检查会抓"已作废的 core 还留在仓里"，这些位置因此登记在
[`retired-allow.json`](../retired-allow.json) 并写清理由——豁免要留痕，不是让检查变绿。
"哪些值在哪个版本作废"由 [`retired.json`](../retired.json) 登记，从发布标签算出（当前 3 个标签、26 条退役）。
每加一个版本，这个文件里的"旧串+新串"就多一列：**别为了整齐把旧值删掉**——删了它，"版本差在哪"
这句话就没人能复算了。

为了让"一条引用里的产物可以来自不同提交"成立，校验收了产物级 `commit` 字段（覆盖条目级
`cited_commit`）；两者都不写则直接判 `FAIL`——无从核对的事不许默默跳过。
