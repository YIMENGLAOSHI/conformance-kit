# kit `midi-musicxml`

音乐域符合性检查：**MusicXML 4.0 XSD 的已核子集（可判定）+ Standard MIDI Files 1.0 的结构观测（不判定）**。

> 本 kit 不构成认证。MusicXML 部分只覆盖下表列出的 XSD 子集，**不等于完整 XSD 校验**；
> SMF 部分的条款原文未取得，因此只输出观测值。

## 输入

| 扩展名 | 类型 | 说明 |
|---|---|---|
| `.musicxml` / `.xml` | MusicXML | 只支持 `score-partwise` / `score-timewise` 文档根；其他根元素只判 `music.root_element` |
| `.mid` / `.midi` | Standard MIDI File | 只做结构观测，全部 `NOT_VERIFIED` |
| `.mxl` | 压缩 MusicXML | `NOT_VERIFIED(unsupported)` |
| 其他 | — | `NOT_VERIFIED(unsupported)` |

可选旁挂文件 `<input>.meta.json`（`synthetic` / `source`）。

## MusicXML 检查项（12 个，条款全部 verified）

| check_id | 条款 | 说明 |
|---|---|---|
| `music.root_element` | `MXML-ROOT-ELEMENT` | 根元素为 `score-partwise` 或 `score-timewise` |
| `music.no_namespace` | `MXML-NO-NAMESPACE` | MusicXML 4.0 XSD 无命名空间，元素不得带命名空间 |
| `music.header_order` | `MXML-SCORE-HEADER-ORDER` | 头部顺序：`work?`、`movement-number?`、`movement-title?`、`identification?`、`defaults?`、`credit*`、`part-list` |
| `music.part_list` | `MXML-PART-LIST-REQUIRED` | 恰有一个 `part-list`、位于所有 `part`/`measure` 之前、至少一个 `score-part` |
| `music.score_part_name` | `MXML-SCORE-PART-NAME` | 每个 `score-part` 恰有一个 `part-name` |
| `music.part_measures` | `MXML-PART-REQUIRED` | partwise：≥1 个 `part`，每个 `part` ≥1 个 `measure`；timewise 反之 |
| `music.measure_number` | `MXML-MEASURE-NUMBER` | 每个 `measure` 有 `number` 属性 |
| `music.part_id` | `MXML-PART-ID` | 每个 `part` 与 `score-part` 都有 `id` |
| `music.part_id_reference` | `MXML-PART-ID-REFERENCE` | `part/@id`（IDREF）解析到唯一的 `score-part/@id`（ID） |
| `music.note_order` | `MXML-NOTE-ORDER` | `note` 子元素顺序与数量符合 XSD 内容模型 |
| `music.note_duration` | `MXML-NOTE-DURATION-REQUIRED` | 非 grace 音符恰有一个 `duration`；grace 音符不得有 |
| `music.duration_positive` | `MXML-DURATION-POSITIVE` | `duration` 与 `divisions` > 0 |

## SMF 观测项（4 个，条款全部 unverified）

| check_id | 条款 | 输出 |
|---|---|---|
| `music.smf_header` | `SMF-HEADER-CHUNK` | 头块长度、format、ntrks、division、块 id 列表 |
| `music.smf_tracks` | `SMF-TRACK-CHUNK` | 声明的 ntrks 与实际轨块数、每轨长度与事件数 |
| `music.smf_end_of_track` | `SMF-END-OF-TRACK` | 每轨是否以轨尾元事件结束、解析错误 |
| `music.smf_division` | `SMF-DIVISION` | division 值及其 SMPTE/ticks-per-quarter 解读 |

四个 SMF 检查项一律 `NOT_VERIFIED(reason=clause_unverified)`：RP-001 正文需加入 MIDI Association
才能下载，本环境取不到，因此**没有任何 SMF 条款原文被核对**；观测值不是判定。
人工核查条款 `SMF-M-SPEC-TEXT` 给出取得正文后的人工核对清单。

## 样例

| 样例 | 类型 | 预期 |
|---|---|---|
| `samples/minimal_ok.musicxml` | 合成夹具 | 12 PASS / 0 FAIL / 7 NOT_VERIFIED |
| `samples/violations.musicxml` | 合成夹具 | 2 PASS / 10 FAIL / 7 NOT_VERIFIED |
| `samples/bad_root.xml` | 合成夹具 | 1 PASS / 1 FAIL / 17 NOT_VERIFIED |
| `samples/timewise.musicxml` | 合成夹具 | 12 PASS / 0 FAIL / 7 NOT_VERIFIED |
| `samples/team_score_bian.mid` | **团队产物副本** | 19 NOT_VERIFIED（12 `not_applicable` + 4 `clause_unverified` + 3 人工核查） |

## NOT_VERIFIED 的处理

| reason | 何时出现 |
|---|---|
| `clause_unverified` | SMF 条款未核到原文 |
| `manual_review` | 完整 XSD 校验、音乐语义、SMF 正文核对（3 条） |
| `not_applicable` | 输入类型与检查项不匹配（对 `.mid` 跑 MusicXML 检查，或反之） |
| `input_missing` | 文档里没有被该条款约束的元素，或根元素不是 MusicXML 文档根 |
| `unsupported` | 压缩 `.mxl` 或未知扩展名 |
| `parse_error` | XML 解析失败 |

## 能力边界

- 不实现完整 XSD 校验（`MXML-M-XSD-VALIDATION` 列为人工核查）；不实现音乐语义校验。
- 对 `.mid` 的解析依赖未核的 SMF 结构假设，观测值可能随假设修正而变化。
- 不检查压缩 `.mxl` 容器。

## 运行

```bash
python -m conformance.run --kit midi-musicxml --input kits/midi-musicxml/samples/minimal_ok.musicxml --receipt /tmp/music.json
python kits/midi-musicxml/check.py --input kits/midi-musicxml/samples/team_score_bian.mid
```

## 生成物（禁止手改）

- `expected/*.receipt.json`：`python tools/verify_samples.py --write`
- `messages.json`：失败信息模板（手写，测试校验占位符与覆盖）
