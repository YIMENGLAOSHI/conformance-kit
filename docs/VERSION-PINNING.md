# 版本与钉法：同一个样例，两串哈希，都真

先说结论：

- **同一份样例、同一台机器、同一份工具代码**，在 `v0.1.0` 与 `v0.1.1` 上算出来的 `core_sha256` 不同。
- 不同**只因为它把版本号算进了哈希**（`core.engine.version`），不是数据变了、不是结果变了。
- 所以两串哈希**都是真的**，各自属于一个版本。哪一串对，取决于你钉了哪个提交。

如果你只想知道"我该钉哪个"，跳到 [怎么选](#怎么选)。

## 实测：差三个字段，其余逐字段相同

以最轻的 MIDI 示例 `kits/midi-musicxml/samples/minimal_ok.musicxml` 为例，
把两个提交里的期望回执取出来逐字段对比（`git cat-file` 取字节，不跑工具）：

| 项 | 值 |
| --- | --- |
| 两份文件字节数 | `24632` / `24632` |
| 扁平化后字段数 | `40` / `40` |
| 不同的字段 | **3 个** |
| 其余 37 个字段 | 逐字段相同 |

那 3 个字段是：

| 字段 | `v0.1.0` | `v0.1.1` |
| --- | --- | --- |
| `core.engine.version` | `0.1.0` | `0.1.1` |
| `core.kit.version` | `0.1.0` | `0.1.1` |
| `core_sha256` | `a011040b448c0a1193114e07245e6f7c2299c82ac091f669ef0423e99df4c6cf` | `dc71890590f975b3af4a2a270fd01d808f3a396386aeaf93d98cd5b8b46369a3` |

前两个是输入（被哈希的对象里写着版本），第三个是前两个的后果。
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

两串都算得出来，就说明"两串都是真的"这句话不是替自己解释，是可验证的。

## 怎么选

| 你要的 | 钉什么 | 代价 |
| --- | --- | --- |
| 哈希长期不变、回执能和几个月前的对上 | `v0.1.0` 的 `c64241e808f46b69632b0ffff2cd571fb69cdda5` | 拿不到引用登记、扫描闸门、跨仓核验这些 0.1.1 才有的能力 |
| 当前能力（引用可核、未登记即报错、跨仓核验进 CI） | `v0.1.1` 的 `81b3bde31fdb15781e852ecc2059f32a52514976` | 你的回执 core 会与 0.1.0 的对不上，因为版本字段变了 |

**钉 40 位 sha，不要只写标签名。** 标签会移动：`v0.1.0` 就因为 Windows 作业红过而重指过一次
（`442598d` → `c64241e`），过程写在那次的 release 正文里。

不过"标签会移动"这句话本身也被守着了：`releases.json` 登记每个已发布标签**应当**指向哪个提交，
CI 里的"标签指向校验"作业每次问一次远端——远端没有该标签、剥出来的提交不是登记值、
或者标签被换成了轻量形态（`refs/tags/<tag>^{}` 会取不到东西），三种都红。
移动标签不算错，移动了却不同步这里才算错：那意味着所有写着旧 sha 的地方都已经过期。

`--check-pin` 把上面这些**当场判掉**，判三条（三种不同的错，不合并成一句）：

- `pin.commit` 必须是 **40 位完整 sha**。写短 sha 时，"比字符串"会得到"两个一模一样的串不相等"
  这种没法照着排查的话；写标签名则等于没钉（标签会移动）。
- 那个提交必须**还在**你的 kit 检出里。force-push 之后"钉版"就是一句空话——这时报的应该是
  "这个提交不存在"，而不是"你 clone 错了提交"。
- 锁里写的 `version` 必须等于**钉住那份代码**的版本号。版本参与 core 哈希，对不上就是锁写错了。

## 这条主张本身也被机器核

`citations.json` 里有一条 `kit-two-versions-differ-only-in-version`，
两个产物是**同一个路径、两个提交**、两串哈希：

```json
{"kind": "receipt_core", "path": "kits/midi-musicxml/expected/minimal_ok.musicxml.receipt.json",
 "core_sha256": "a011040b…", "commit": "c64241e…"},
{"kind": "receipt_core", "path": "kits/midi-musicxml/expected/minimal_ok.musicxml.receipt.json",
 "core_sha256": "dc718905…", "commit": "81b3bde…"}
```

`tools/verify_citations.py` 会分别到这两个提交里取字节重算。任一侧对不上，CI 的 `citations` 作业就红；
哪天有人为了"让两处一致"把其中一个值改掉，也会红。

在这个文件里，0.1.0 的那串值是**故意留着**的：它的主题就是"两个版本差在哪"。
本仓的残留检查会抓"已作废的 core 还留在仓里"，这四处因此登记在
[`retired-allow.json`](../retired-allow.json) 并写清理由——豁免要留痕，不是让检查变绿。
"哪些值在哪个版本作废"由 [`retired.json`](../retired.json) 登记，从发布标签算出。

为了让"一条引用里的产物可以来自不同提交"成立，校验收了产物级 `commit` 字段（覆盖条目级
`cited_commit`）；两者都不写则直接判 `FAIL`——无从核对的事不许默默跳过。
