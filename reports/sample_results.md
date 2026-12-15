<!-- 本文件由 `python tools/build_tables.py` 生成，禁止手改表体；改目录或检查项后请重跑生成器。 -->

# 样例复算结果

来源：`kits/*/expected/*.receipt.json`（由 `python tools/verify_samples.py --write` 生成）。

| kit | 样例 | 合成夹具 | 输入 sha256 | PASS | FAIL | NOT_VERIFIED | 证据等级 | 退出码 | core_sha256 |
|---|---|---|---|---|---|---|---|---|---|
| gxp-data-integrity | card_missing_evidence.json | 是 | c48e46eaef536b92 | 0 | 0 | 46 | executed | 0 | 4d8ebf3758705591 |
| gxp-data-integrity | card_ok.json | 是 | 550b68c6c827ce59 | 30 | 0 | 16 | executed | 0 | a5d234e4af8089ab |
| gxp-data-integrity | card_team_drug_line_projection.json | 是 | 0a491c132569a6b5 | 0 | 0 | 46 | executed | 0 | 4b6e6d7ff7e07e62 |
| gxp-data-integrity | card_violations.json | 是 | 3b79697cd76bc71b | 0 | 30 | 16 | executed | 1 | e9a800a2a84a82db |
| ifc-iso19650 | minimal_ok.ifc | 是 | 824ce0f52b49e64a | 11 | 0 | 10 | executed | 0 | f4e05273b0844378 |
| ifc-iso19650 | team_ai_revit_mecha_room.ifc | 否 | 639f25a360f89a99 | 9 | 2 | 10 | machine_checked | 1 | 6e0b019a26fe108a |
| ifc-iso19650 | unsupported_ifc4x3.ifc | 是 | c37604e3eaa6d8ab | 0 | 0 | 21 | executed | 0 | 18b606a7f78b358b |
| ifc-iso19650 | violations.ifc | 是 | 23efda015fb7f5d2 | 1 | 10 | 10 | executed | 1 | c212b299ca36e178 |
| midi-musicxml | bad_root.xml | 是 | 5f5a6373907ef26e | 1 | 1 | 17 | executed | 1 | 7a5ba17d47ff068b |
| midi-musicxml | minimal_ok.musicxml | 是 | 4dc573e8abdc912b | 12 | 0 | 7 | executed | 0 | a011040b448c0a11 |
| midi-musicxml | team_score_bian.mid | 否 | 45720a14c9837500 | 0 | 0 | 19 | executed | 0 | 3ec487836fd670f6 |
| midi-musicxml | timewise.musicxml | 是 | f9c762079d0b3d6a | 12 | 0 | 7 | executed | 0 | aa96d9a4ab48f0f7 |
| midi-musicxml | violations.musicxml | 是 | ca71709838089e8b | 2 | 10 | 7 | executed | 1 | a57b252592cf41a9 |
