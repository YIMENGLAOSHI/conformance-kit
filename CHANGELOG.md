## [Unreleased] — deed-quota kit（归属域，自布规范）

### Added

- `conformance/kits/deed_quota.py` + `kits/deed-quota/`：宣告卡片三条款（DQ-GROUND-FIELD / DQ-GROUND-LOSSLESS / DQ-R4-PROHIBITION）与四张合成判例；规范来源 evidence-schema docs/41（自布，proposal 在册）。
- `standards/catalog.yaml` 新增域 `attribution`（含人工条款 DQ-THRESHOLD-GOV）；prereg §4.4 预注册判定表；STANDARDS-MAP §3.5。

# CHANGELOG

本文件记录**本仓库**的变更；标准版本与来源的变更记录在 [`standards/CHANGELOG.md`](standards/CHANGELOG.md)。

## 0.1.2 — 2026-12-28

把 0.1.1 之后三轮（`--check-pin` 判三条、`init_lock` 脏树拒写、`init_lock --kit-root` 与
pin 不许乱写）固化成一个可钉住的版本。代价与上一版相同：`core.engine.version` 参与哈希，
版本一动 **17 份期望回执的 `core_sha256` 全变**（0.1.1 时是 13 份，这次多了 `deed-quota`
kit 的 4 份）。要哈希长期不变就继续钉 `v0.1.0` 的 `c64241e` 或 `v0.1.1` 的 `81b3bde`——
这不是破坏性变更，是"版本本身进哈希"的设计。

本版还**包含了 `deed-quota` kit（归属域）**：它由另一条工作线并入 main，`KIT_VERSION`
仍写 `0.1.0`（那是它自己的版本，我没有替那条线动它）。打 `v0.1.2` 等于把它一起发布出去了，
这一点在 release 正文里也写明。

- **`init_lock` 加了 `--kit-root`：因为"用你钉的那份检出自己的 `init_lock`"对任何发布版本都跑不起来。**
  端到端把消费方模板真跑一遍（不是读文档，是真命令），第一步就死在
  `python deps/conformance-kit/tools/init_lock.py` → `[Errno 2] No such file or directory`。
  查下去是两个发布版本里都没有这个脚本：`v0.1.0` 的 `tools/` 只有 3 个（`build_tables` /
  `extract_ifc_schema` / `verify_samples`），`v0.1.1` 有 4 个（多一个 `verify_citations`）——
  生成锁、核锁、查旧值这几件工具全在 `v0.1.1` 之后才加（`v0.1.2` 起才有）。这与第二十三轮 `v0.1.0` 里没有
  `verify_lock.py` 是同一件事的另一半：那时只修了"核"的一侧（工具取 main），"生成"的一侧留着洞。
  现在 `--kit-root <检出>` 决定**用哪份代码算 core**，工具可以取 main，pin 自动等于那份检出的
  HEAD 与版本；`conformance` 的导入改成懒导入（模块级导入会把本仓的包塞进 `sys.modules`，
  之后换不掉——`verify_lock` 的头注释记过同一个坑），`--kit-root` 与模块级路径不同时带
  `PYTHONPATH` 重跑自己。测试 +1：克隆一份、把版本号改成 0.1.2 并提交，跑出来的
  `pin.version` 与回执 `core.engine.version` 必须跟着换、`kit.version` 不许跟着换。
- **`--pin-commit` 不许写成别的提交。** 之前显式给的 sha 会被原样写进锁，于是 core 来自 A、
  pin 写 B：锁里有一句假话，而它要等到下游 `--check-pin` 才红，红在别人仓里，查不出是写锁这一步
  错的。现在与 `--kit-root` 的 HEAD 不符就拒绝（退出码 2），并给出正路：
  `git worktree add <目录> <sha>` 再用 `--kit-root` 指过去。`--pin-version` 同理（版本号进 core 哈希）。
  测试 +2。顺带被 `tests/test_console_utf8.py` 拿住一次：新加的 `--kit-root` 帮助文本是中文，
  而懒导入让"模块级导入 conformance 顺带兜住编码"这条旧依赖断了，cp1252 控制台下 `--help` 直接
  `charmap_encode` 崩——抄了十行 `_harden_console()` 放在 argparse 之前，并在注释里写明为什么
  不能 `from conformance.console import ...`（那会把懒导入毁掉）。第五次同根因，这次是自己新开的洞。
