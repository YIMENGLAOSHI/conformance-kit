<!-- 本文件由 `python tools/build_tables.py` 生成，禁止手改表体；改目录或检查项后请重跑生成器。 -->

# 样例复算结果

来源：`kits/*/expected/*.receipt.json`（由 `python tools/verify_samples.py --write` 生成）。

| kit | 样例 | 合成夹具 | 输入 sha256 | PASS | FAIL | NOT_VERIFIED | 证据等级 | 退出码 | core_sha256 |
|---|---|---|---|---|---|---|---|---|---|
| deed-quota | card_missing_ground.json | 是 | c80cbb42d2d4ad28 | 2 | 1 | 1 | executed | 1 | e55f680540fa09e8 |
| deed-quota | card_no_subject.json | 是 | d305c544e66a2618 | 3 | 0 | 1 | executed | 0 | a359553532b0af80 |
| deed-quota | card_ok.json | 是 | 7bc1865cd8cb7594 | 3 | 0 | 1 | executed | 0 | ef38e4741001e4c1 |
| deed-quota | card_r4_claim.json | 是 | 3a675adae65995b9 | 2 | 1 | 1 | executed | 1 | d625452462de4e7c |
| gxp-data-integrity | card_missing_evidence.json | 是 | c48e46eaef536b92 | 0 | 0 | 46 | executed | 0 | d9a7078a15014bd8 |
| gxp-data-integrity | card_ok.json | 是 | 550b68c6c827ce59 | 30 | 0 | 16 | executed | 0 | cbefb4e38d644415 |
| gxp-data-integrity | card_team_drug_line_projection.json | 是 | 0a491c132569a6b5 | 0 | 0 | 46 | executed | 0 | 9497c002410d40ab |
| gxp-data-integrity | card_violations.json | 是 | 3b79697cd76bc71b | 0 | 30 | 16 | executed | 1 | 539101e0818bd82b |
| ifc-iso19650 | minimal_ok.ifc | 是 | 824ce0f52b49e64a | 11 | 0 | 10 | executed | 0 | a563e44c8f92ffde |
| ifc-iso19650 | team_ai_revit_mecha_room.ifc | 否 | 639f25a360f89a99 | 9 | 2 | 10 | machine_checked | 1 | 33c5f850a6d9ae51 |
| ifc-iso19650 | unsupported_ifc4x3.ifc | 是 | c37604e3eaa6d8ab | 0 | 0 | 21 | executed | 0 | 0410afae864dff79 |
| ifc-iso19650 | violations.ifc | 是 | 23efda015fb7f5d2 | 1 | 10 | 10 | executed | 1 | 75694e29f7efc8c6 |
| midi-musicxml | bad_root.xml | 是 | 5f5a6373907ef26e | 1 | 1 | 17 | executed | 1 | a587636cefc96241 |
| midi-musicxml | minimal_ok.musicxml | 是 | 4dc573e8abdc912b | 12 | 0 | 7 | executed | 0 | 224e27656078efab |
| midi-musicxml | team_score_bian.mid | 否 | 45720a14c9837500 | 0 | 0 | 19 | executed | 0 | 550bcbe70ac8b3fe |
| midi-musicxml | timewise.musicxml | 是 | f9c762079d0b3d6a | 12 | 0 | 7 | executed | 0 | 2715d5b6b42344ed |
| midi-musicxml | violations.musicxml | 是 | ca71709838089e8b | 2 | 10 | 7 | executed | 1 | b941b845ea2558ad |
