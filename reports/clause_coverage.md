<!-- 本文件由 `python tools/build_tables.py` 生成，禁止手改表体；改目录或检查项后请重跑生成器。 -->

# 条款 → 检查项 → 样例状态

来源：`standards/catalog.yaml` + 各 kit 的检查项登记 + `kits/*/expected/*.receipt.json`。
「样例状态」是本仓夹具上的复算计数，**不是**对任何真实项目的评价。

| 域 | 条款 id | 类型 | 核验 | 标准 | 条款定位 | 检查项 | 样例状态 |
|---|---|---|---|---|---|---|---|
| attribution | DQ-GROUND-FIELD | machine | verified | sid-attribution-v1.2 | docs/41 §7 落地路线第 3 条 | dq.ground_field | PASS×3 FAIL×1 NOT_VERIFIED×0 |
| attribution | DQ-GROUND-LOSSLESS | machine | verified | sid-attribution-v1.2 | docs/41 §3（命题七）/ 5K Groundwork | dq.ground_lossless | PASS×4 FAIL×0 NOT_VERIFIED×0 |
| attribution | DQ-R4-PROHIBITION | machine | verified | sid-attribution-v1.2 | docs/41 §2（命题六） | dq.r4_claim | PASS×3 FAIL×1 NOT_VERIFIED×0 |
| attribution | DQ-THRESHOLD-GOV | manual | verified | sid-attribution-v1.2 | docs/41 §8 自我审计 | （人工核查，无机器检查项） | PASS×0 FAIL×0 NOT_VERIFIED×4 |
| bim | IFC4-AGGREGATE-NO-SELF-REFERENCE | machine | verified | ifc4-add2-tc1 | EXPRESS · ENTITY IfcRelAggregates · WHERE NoSelfReference | ifc.aggregate_no_self_reference | PASS×2 FAIL×1 NOT_VERIFIED×1 |
| bim | IFC4-CONTEXT-NORTH2D | machine | verified | ifc4-add2-tc1 | EXPRESS · ENTITY IfcGeometricRepresentationContext · WHERE North2D | ifc.context_north2d | PASS×1 FAIL×2 NOT_VERIFIED×1 |
| bim | IFC4-CONTEXT-SAME-WCS | machine | verified | ifc4-add2-tc1 | EXPRESS · RULE IfcRepresentationContextSameWCS · WR1 | ifc.context_same_wcs | PASS×3 FAIL×0 NOT_VERIFIED×1 |
| bim | IFC4-GUID-CHARSET | machine | unverified | ifc4-add2-tc1 | 待核（IFC4 文档 IfcGloballyUniqueId 定义页在本环境不可达；EXPRESS 只规定定长 22，未规定字符集） | ifc.guid_charset | PASS×0 FAIL×0 NOT_VERIFIED×4 |
| bim | IFC4-GUID-LENGTH | machine | verified | ifc4-add2-tc1 | EXPRESS · TYPE IfcGloballyUniqueId | ifc.guid_length | PASS×2 FAIL×1 NOT_VERIFIED×1 |
| bim | IFC4-GUID-UNIQUE | machine | verified | ifc4-add2-tc1 | EXPRESS · ENTITY IfcRoot · UNIQUE UR1 | ifc.guid_unique | PASS×2 FAIL×1 NOT_VERIFIED×1 |
| bim | IFC4-M-GEOMETRY-SEMANTICS | manual | unverified | ifc4-add2-tc1 | 待核（超出 EXPRESS 可机器检查子集） | （人工核查，无机器检查项） | PASS×0 FAIL×0 NOT_VERIFIED×4 |
| bim | IFC4-M-SPATIAL-CHAIN | manual | unverified | ifc4-add2-tc1 | 待核（IFC4 概念模板 Spatial Decomposition 的规范页在本环境不可达） | （人工核查，无机器检查项） | PASS×0 FAIL×0 NOT_VERIFIED×4 |
| bim | IFC4-M-VIEW-DEFINITION | manual | unverified | ifc4-add2-tc1 | 待核（IFC4 MVD 与 FILE_DESCRIPTION 语义的规范页在本环境不可达） | （人工核查，无机器检查项） | PASS×0 FAIL×0 NOT_VERIFIED×4 |
| bim | IFC4-PROJECT-CORRECT-CONTEXT | machine | verified | ifc4-add2-tc1 | EXPRESS · ENTITY IfcProject · WHERE CorrectContext | ifc.project_correct_context | PASS×2 FAIL×1 NOT_VERIFIED×1 |
| bim | IFC4-PROJECT-HAS-NAME | machine | verified | ifc4-add2-tc1 | EXPRESS · ENTITY IfcProject · WHERE HasName | ifc.project_has_name | PASS×2 FAIL×1 NOT_VERIFIED×1 |
| bim | IFC4-PROJECT-NO-DECOMPOSITION | machine | verified | ifc4-add2-tc1 | EXPRESS · ENTITY IfcProject · WHERE NoDecomposition | ifc.project_no_decomposition | PASS×2 FAIL×1 NOT_VERIFIED×1 |
| bim | IFC4-SINGLE-PROJECT | machine | verified | ifc4-add2-tc1 | EXPRESS · RULE IfcSingleProjectInstance · WR1 | ifc.single_project | PASS×2 FAIL×1 NOT_VERIFIED×1 |
| bim | IFC4-SPATIAL-DECOMPOSITION-WR41 | machine | verified | ifc4-add2-tc1 | EXPRESS · ENTITY IfcSpatialStructureElement · WHERE WR41 | ifc.spatial_decomposition | PASS×1 FAIL×2 NOT_VERIFIED×1 |
| bim | IFC4-UNIT-ASSIGNMENT-WR01 | machine | verified | ifc4-add2-tc1 | EXPRESS · ENTITY IfcUnitAssignment · WHERE WR01（调用 FUNCTION IfcCorrectUnitAssignment） | ifc.unit_assignment | PASS×2 FAIL×1 NOT_VERIFIED×1 |
| bim | ISO10303-21-CLEAR-TEXT | machine | unverified | iso-10303-21 | 待核（未取得任何版本正文，条款号未核） | ifc.step_encoding | PASS×0 FAIL×0 NOT_VERIFIED×4 |
| bim | ISO10303-21-M-HEADER | manual | unverified | iso-10303-21 | 待核（未取得正文） | （人工核查，无机器检查项） | PASS×0 FAIL×0 NOT_VERIFIED×4 |
| bim | ISO19650-1-M-FRAMEWORK | manual | unverified | iso-19650-1-2018 | 待核（条款号未核；仅核到公开摘要） | （人工核查，无机器检查项） | PASS×0 FAIL×0 NOT_VERIFIED×4 |
| bim | ISO19650-1-M-LIFECYCLE | manual | unverified | iso-19650-1-2018 | 待核（条款号未核；仅核到公开摘要） | （人工核查，无机器检查项） | PASS×0 FAIL×0 NOT_VERIFIED×4 |
| bim | ISO19650-2-M-CONTAINER-METADATA | manual | unverified | iso-19650-2-2018 | 待核（条款号与术语未核；本仓不据此给出 PASS/FAIL） | （人工核查，无机器检查项） | PASS×0 FAIL×0 NOT_VERIFIED×4 |
| bim | ISO19650-2-M-PROCESS | manual | unverified | iso-19650-2-2018 | 待核（条款号未核；仅核到公开摘要） | （人工核查，无机器检查项） | PASS×0 FAIL×0 NOT_VERIFIED×4 |
| music | MXML-DURATION-POSITIVE | machine | verified | musicxml-4.0 | musicxml.xsd · simpleType positive-divisions | music.duration_positive | PASS×2 FAIL×1 NOT_VERIFIED×2 |
| music | MXML-M-SEMANTICS | manual | unverified | musicxml-4.0 | 待核（超出 XSD 约束范围） | （人工核查，无机器检查项） | PASS×0 FAIL×0 NOT_VERIFIED×5 |
| music | MXML-M-XSD-VALIDATION | manual | unverified | musicxml-4.0 | 待核（本工具未实现完整 XSD 校验） | （人工核查，无机器检查项） | PASS×0 FAIL×0 NOT_VERIFIED×5 |
| music | MXML-MEASURE-NUMBER | machine | verified | musicxml-4.0 | musicxml.xsd · attributeGroup measure-attributes | music.measure_number | PASS×2 FAIL×1 NOT_VERIFIED×2 |
| music | MXML-NO-NAMESPACE | machine | verified | musicxml-4.0 | musicxml.xsd · xs:annotation | music.no_namespace | PASS×3 FAIL×1 NOT_VERIFIED×1 |
| music | MXML-NOTE-DURATION-REQUIRED | machine | verified | musicxml-4.0 | musicxml.xsd · complexType note（含文档注释） | music.note_duration | PASS×2 FAIL×1 NOT_VERIFIED×2 |
| music | MXML-NOTE-ORDER | machine | verified | musicxml-4.0 | musicxml.xsd · complexType note | music.note_order | PASS×2 FAIL×1 NOT_VERIFIED×2 |
| music | MXML-PART-ID | machine | verified | musicxml-4.0 | musicxml.xsd · attributeGroup part-attributes / complexType score-part | music.part_id | PASS×3 FAIL×0 NOT_VERIFIED×2 |
| music | MXML-PART-ID-REFERENCE | machine | verified | musicxml-4.0 | musicxml.xsd · part/@id 为 xs:IDREF，score-part/@id 为 xs:ID | music.part_id_reference | PASS×2 FAIL×1 NOT_VERIFIED×2 |
| music | MXML-PART-LIST-REQUIRED | machine | verified | musicxml-4.0 | musicxml.xsd · complexType part-list | music.part_list | PASS×2 FAIL×1 NOT_VERIFIED×2 |
| music | MXML-PART-REQUIRED | machine | verified | musicxml-4.0 | musicxml.xsd · 元素 score-partwise / part / measure | music.part_measures | PASS×2 FAIL×1 NOT_VERIFIED×2 |
| music | MXML-ROOT-ELEMENT | machine | verified | musicxml-4.0 | musicxml.xsd · 全局元素 score-partwise / score-timewise | music.root_element | PASS×3 FAIL×1 NOT_VERIFIED×1 |
| music | MXML-SCORE-HEADER-ORDER | machine | verified | musicxml-4.0 | musicxml.xsd · xs:group name="score-header" | music.header_order | PASS×2 FAIL×1 NOT_VERIFIED×2 |
| music | MXML-SCORE-PART-NAME | machine | verified | musicxml-4.0 | musicxml.xsd · complexType score-part | music.score_part_name | PASS×2 FAIL×1 NOT_VERIFIED×2 |
| music | SMF-DIVISION | machine | unverified | midi-smf-1.0 | 待核（未取得 RP-001 正文，条款号未核） | music.smf_division | PASS×0 FAIL×0 NOT_VERIFIED×5 |
| music | SMF-END-OF-TRACK | machine | unverified | midi-smf-1.0 | 待核（未取得 RP-001 正文，条款号未核） | music.smf_end_of_track | PASS×0 FAIL×0 NOT_VERIFIED×5 |
| music | SMF-HEADER-CHUNK | machine | unverified | midi-smf-1.0 | 待核（未取得 RP-001 正文，条款号未核） | music.smf_header | PASS×0 FAIL×0 NOT_VERIFIED×5 |
| music | SMF-M-SPEC-TEXT | manual | unverified | midi-smf-1.0 | 待核（未取得 RP-001 正文） | （人工核查，无机器检查项） | PASS×0 FAIL×0 NOT_VERIFIED×5 |
| music | SMF-TRACK-CHUNK | machine | unverified | midi-smf-1.0 | 待核（未取得 RP-001 正文，条款号未核） | music.smf_tracks | PASS×0 FAIL×0 NOT_VERIFIED×5 |
| pharma | A11-12.1-SECURITY | machine | verified | eu-gmp-annex11 | Annex 11 §12.1 | gxp.a11_security | PASS×1 FAIL×1 NOT_VERIFIED×2 |
| pharma | A11-12.4-OPERATOR-IDENTITY | machine | verified | eu-gmp-annex11 | Annex 11 §12.4 | gxp.a11_operator_identity | PASS×1 FAIL×1 NOT_VERIFIED×2 |
| pharma | A11-14b-SIGNATURE-LINK | machine | verified | eu-gmp-annex11 | Annex 11 §14(b) | gxp.a11_sig_link | PASS×1 FAIL×1 NOT_VERIFIED×2 |
| pharma | A11-14c-SIGNATURE-TIME | machine | verified | eu-gmp-annex11 | Annex 11 §14(c) | gxp.a11_sig_time | PASS×1 FAIL×1 NOT_VERIFIED×2 |
| pharma | A11-4.1-VALIDATION-DOC | machine | verified | eu-gmp-annex11 | Annex 11 §4.1 | gxp.a11_validation_doc | PASS×1 FAIL×1 NOT_VERIFIED×2 |
| pharma | A11-4.2-CHANGE-CONTROL-DEVIATIONS | machine | verified | eu-gmp-annex11 | Annex 11 §4.2 | gxp.a11_change_control | PASS×1 FAIL×1 NOT_VERIFIED×2 |
| pharma | A11-5-BUILT-IN-CHECKS | machine | verified | eu-gmp-annex11 | Annex 11 §5 | gxp.a11_builtin_checks | PASS×1 FAIL×1 NOT_VERIFIED×2 |
| pharma | A11-6-ACCURACY-CHECK | machine | verified | eu-gmp-annex11 | Annex 11 §6 | gxp.a11_accuracy_check | PASS×1 FAIL×1 NOT_VERIFIED×2 |
| pharma | A11-7.1-STORAGE | machine | verified | eu-gmp-annex11 | Annex 11 §7.1 | gxp.a11_storage | PASS×1 FAIL×1 NOT_VERIFIED×2 |
| pharma | A11-7.2-BACKUP | machine | verified | eu-gmp-annex11 | Annex 11 §7.2 | gxp.a11_backup | PASS×1 FAIL×1 NOT_VERIFIED×2 |
| pharma | A11-9-AUDIT-TRAIL-REASON | machine | verified | eu-gmp-annex11 | Annex 11 §9 | gxp.a11_audit_reason | PASS×1 FAIL×1 NOT_VERIFIED×2 |
| pharma | A11-9-AUDIT-TRAIL-REVIEW | machine | verified | eu-gmp-annex11 | Annex 11 §9 | gxp.a11_audit_review | PASS×1 FAIL×1 NOT_VERIFIED×2 |
| pharma | A11-M-1-RISK-MANAGEMENT | manual | verified | eu-gmp-annex11 | Annex 11 §1 | （人工核查，无机器检查项） | PASS×0 FAIL×0 NOT_VERIFIED×4 |
| pharma | A11-M-10-CHANGE-MGMT | manual | verified | eu-gmp-annex11 | Annex 11 §10 | （人工核查，无机器检查项） | PASS×0 FAIL×0 NOT_VERIFIED×4 |
| pharma | A11-M-11-PERIODIC-EVAL | manual | verified | eu-gmp-annex11 | Annex 11 §11 | （人工核查，无机器检查项） | PASS×0 FAIL×0 NOT_VERIFIED×4 |
| pharma | A11-M-17-ARCHIVING | manual | verified | eu-gmp-annex11 | Annex 11 §17 | （人工核查，无机器检查项） | PASS×0 FAIL×0 NOT_VERIFIED×4 |
| pharma | FDA-DI-M-Q1e-BACKUP | manual | verified | fda-di-guidance-2018 | Q1.e | （人工核查，无机器检查项） | PASS×0 FAIL×0 NOT_VERIFIED×4 |
| pharma | FDA-DI-M-Q7-WHO-REVIEWS | manual | verified | fda-di-guidance-2018 | Q7 | （人工核查，无机器检查项） | PASS×0 FAIL×0 NOT_VERIFIED×4 |
| pharma | FDA-DI-M-Q8-FREQUENCY | manual | verified | fda-di-guidance-2018 | Q8 | （人工核查，无机器检查项） | PASS×0 FAIL×0 NOT_VERIFIED×4 |
| pharma | FDA-DI-M-Q9-TRUE-COPY | manual | verified | fda-di-guidance-2018 | Q9 | （人工核查，无机器检查项） | PASS×0 FAIL×0 NOT_VERIFIED×4 |
| pharma | FDA-DI-Q1c-AUDIT-TRAIL-DEF | machine | verified | fda-di-guidance-2018 | Q1.c | gxp.fda_audit_trail_def | PASS×1 FAIL×1 NOT_VERIFIED×2 |
| pharma | P11-11.10a-VALIDATION | machine | verified | us-21cfr11 | 21 CFR 11.10(a) | gxp.p11_validation | PASS×1 FAIL×1 NOT_VERIFIED×2 |
| pharma | P11-11.10b-COPIES | machine | verified | us-21cfr11 | 21 CFR 11.10(b) | gxp.p11_copies | PASS×1 FAIL×1 NOT_VERIFIED×2 |
| pharma | P11-11.10c-RETENTION | machine | verified | us-21cfr11 | 21 CFR 11.10(c) | gxp.p11_retrieval | PASS×1 FAIL×1 NOT_VERIFIED×2 |
| pharma | P11-11.10d-ACCESS | machine | verified | us-21cfr11 | 21 CFR 11.10(d) | gxp.p11_access | PASS×1 FAIL×1 NOT_VERIFIED×2 |
| pharma | P11-11.10e-AUDIT-RETENTION | machine | verified | us-21cfr11 | 21 CFR 11.10(e) | gxp.p11_audit_retention | PASS×1 FAIL×1 NOT_VERIFIED×2 |
| pharma | P11-11.10e-AUDIT-TRAIL | machine | verified | us-21cfr11 | 21 CFR 11.10(e) | gxp.p11_audit_trail | PASS×1 FAIL×1 NOT_VERIFIED×2 |
| pharma | P11-11.10g-AUTHORITY | machine | verified | us-21cfr11 | 21 CFR 11.10(g) | gxp.p11_authority | PASS×1 FAIL×1 NOT_VERIFIED×2 |
| pharma | P11-11.50a1-NAME | machine | verified | us-21cfr11 | 21 CFR 11.50(a)(1) | gxp.p11_sig_name | PASS×1 FAIL×1 NOT_VERIFIED×2 |
| pharma | P11-11.50a2-DATETIME | machine | verified | us-21cfr11 | 21 CFR 11.50(a)(2) | gxp.p11_sig_datetime | PASS×1 FAIL×1 NOT_VERIFIED×2 |
| pharma | P11-11.50a3-MEANING | machine | verified | us-21cfr11 | 21 CFR 11.50(a)(3) | gxp.p11_sig_meaning | PASS×1 FAIL×1 NOT_VERIFIED×2 |
| pharma | P11-11.70-LINKING | machine | verified | us-21cfr11 | 21 CFR 11.70 | gxp.p11_sig_linking | PASS×1 FAIL×1 NOT_VERIFIED×2 |
| pharma | P11-M-11.10f-SEQUENCING | manual | verified | us-21cfr11 | 21 CFR 11.10(f) | （人工核查，无机器检查项） | PASS×0 FAIL×0 NOT_VERIFIED×4 |
| pharma | P11-M-11.10h-DEVICE | manual | verified | us-21cfr11 | 21 CFR 11.10(h) | （人工核查，无机器检查项） | PASS×0 FAIL×0 NOT_VERIFIED×4 |
| pharma | P11-M-11.10i-TRAINING | manual | verified | us-21cfr11 | 21 CFR 11.10(i) | （人工核查，无机器检查项） | PASS×0 FAIL×0 NOT_VERIFIED×4 |
| pharma | P11-M-11.10j-POLICIES | manual | verified | us-21cfr11 | 21 CFR 11.10(j) | （人工核查，无机器检查项） | PASS×0 FAIL×0 NOT_VERIFIED×4 |
| pharma | P11-M-11.10k-DOC-CONTROL | manual | verified | us-21cfr11 | 21 CFR 11.10(k) | （人工核查，无机器检查项） | PASS×0 FAIL×0 NOT_VERIFIED×4 |
| pharma | P211-211.180a-RETENTION | machine | verified | us-21cfr211 | 21 CFR 211.180(a) | gxp.p211_retention | PASS×1 FAIL×1 NOT_VERIFIED×2 |
| pharma | P211-211.180c-AVAILABILITY | machine | verified | us-21cfr211 | 21 CFR 211.180(c) | gxp.p211_availability | PASS×1 FAIL×1 NOT_VERIFIED×2 |
| pharma | P211-211.180d-ORIGINAL-OR-TRUE-COPY | machine | verified | us-21cfr211 | 21 CFR 211.180(d) | gxp.p211_original_or_copy | PASS×1 FAIL×1 NOT_VERIFIED×2 |
| pharma | P211-211.68b-AUTHORIZED-CHANGES | machine | verified | us-21cfr211 | 21 CFR 211.68(b) | gxp.p211_authorized_changes | PASS×1 FAIL×1 NOT_VERIFIED×2 |
| pharma | P211-211.68b-BACKUP | machine | verified | us-21cfr211 | 21 CFR 211.68(b) | gxp.p211_backup | PASS×1 FAIL×1 NOT_VERIFIED×2 |
| pharma | P211-211.68b-IO-VERIFICATION | machine | verified | us-21cfr211 | 21 CFR 211.68(b) | gxp.p211_io_verification | PASS×1 FAIL×1 NOT_VERIFIED×2 |
| pharma | P211-M-211.180e-ANNUAL-REVIEW | manual | verified | us-21cfr211 | 21 CFR 211.180(e) | （人工核查，无机器检查项） | PASS×0 FAIL×0 NOT_VERIFIED×4 |
| pharma | P211-M-211.180f-NOTIFICATION | manual | verified | us-21cfr211 | 21 CFR 211.180(f) | （人工核查，无机器检查项） | PASS×0 FAIL×0 NOT_VERIFIED×4 |
| pharma | P211-M-211.68a-CALIBRATION | manual | verified | us-21cfr211 | 21 CFR 211.68(a) | （人工核查，无机器检查项） | PASS×0 FAIL×0 NOT_VERIFIED×4 |