- **`init_lock` 不再从脏树生成锁。** `pin.commit` 的语义是"这串哈希是从这个提交算出来的"；
  工作树脏的时候，core 来自"HEAD + 未提交改动"，锁却把 pin 写成 HEAD。后果不是当场红，是**几天后**
  在干净检出上 `--rerun` 对不上，而报出来的是"输入或 kit 版本变了——要么更新锁，要么查清是谁动了输入"：
  **方向指错了**，人会去翻输入，翻很久才发现是生成锁那天没提交。现在 `conformance/`、`kits/`、
  `tools/` 下有未提交改动（含未跟踪的新模块）就直接拒绝、退出码 2，逐条点名改动并给出两条出路
  （先提交 / `git worktree add` 开干净检出）；改 README、CHANGELOG、tests 不拦——它们不影响哈希。
  实物负对照：拿本仓现状（工作树里正改着 `tools/init_lock.py`）跑一次 → rc=2，点名
  `tools/init_lock.py`，锁文件一个都没生成。测试 +2（脏树拒写 / 只算代码目录：文档不算、
  未跟踪也算）。用例里的 `_dirty_code_paths` 桩只给"锁写成什么样"那批用例用，验这个函数本身时
  另加载一份未打桩的模块——否则就是自己验自己。
- **`--check-pin` 现在真的判三件事，而且判得能看懂。** 用一份锁把三种不老实的情形挨个试了一遍：
  1. 正确提交写成 **12 位短 sha** → 原来判 FAIL，但消息是"当前 kit 检出 `71de742b75c3`，锁里钉
     `71de742b75c3`"——两个一模一样的串被判"不相等"，这种话没人能照着排查；写**标签名**（`v0.1.1`）
     同样只是"字符串不等"，看不出真正的问题。现在先判形状：`pin.commit` 必须是 40 位完整 sha，
     并说清"标签会被移动、短 sha 证明不了就是它"。
  2. **40 位但那个提交已经不存在**（force-push / 删分支 / 写错一位）→ 原来报"当前 kit 检出 A，
     锁里钉 B"，读起来像"你 clone 错了提交"，真相是"那个提交没了"。现在先问这个提交在不在，
     不在就直说，并提示浅克隆可能是没 fetch 到。
  3. **锁里的 `version` 与钉住的代码对不上 → 原来是提示、退出码 0**（`--strict` 也绿）。版本号进
     core 哈希、又是锁自己写下的断言，对不上就是锁写错了；现在 `--check-pin` 下判 FAIL。
     不加 `--check-pin` 时仍只提示、退出码不变（那时工具并没被要求判 pin）。
  实测（真检出当 `--kit-root`）：不存在 → rc=1 且点名"不存在"；短 sha / 标签 → rc=1 且说"要 40 位"；
  正确全 sha → rc=0；版本 9.9.9 → rc=1；无 `pin` 块 → rc=1。**消费方不受影响**：按 `drug-line`
  CI 的真实做法本地复现（clone kit → checkout `c64241e` → 用当前工具 `--kit-root` 跑
  `--rerun --strict --check-pin`），仍是 `entries=4 pass=4 fail=0 rc=0`。测试 +4（短 sha、标签名、
  提交不存在、版本不符），并把两条旧用例补上"可达性"的桩——它们测的是"跑错提交"，不是"提交没了"。
