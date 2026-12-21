<!-- 本文件由 `python tools/build_tables.py` 生成，禁止手改表体；改目录或检查项后请重跑生成器。 -->

# 样例复算结果

来源：`kits/*/expected/*.receipt.json`（由 `python tools/verify_samples.py --write` 生成）。

| kit | 样例 | 合成夹具 | 输入 sha256 | PASS | FAIL | NOT_VERIFIED | 证据等级 | 退出码 | core_sha256 |
|---|---|---|---|---|---|---|---|---|---|
| deed-quota | card_missing_ground.json | 是 | 96b5d516de1d9b46 | 2 | 1 | 1 | executed | 1 | e11dc0bd02b0c370 |
| deed-quota | card_no_subject.json | 是 | 685cbcc05671228e | 3 | 0 | 1 | executed | 0 | 77e4fc2c888f6c54 |
| deed-quota | card_ok.json | 是 | 27f7386041d7fc23 | 3 | 0 | 1 | executed | 0 | 06b24fbd93c11a66 |
| deed-quota | card_r4_claim.json | 是 | 794a12e61cfcd151 | 2 | 1 | 1 | executed | 1 | 50cd008091d02ee5 |
| gxp-data-integrity | card_missing_evidence.json | 是 | a0200a0de6ff605c | 0 | 0 | 46 | executed | 0 | 4e352375ed71d898 |
| gxp-data-integrity | card_ok.json | 是 | 83738576933e1062 | 30 | 0 | 16 | executed | 0 | 26237f8bdafde1fd |
| gxp-data-integrity | card_team_drug_line_projection.json | 是 | 7fd6872941e76995 | 0 | 0 | 46 | executed | 0 | 8f0828ad64a5a8ea |
| gxp-data-integrity | card_violations.json | 是 | 49113ad80e3bb7d9 | 0 | 30 | 16 | executed | 1 | af30be6f2dd5238b |
| ifc-iso19650 | minimal_ok.ifc | 是 | f85f9920491c15af | 11 | 0 | 10 | executed | 0 | afd2261564495da1 |
| ifc-iso19650 | team_ai_revit_mecha_room.ifc | 否 | 64893b77bd7aea85 | 9 | 2 | 10 | machine_checked | 1 | 123ef328adb40bdc |
| ifc-iso19650 | unsupported_ifc4x3.ifc | 是 | c43c930b591e669f | 0 | 0 | 21 | executed | 0 | 2c6d7fe752f1fde1 |
| ifc-iso19650 | violations.ifc | 是 | d6edeb44cf0756f2 | 1 | 10 | 10 | executed | 1 | d55ae0baf34ec421 |
| midi-musicxml | bad_root.xml | 是 | 73c55dbcb02e5650 | 1 | 1 | 17 | executed | 1 | 0f4323c1e14b2264 |
| midi-musicxml | minimal_ok.musicxml | 是 | 6a78f0ee976bafd9 | 12 | 0 | 7 | executed | 0 | 575f62d668aae168 |
| midi-musicxml | team_score_bian.mid | 否 | 45720a14c9837500 | 0 | 0 | 19 | executed | 0 | 40e74246e4376072 |
| midi-musicxml | timewise.musicxml | 是 | b93d6a0adaba0937 | 12 | 0 | 7 | executed | 0 | 003979f78626ea27 |
| midi-musicxml | violations.musicxml | 是 | ee35cc0dba286ae0 | 2 | 10 | 7 | executed | 1 | 1dc9eabc87ab683b |
