<!-- 本文件由 `python tools/build_tables.py` 生成，禁止手改表体；改目录或检查项后请重跑生成器。 -->

# 样例复算结果

来源：`kits/*/expected/*.receipt.json`（由 `python tools/verify_samples.py --write` 生成）。

| kit | 样例 | 合成夹具 | 输入 sha256 | PASS | FAIL | NOT_VERIFIED | 证据等级 | 退出码 | core_sha256 |
|---|---|---|---|---|---|---|---|---|---|
| deed-quota | card_missing_ground.json | 是 | c80cbb42d2d4ad28 | 2 | 1 | 1 | executed | 1 | 0a8733104512ba26 |
| deed-quota | card_no_subject.json | 是 | d305c544e66a2618 | 3 | 0 | 1 | executed | 0 | ffd1a72b5eff6807 |
| deed-quota | card_ok.json | 是 | 7bc1865cd8cb7594 | 3 | 0 | 1 | executed | 0 | cbc50a212c90594f |
| deed-quota | card_r4_claim.json | 是 | 3a675adae65995b9 | 2 | 1 | 1 | executed | 1 | a553ccc3a0ecc913 |
| gxp-data-integrity | card_missing_evidence.json | 是 | c48e46eaef536b92 | 0 | 0 | 46 | executed | 0 | 2edb49531eb8eb37 |
| gxp-data-integrity | card_ok.json | 是 | 550b68c6c827ce59 | 30 | 0 | 16 | executed | 0 | 62926d8ba4651584 |
| gxp-data-integrity | card_team_drug_line_projection.json | 是 | 0a491c132569a6b5 | 0 | 0 | 46 | executed | 0 | 8e0dcfa058ff3522 |
| gxp-data-integrity | card_violations.json | 是 | 3b79697cd76bc71b | 0 | 30 | 16 | executed | 1 | f81fd239cbe306ad |
| ifc-iso19650 | minimal_ok.ifc | 是 | 824ce0f52b49e64a | 11 | 0 | 10 | executed | 0 | a7f7d624a85dec32 |
| ifc-iso19650 | team_ai_revit_mecha_room.ifc | 否 | 639f25a360f89a99 | 9 | 2 | 10 | machine_checked | 1 | 695bc3fda310996f |
| ifc-iso19650 | unsupported_ifc4x3.ifc | 是 | c37604e3eaa6d8ab | 0 | 0 | 21 | executed | 0 | cb824ad43b573934 |
| ifc-iso19650 | violations.ifc | 是 | 23efda015fb7f5d2 | 1 | 10 | 10 | executed | 1 | 0e59de1ca60bcd1f |
| midi-musicxml | bad_root.xml | 是 | 5f5a6373907ef26e | 1 | 1 | 17 | executed | 1 | d627a673e4492284 |
| midi-musicxml | minimal_ok.musicxml | 是 | 4dc573e8abdc912b | 12 | 0 | 7 | executed | 0 | f1365335ad611f76 |
| midi-musicxml | team_score_bian.mid | 否 | 45720a14c9837500 | 0 | 0 | 19 | executed | 0 | 568eaef7a6ad9911 |
| midi-musicxml | timewise.musicxml | 是 | f9c762079d0b3d6a | 12 | 0 | 7 | executed | 0 | fbf572532fd73c06 |
| midi-musicxml | violations.musicxml | 是 | ca71709838089e8b | 2 | 10 | 7 | executed | 1 | 35e6fe6e6974ae45 |