- **`tests/test_hash_coverage.py`：`--scan` 射程之外的非 md 哈希，得有人认领。** `--scan` 只扫 `*.md`，
  这是对的（md 里是人手写下的断言；`kits/*/expected/` 的回执是生成的，该靠重算比对，不该靠扫描）。
  但盲区没人管：实测仓里有 **22 个非 md 文件、61 处 64 位哈希**既不在射程里，也没有任何东西在问
  "这串谁核"。于是新加一个带哈希的 json（一份新锁、一份新报表）会静默滑过去。
  新测试枚举所有带哈希的文件，`*.md` 归扫描，其余每个必须命中**具体路径**的归属表（不是 `reports/*`
  这种目录通配——通配会把新文件自动认领，盲区原样保留）；另判**孤儿回执**（`expected/X.receipt.json`
  没有 `samples/X`，而 `verify_samples` 是枚举样例的，孤儿回执永远轮不到它）。归属表里已不再命中
  任何文件的条目也会红，免得规则替空气说话。测试 7 条；实物负对照：往 `reports/` 塞一个带哈希的
  json → 立刻红并点名，删掉即绿。
- **`verify_stale.py`：豁免表里"已不再命中"的条目不再被悄悄放过。** 上一版把这段检查藏在
  `if suppressed and not args.quiet` 里，于是有两个洞：一是**整张表全失效时一声不响**
  （正因为没有豁免发生，主提示不打印，检查也跟着不执行）；二是即使打印了也只是"提示 N 条可以删掉"，
  退出码仍是 0。后果是豁免慢慢变成**永久占位**——值早被改成新值了、文件早删了，条目还留着，
  下一次真需要豁免的东西混在死条目里，没人看得出哪条还算数。现在：失效条目始终检查并逐条打印
  `[stale] 失效豁免：<path> 里登记的 <hash前12>… 已不再命中（理由：…）`（把它自己写的
  `why` 带出来，好判断是"该删"还是"该改准"）；`--strict` 下判红（退出码 1，语义是"这张表已经
  和仓里的现实脱钩"，与 `NOT_VERIFIED` 的 3 区分），非 `--strict` 仍只提示、退出码不变。
  判断放在汇总行 `[stale] retired=N hits=M` **之后**，日志先看到数字再看到为什么红。
  本仓当前 2 条豁免都仍命中（4 行），CI 那步 `--allow retired-allow.json --strict` 不受影响。测试 +2。

- **`tools/verify_stale.py` 改成沿锁文件自己的提交历史取"上一版"，并在浅克隆下报 `NOT_VERIFIED`。**
  原来只取 `git show HEAD:<锁>`，于是有个洞：**升级一提交它就瞎了**——HEAD 的锁成了新锁，
  "被换掉的值"再也无从知道，而那之后才是文档被反复阅读的时间。实测（`drug-line` 锁改 0.1.1
  并提交、回执与文档故意不动）：旧写法报"没有 core 被换掉"（假绿），现在 `retired=3 hits=9`，
  点名三份回执的 `core_sha256` 行加两份文档的六行。另加浅克隆检测：`fetch-depth: 1` 下只有一条
  提交，说"每一版都相同"是假话，此时报 `NOT_VERIFIED`（`--strict` 会让构建失败）。测试 +1。
- **`retired.json` + `tools/build_retired.py`**：把"哪些 core 在哪个版本作废"从发布标签算出来
  （不是手写），于是残留检查在**提交之后任何时刻**都做得了，而且比"回看一版"看得更远。
  `--check` 重新生成并逐字节比对，标签或样例变了没重算就红；标签取不到（浅克隆）报 `NOT_VERIFIED`。
  当前登记 13 条（0.1.0 → 0.1.1 换掉的全部样例值）。测试 3 条。
  它只包含 **kit 自己样例**的 core——消费方的 core 由消费方输入决定，kit 不可能知道，
  所以消费方用"看自己的历史"那条路，不用这张表。
- **`verify_stale.py` 新增 `--retired` / `--pin-version` / `--allow`**：按登记表核、按钉的版本过滤
  （钉 0.1.0 的人不该被 0.1.1 才作废的值判红，两个方向都有测试）、以及给"故意保留旧值"的位置
  留豁免。豁免必须写 `why`，工具每次打印豁免了几处并提示失效条目——它用来留痕，不是用来变绿。
- **`retired-allow.json`**：本仓自己的 4 处豁免（`citations.json` 2 行、`docs/VERSION-PINNING.md` 2 行），
  理由都是"这条断言/这张对照表本来就要求同时写出两个版本的值"。
- CI 接入：`test` 与 `windows` 作业改 `fetch-depth: 0` + `fetch-tags`；新增"退役登记表与标签一致"
  （Windows 上逐字节比，顺带证明它没被换成 CRLF）与"本仓文档的残留检查"；模板锁那步加 `--strict`
  并**把扫描范围限在模板目录**（`--root examples/consumer-template`）——这份锁只对模板里的东西负责，
  拿它去扫 kit 文档会把"已发布版本的正常引用"报成残留。相应地 git 路径改按**仓库根**解析
  （`git show <rev>:<path>` 只认根相对路径；`--root` 指子目录时按子目录相对路径去取会误判成"没有历史"）。
  `cross-repo.yml` 核 `drug-line` 那步也加 `--strict`（并注明它依赖完整克隆）。测试 6 条 + 1 条浅克隆。
- **中文输出在非 UTF-8 控制台下崩掉（第四次撞同一处根因）**：`build_retired.py` 打出
  `（` 时在 `windows-latest` 上 `charmap_encode` 直接崩，于是"登记表一致"被误判成失败。
  改用共享的 `conformance.console.harden_streams()`。顺带发现 `tools/verify_releases.py`
  **一直有同一个缺陷**，只是从没在 Windows 上跑过——一并修（`verify_lock.py` 也有，但它不能
  这么修，见下条）。
  新增 `tests/test_console_utf8.py`：把 `PYTHONIOENCODING` 设成 cp1252 跑 8 个工具的 `--help`
  加一次真跑，**在 Linux 上就能复现同一条编码路径**，不必等 Windows runner 才发现。
  测试 9 条。
- **`verify_lock.py --kit-root` 换不掉代码（静默用错版本重算）**：它原来在模块级
  `from conformance.console import ...`，而 `--kit-root` 要等 `main()` 解析完参数才知道指向哪份代码；
  那一刻之前 `sys.modules` 里已经有本文件所在仓的 `conformance`，之后再往 `sys.path` 插也没用。
  于是"用钉住的版本重算"变成"用手边的版本重算"，两个方向都实测过：跨版本时三份回执全判红
  （**假红，冤枉消费方**），同版本时连版本提示都不出现（**假绿，门禁白装**）。
  改为模块导入时不加载任何 `conformance`（编码兜底换成文件内自带的小函数）。
  `tests/test_kit_root_isolation.py` 3 条：导入后 `sys.modules` 不许有 `conformance`、
  `--kit-root` 指到改过版本号的副本时必须报出那份副本的版本、钉的旧版里没有本工具时要能用调用方的工具跑通。
- **消费方模板 `examples/consumer-template/conformance.yml` 重写**：原来从**钉住的检出**里取
  `tools/verify_lock.py`——而 `v0.1.0`（`c64241e`）里根本没有这个文件，钉旧版的仓照抄会直接
  `No such file`。现在两份检出：代码按 `pin.commit`（当 `--kit-root`，重算必须用它），
  工具取当前 main（检查器要比被检查的东西新）；核法加 `--check-pin`，并补一步
  `verify_stale`（升级后文档里还抄着旧 core）。`docs/INTEGRATE.md` 新增 §3.8 写清为什么。
- **`tests/test_consumer_template_yml.py`：模板不许烂（7 条）**。模板是给别人照抄的，它烂掉时
  本仓自己一定全绿——上一轮那个缺陷就是这么进来的（所有测试直接调工具，没有一条走 YAML 里那几行）。
  现在按文本层解析模板里的命令行，逐条核：每个 `--flag` 都在导出工具自己的 `--help` 里存在；
  核锁那步必须有 `--kit-root` / `--rerun` / `--strict` / `--check-pin`，且**不许**从钉住的检出里取工具；
  `verify_stale` 那步必须有 `--lock` 且 YAML 里有 `fetch-depth: 0`；仓库地址只写一处（`env.KIT_REPO`）。
  负对照实测：把上一版模板喂进这 7 条，4 条变红，正好罩住那两处根因。
- **`tests/test_docs_commands.py`：文档里的命令也得跑得起来（6 条）**。README / INTEGRATE /
  RECEIPT / 各 kits 说明里共 39 条 `python ... tools/xxx.py --flag`，过去没有任何机器检查：
  参数改名、工具挪位置、`--pin-version 0.1.1` 这种**写死在正文里的版本号**过期，都只会静默失效。
  现在把文档当数据解析：工具必须存在、每个参数必须在该工具 `--help` 里、写死的版本号必须等于
  `conformance.__version__`、`--retired` / `--allow` 指向的本仓文件必须真在。检查器是纯函数
  `check_text()`，另配 5 条合成样本的负对照（未知参数 / 不存在的工具 / 版本号漂移 / 产物缺失 /
  占位符不得误判）。实测扫到 39 条命令、2 处版本号，当前全部站得住。
- **`docs/VERSION-PINNING.md`**：把"同一个样例在 `0.1.0` 与 `0.1.1` 上得到两串 `core_sha256`"
  这件事正面写清。实测两份回执扁平化后 40 个字段里只有 3 个不同（`core.engine.version`、
  `core.kit.version`、`core_sha256`），两串哈希各自在自己的提交里都算得出来，并给出两段可抄的复算命令。
- **引用登记支持"一条引用、多个提交"**：`artifacts[]` 可自带 `commit` 覆盖条目级 `cited_commit`，
  这样同一路径的两个版本值能同时登记、同时被核；两者都不写则判 `FAIL`，不许默默跳过。
  新增登记 `kit-two-versions-differ-only-in-version`（2 个产物、2 个提交），登记表 9 → 10 条。
- 测试补 2 条：产物级 `commit` 生效、以及"哪都没有提交"必须红。
- **`releases.json` + `tools/verify_releases.py`**：登记每个已发布标签应当指向的提交，
  CI 新增"标签指向校验"作业，问远端核三件事——标签在、剥出来的提交等于登记值、形态是附注而非轻量。
  此前"tag 会移动所以要钉 sha"这句话没有任何设备在守：标签移动后文档静默过期，测试仍全绿。
  标签移动本身不算错，移动了却不同步登记才算错。测试 8 条（移动、轻量、远端缺失、重打、
  取不到远端报 `NOT_VERIFIED`、离线无标签报 `NOT_VERIFIED`、登记表格式）。
- **消费方钉版模板** `examples/consumer-template/`（锁文件 + 可拷的 workflow + README）
  与 `tools/verify_lock.py`：核"回执自洽 + 与锁一致"，`--rerun` 再直接重跑一遍比哈希。
  本仓 CI 每次拿模板自验，避免"教人抄的东西自己烂掉"。`INTEGRATE.md` 新增 §3.5 说明
  它与 §3 `git diff` 的分工：后者守"回执没被换掉"，前者守"换了版本/换了输入也不自知"。
- **`tools/init_lock.py`**：一条命令生成/更新锁，不再手抄 64 位哈希。硬规矩四条：
  `input` 必须相对路径（绝对路径泄露机器布局且换机跑不了）；输入变了没给 `--force` 就**拒绝写入**，
  只把"旧值 → 新值"摆出来；值没变不重写文件；一次只跑一个 kit 时其他条目不被抹掉。
  `pin` 默认取当前检出 HEAD 与 `conformance.__version__`。测试 8 条；模板 README 第二步改为这条命令。
- `verify_releases.py`：`git ls-remote` 加重试三次（实测有单次超时）。一次网络抖动不该被记成
  "标签对不上"，但重试完仍取不到就仍然是 `NOT_VERIFIED`——重试只减少假红，不放宽判据。
- **第一个真实消费方接入**：`drug-line` 仓根新增 `conformance.lock.json`（钉 `c64241e` / v0.1.0，
  三条 GxP 卡片的输入/回执/core 由 `init_lock.py` 生成，不是手抄）。它的 CI **没有改**——
  消费方 CI 只 checkout 自己，拿不到核验器；核这份锁的是本仓 `cross-repo.yml` 的新步骤：
  按锁里钉的提交建 worktree、用那份代码重跑、并核"跑的确实是钉的提交"。实测 `entries=4 pass=4`；
  把一张卡片加一个空格即 `fail=1 exit=1`。
- `verify_lock.py` 新增两项：**`--check-pin`**（核"跑着的代码提交号 == 锁里的 pin"，`--rerun`
  单独挡不住"CI 检错提交但行为相同"）与 **`--kit-root`**（用哪份 kit 代码重算；换代码在子进程里
  做，避免同一进程里把 `conformance` 模块换成另一个仓库的）。测试 +4 条。
- `init_lock.py` 新增 **`--receipt-pattern`**（消费方回执命名各异，如 `{stem}.receipt.json`），
  并修掉一个会弄脏工作树的行为：回执改为先落临时文件、`core` 未变就不覆盖已提交的回执——
  被 `--force` 拒绝时连回执都不动。测试 +2 条。
- **`docs/INTEGRATE.md` §3.6 升级演练**：拿 `drug-line` 在沙盒副本里真做了一遍 0.1.0 → 0.1.1，
  四步结果全部实测（只改 `pin` 被拒、`--force` 后 4/4 通过、本仓门禁 OK、只改锁忘了回执则三份全红），
  并列出会一起变的 13 处与"谁会发现你漏了"。此前升级路径只有一句"锁必须一起改"，
  没人知道具体会红在哪、要不要一次提交完。
- **`tools/verify_stale.py`（§3.7）**：升级之后最容易漏的那一处——文档里抄着的旧 core。
  `verify_citations --scan` 只要求"这串值被登记过"，不要求"它还是当前真值"，因此升级完
  锁和回执都对、文档还写着旧值，闸门全绿。本工具拿上一版锁（默认 `git show HEAD:<锁>`）
  里被换掉的 core 全仓搜，逐条报 `文件:行号`。同一场演练实测 `retired=3 hits=6`
  （正是 `GXP-DATA-INTEGRITY.md:128-130`、`REPRODUCE.md:26-28`），改完 `hits=0`。
  无上一版时报 `NOT_VERIFIED`（不是 PASS）；测试 6 条。已接入 `ci.yml`（核模板锁）
  与 `cross-repo.yml`（核 `drug-line`）。

## 0.1.1 — 2026-12-26

**先说影响面：`core.engine.version` 参与哈希，`0.1.0` → `0.1.1` 会让全部 13 份期望回执的
`core_sha256` 变掉。** 要哈希长期不变，请继续钉 `v0.1.0` 的
`c64241e808f46b69632b0ffff2cd571fb69cdda5`。这不是破坏性变更（回执 schema 没动、退出码没动、
判定逻辑没动），而是"版本号本身是被哈希的内容"这一设计的必然结果。

`0.1.1` 把 `0.1.0` 之后三轮做的东西固化成可钉住的版本：

### 新增：跨仓引用校验

- `citations.json`：登记"谁钉了谁、那串哈希该等于什么"。首批三条——drug-line 钉 kit v0.1.0
  （核该提交里的 `standards/catalog.yaml` 与 MIDI 期望回执）、drug-line 复算样张表格与其回执一致、
  接入说明里的示例哈希为真。
- `tools/verify_citations.py`：只用 `git cat-file` 取被引用提交的字节，重算 `sha256` /
  回执 `core_sha256` 并比对；**不联网**。引用方或被引用方没有本地检出时报 `NOT_VERIFIED`，
  不降级成通过。`--strict` 把 `NOT_VERIFIED` 变成退出码 3，`--self-test` 篡改一条登记的哈希
  验证它确实会变红（否则这个工具就是"永远绿"的摆设）。
- CI 新增 `citations` 作业（`fetch-depth: 0`，要取出旧提交里的字节）。

### 新增：扫描未登记的引用（2026-12-26）

登记表靠人维护，于是漏一半——**没登记的引用没人看**。补这一半：

- `--scan`：扫 `*.md` 里所有 64 位十六进制串，减去已登记值与 `external` 白名单，
  列出"写了却没人核"的；`--strict-scan` 让未登记变成退出码 3，CI 里当硬闸门用。
- `citations.json` 新增 `external` 段：只对仓内确实复算不了的外部输入开口（上游标准源文件、
  别处的 notebook 单元），每条写明理由；连是什么都还没弄清的标 `status: "UNRESOLVED"` 单列。
- 登记从 3 条扩到 8 条：新增 drug-line GXP 文档里的卡片字节哈希、TOE-SYLVA 对外回执包的
  9 串门回执哈希、TOE 几篇审计文档引用的 5 串、TOE 隔离记录的 1 串、本仓两个样本副本的 2 串。
- 扫出的真问题一并修掉：drug-line 那张表原来三个值与任何东西都对不上（详见该仓提交说明）。
- 三个 `UNRESOLVED` 的身份查清了，不是"投影三变体"，而是 drug-line 提交 `62f11f33` 里
  三份具名文件的字节哈希（答案一直写在样本的 `.meta.json` 里）；已改成正常登记，`UNRESOLVED` 归零。
- 浅克隆不再被当成"引用坏了"：被引用提交在本地取不到且仓库是浅克隆时，报 `NOT_VERIFIED`
  并给出 `git fetch origin <sha>`，只有非浅克隆里真缺这个提交才算 `FAIL`。
- 新增 `cross-repo.yml`（每周一 + 手动触发）：拉 `drug-line`、`TOE-SYLVA`，用 `--check --strict`
  把跨仓那几条真核一遍。本仓 CI 只 checkout 自己，那几条在那里只能是 `NOT_VERIFIED`。

### 文档

- `docs/RECEIPT-SCHEMAS.md`：两套回执语义的对照（定位、字段级结构、为什么不能互证、选型、
  共同踩过的 CRLF 坑、复算入口）。
- `docs/INTEGRATE.md`：§6「和别的回执怎么并存」，原 §6 边界顺延为 §7；§6 补扫描用法与
  `external` 白名单的边界。
- `UPSTREAM.md`：来源 URL 里的旧账号名 `yimeng2026` 改回 `YIMENGLAOSHI`（账号已改名）。

### 版本号

- `conformance/__init__.py` 与三个 kit 模块的 `KIT_VERSION`：`0.1.0` → `0.1.1`。
- 13 份 `kits/*/expected/*.receipt.json` 用 `tools/verify_samples.py --write` 重生成；
  `reports/` 五个表用 `tools/build_tables.py` 重生成。
- `docs/INTEGRATE.md`、`README.md` 的示例值跟着换（MIDI 最轻示例：
  `a011040b…` → `dc718905…`），并写明"这个值只在 `v0.1.1` 上成立"。

## 0.1.0 — 2026-12-15

首个版本。

### 预注册与目录（先于实现提交）

- `prereg/0001-conformance-kit.md`：预注册检查项清单、状态口径、条款核验三级、停止条件、证据分级上限。
- `standards/catalog.yaml`：3 个域、12 个标准、86 条条款（59 条可机器检查 + 27 条人工核查）。

### 实现

- 统一 CLI `python -m conformance.run --kit <domain> --input <path> --receipt <out.json>`；
  辅助模式 `--list-kits` / `--describe-kit` / `--verify-receipt`。
- 确定性回执：core 与 `core_sha256`（时间戳、路径、命令行在 core 之外）。
- 三个 kit：`ifc-iso19650`（13 个机器检查项）、`gxp-data-integrity`（30 个）、
  `midi-musicxml`（16 个，其中 4 个 SMF 项只输出观测值）。
- 零依赖：受限 YAML 解析器、STEP 解析器、失败信息模板渲染器全部基于标准库。

### 样例与复算

- 13 个样例（9 个合成夹具 + 2 个团队产物副本 + 1 个团队产物字段投影 + 1 个不支持模式夹具）。
- `tools/verify_samples.py`：两次运行逐字节一致 + 与期望回执逐字节比对 + 独立重算 `core_sha256`。
- `tools/build_tables.py`：生成 `reports/` 表体与未验证项清单。

### 跨平台确定性（发布前修复）

回执的两个哈希（`catalog.sha256`、`input.sha256`）都是字节哈希，此前有两个平台相关的漏口：

- **检出**：Windows 上 `core.autocrlf=true` 会把 `standards/catalog.yaml` 与文本样本转成 CRLF，
  `catalog.sha256` 从 `8fa4a87d…` 变为 `e079e21c…`，同一份提交在两个平台算出不同 `core_sha256`。
  新增 `.gitattributes`（`* text=auto eol=lf`）钉死检出；不改任何 blob 字节，故已提交回执全部继续有效。
- **写盘**：`receipt.dump_receipt()` 用默认文本模式，Windows 会把 `\n` 翻成 `\r\n`，回执字节与 Linux 不同。
  改为 `newline="\n"`；`tools/extract_ifc_schema.py` 同步修正。
- CI 新增 `windows-latest` 作业：断言工作树无 CRLF、回执无 `\r`、`verify_samples` 与 Linux 逐字节一致。
- **非 UTF-8 控制台**：`tools/build_tables.py --check` 在 Windows 打最后一行中文时抛
  `UnicodeEncodeError`，以 1 退出，把"表体一致"误判成"表体漂移"。
  新增 `conformance/console.py`（管道/重定向统一 UTF-8，交互终端降级为替换字符），
  在包导入时兜底，覆盖 CLI、`tools/` 与 `kits/*/check.py` 全部入口；
  `tests/test_console_encoding.py` 以 `PYTHONIOENCODING=cp1252` 固化此回归。
- `tests/test_no_secrets.py` 改按 UTF-8 读 git 提交信息（Windows 默认语言编码解不了中文，
  `proc.stdout` 会变 `None` 并在 `pattern.search` 处抛 `TypeError`）。

### 对外接入

- `docs/INTEGRATE.md`：钉版本（用 sha 不用 tag）、最轻的 MIDI 示例、要提交什么、
  退出码口径、跨平台坑、以及"`NOT_VERIFIED` 是设计输出不是失败"的用法约定。
- 首个 tag `v0.1.0` 与 GitHub release：此前版本号已写 0.1.0 但无任何 tag，
  外部无法钉住一个版本——本版补齐。



- ISO 19650-1/-2、ISO 10303-21、Standard MIDI Files 1.0 的条款级正文未取得，相关条目一律 `unverified`。
- MusicXML 只覆盖 XSD 的已列子集，不等于完整 XSD 校验。
- IFC 只支持 `FILE_SCHEMA` 为 `IFC4` 的文件，不声称覆盖 IFC4.3 / ISO 16739-1:2024。
