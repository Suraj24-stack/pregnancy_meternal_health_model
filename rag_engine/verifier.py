"""Pre-display clinical source verification, safety validation, and response regeneration engine.

Every maternal healthcare response passes through `verify_and_regenerate_response` before
being displayed to the user. Any response containing an unverified or mislabelled citation,
a postpartum guideline cited for an antepartum symptom, an unsupported/undefined evidence
classification (e.g., bare "Level A"), missing critical safety instructions, or misleading
severity generalizations is rejected and regenerated using verified clinical sources and
safety protocols.
"""

from __future__ import annotations

import copy
import re
from typing import Any


# ---------------------------------------------------------------------------
# Canonical Verified Clinical Source Registry
# ---------------------------------------------------------------------------
VERIFIED_SOURCE_REGISTRY: dict[str, dict[str, Any]] = {
    "https://www.nhs.uk/pregnancy/related-conditions/common-symptoms/vaginal-bleeding/": {
        "org": "NHS",
        "title": "Vaginal bleeding in pregnancy",
        "accepted_titles": (
            "Vaginal bleeding in pregnancy",
            "NHS: Vaginal bleeding in pregnancy",
        ),
        "publication_date": "Last reviewed: 17 February 2026",
        "clinical_scope": "antepartum",
        "postpartum_only": False,
        "evidence_label": "NHS Official Clinical Guidance",
    },
    "https://www.rcog.org.uk/for-the-public/browse-our-patient-information/bleeding-and-or-pain-in-early-pregnancy/": {
        "org": "RCOG",
        "title": "Bleeding and/or pain in early pregnancy",
        "accepted_titles": (
            "Bleeding and/or pain in early pregnancy",
            "RCOG: Bleeding and/or pain in early pregnancy",
        ),
        "publication_date": "Minor update: July 2025",
        "clinical_scope": "early_pregnancy",
        "postpartum_only": False,
        "evidence_label": "RCOG Patient Information (July 2025)",
    },
    "https://www.rcog.org.uk/guidance/browse-all-guidance/green-top-guidelines/antepartum-haemorrhage-green-top-guideline-no-63/": {
        "org": "RCOG",
        "title": "RCOG Green-top Guideline No. 63: Antepartum Haemorrhage",
        "accepted_titles": (
            "RCOG Green-top Guideline No. 63: Antepartum Haemorrhage",
            "Antepartum Haemorrhage (Green-top Guideline No. 63)",
        ),
        "publication_date": "Published November 2011",
        "clinical_scope": "late_pregnancy",
        "postpartum_only": False,
        "evidence_label": "RCOG Green-top Guideline No. 63",
    },
    "https://www.who.int/publications/i/item/9789241548502": {
        "org": "WHO",
        "title": "WHO recommendations for the prevention and treatment of postpartum haemorrhage",
        "accepted_titles": (
            "WHO recommendations for the prevention and treatment of postpartum haemorrhage",
        ),
        "publication_date": "2012",
        "clinical_scope": "postpartum",
        "postpartum_only": True,
        "evidence_label": "WHO Clinical Guideline",
    },
    "https://www.rcog.org.uk/guidance/browse-all-guidance/green-top-guidelines/prevention-and-management-of-postpartum-haemorrhage-green-top-guideline-no-52/": {
        "org": "RCOG",
        "title": "RCOG Green-top Guideline No. 52: Prevention and Management of Postpartum Haemorrhage",
        "accepted_titles": (
            "RCOG Green-top Guideline No. 52: Prevention and Management of Postpartum Haemorrhage",
        ),
        "publication_date": "Published December 2016",
        "clinical_scope": "postpartum",
        "postpartum_only": True,
        "evidence_label": "RCOG Green-top Guideline No. 52",
    },
    "https://www.acog.org/clinical/clinical-guidance/practice-bulletin/articles/2020/06/gestational-hypertension-and-preeclampsia": {
        "org": "ACOG",
        "title": "Practice Bulletin No. 222: Gestational Hypertension and Preeclampsia (2020)",
        "accepted_titles": (
            "Practice Bulletin No. 222: Gestational Hypertension and Preeclampsia (2020)",
            "ACOG Practice Bulletin No. 222: Gestational Hypertension and Preeclampsia",
        ),
        "publication_date": "June 2020",
        "clinical_scope": "all_trimesters",
        "postpartum_only": False,
        "evidence_label": "ACOG Practice Bulletin No. 222",
    },
    "https://www.nice.org.uk/guidance/ng133": {
        "org": "NICE",
        "title": "NICE Guideline NG133: Hypertension in pregnancy: diagnosis and management",
        "accepted_titles": (
            "NICE Guideline NG133: Hypertension in pregnancy: diagnosis and management",
            "ACOG Practice Bulletin No. 222 (2020) & NICE NG133 Hypertension in Pregnancy (Updated 2023) / WHO Antenatal Standards",
        ),
        "publication_date": "Published June 25, 2019; Updated April 17, 2023",
        "clinical_scope": "all_trimesters",
        "postpartum_only": False,
        "evidence_label": "NICE Guideline NG133",
    },
    "https://www.acog.org/clinical/clinical-guidance/clinical-consensus/articles/2023/01/folic-acid-supplementation-during-pregnancy": {
        "org": "ACOG / USPSTF",
        "title": "Clinical Consensus No. 1: Folic Acid Supplementation (Reaffirmed 2023)",
        "accepted_titles": (
            "Clinical Consensus No. 1: Folic Acid Supplementation (Reaffirmed 2023)",
        ),
        "publication_date": "January 2023",
        "clinical_scope": "early_pregnancy",
        "postpartum_only": False,
        "evidence_label": "ACOG Clinical Consensus No. 1",
    },
    "https://www.acog.org/clinical/clinical-guidance/practice-bulletin/articles/2018/02/gestational-diabetes-mellitus": {
        "org": "ACOG",
        "title": "Practice Bulletin No. 190: Gestational Diabetes Mellitus (Reaffirmed 2023)",
        "accepted_titles": (
            "Practice Bulletin No. 190: Gestational Diabetes Mellitus (Reaffirmed 2023)",
            "ACOG Practice Bulletin No. 190: Gestational Diabetes Mellitus",
        ),
        "publication_date": "February 2018 (Reaffirmed 2023)",
        "clinical_scope": "all_trimesters",
        "postpartum_only": False,
        "evidence_label": "ACOG Practice Bulletin No. 190",
    },
    "https://www.who.int/publications/i/item/9789241501996": {
        "org": "WHO",
        "title": "WHO Guideline: Daily iron and folic acid supplementation in pregnant women",
        "accepted_titles": (
            "WHO Guideline: Daily iron and folic acid supplementation in pregnant women",
        ),
        "publication_date": "2012 (WHO Guideline)",
        "clinical_scope": "all_trimesters",
        "postpartum_only": False,
        "evidence_label": "WHO Clinical Guideline",
    },
    "https://www.who.int/publications/i/item/9789241549912": {
        "org": "WHO",
        "title": "WHO Recommendations on Antenatal Care for a Positive Pregnancy Experience",
        "accepted_titles": (
            "WHO Recommendations on Antenatal Care for a Positive Pregnancy Experience",
        ),
        "publication_date": "2016",
        "clinical_scope": "all_trimesters",
        "postpartum_only": False,
        "evidence_label": "WHO Antenatal Care Guideline",
    },
    "https://www.acog.org/clinical/clinical-guidance/practice-advisory/articles/decreased-fetal-movement": {
        "org": "ACOG",
        "title": "Practice Advisory: Management of Decreased Fetal Movement",
        "accepted_titles": (
            "Practice Advisory: Management of Decreased Fetal Movement",
        ),
        "publication_date": "ACOG Clinical Guidance (2021)",
        "clinical_scope": "late_pregnancy",
        "postpartum_only": False,
        "evidence_label": "ACOG Practice Advisory",
    },
    "https://www.rcog.org.uk/guidance/browse-all-guidance/green-top-guidelines/reduced-fetal-movements-green-top-guideline-no-57/": {
        "org": "RCOG",
        "title": "RCOG Green-top Guideline No. 57: Reduced Fetal Movements",
        "accepted_titles": (
            "RCOG Green-top Guideline No. 57: Reduced Fetal Movements",
        ),
        "publication_date": "First Edition 2011; Second Edition April 2026",
        "clinical_scope": "late_pregnancy",
        "postpartum_only": False,
        "evidence_label": "RCOG Green-top Guideline No. 57",
    },
    "https://www.acog.org/clinical/clinical-guidance/committee-opinion/articles/2019/02/approaches-to-limit-intervention-during-labor-and-birth": {
        "org": "ACOG",
        "title": "Committee Opinion No. 766: Approaches to Limit Intervention During Labor (2019)",
        "accepted_titles": (
            "Committee Opinion No. 766: Approaches to Limit Intervention During Labor (2019)",
        ),
        "publication_date": "February 2019",
        "clinical_scope": "labor",
        "postpartum_only": False,
        "evidence_label": "ACOG Committee Opinion No. 766",
    },
    "https://www.acog.org/clinical/clinical-guidance/clinical-consensus/articles/2023/06/screening-for-perinatal-depression": {
        "org": "ACOG",
        "title": "Clinical Consensus No. 4: Screening for Perinatal Depression (2023)",
        "accepted_titles": (
            "Clinical Consensus No. 4: Screening for Perinatal Depression (2023)",
        ),
        "publication_date": "June 2023",
        "clinical_scope": "postpartum",
        "postpartum_only": True,
        "evidence_label": "ACOG Clinical Consensus No. 4",
    },
    "https://www.acog.org/clinical/clinical-guidance/committee-opinion/articles/2018/05/optimizing-postpartum-care": {
        "org": "ACOG",
        "title": "ACOG Committee Opinion No. 736: Optimizing Postpartum Care",
        "accepted_titles": (
            "ACOG Committee Opinion No. 736: Optimizing Postpartum Care",
        ),
        "publication_date": "May 2018",
        "clinical_scope": "postpartum",
        "postpartum_only": True,
        "evidence_label": "ACOG Committee Opinion No. 736",
    },
    "https://www.who.int/news-room/fact-sheets/detail/infant-and-young-child-feeding": {
        "org": "WHO",
        "title": "WHO Guideline: Infant and Young Child Feeding Practices",
        "accepted_titles": (
            "WHO Guideline: Infant and Young Child Feeding Practices",
        ),
        "publication_date": "December 2023",
        "clinical_scope": "newborn",
        "postpartum_only": True,
        "evidence_label": "WHO Clinical Guideline",
    },
    "https://www.acog.org/womens-health/faqs/nutrition-during-pregnancy": {
        "org": "ACOG",
        "title": "Clinical Guidelines: Nutrition During Pregnancy (Reaffirmed 2023)",
        "accepted_titles": (
            "Clinical Guidelines: Nutrition During Pregnancy (Reaffirmed 2023)",
        ),
        "publication_date": "Reaffirmed 2023",
        "clinical_scope": "all_trimesters",
        "postpartum_only": False,
        "evidence_label": "ACOG Patient Education",
    },
    "https://www.acog.org/womens-health/faqs/how-your-fetus-grows-during-pregnancy": {
        "org": "ACOG",
        "title": "ACOG Patient Education: Having a Baby - Weeks 1 to 4",
        "accepted_titles": (
            "ACOG Patient Education: Having a Baby - Weeks 1 to 4",
        ),
        "publication_date": "ACOG Patient Education",
        "clinical_scope": "early_pregnancy",
        "postpartum_only": False,
        "evidence_label": "ACOG Patient Education",
    },
    "https://www.acog.org/clinical/clinical-guidance/practice-bulletin/articles/2018/01/nausea-and-vomiting-of-pregnancy": {
        "org": "ACOG",
        "title": "Practice Bulletin No. 189: Nausea and Vomiting of Pregnancy",
        "accepted_titles": (
            "Practice Bulletin No. 189: Nausea and Vomiting of Pregnancy",
        ),
        "publication_date": "January 2018",
        "clinical_scope": "early_pregnancy",
        "postpartum_only": False,
        "evidence_label": "ACOG Practice Bulletin No. 189",
    },
    "https://www.nice.org.uk/guidance/ng201": {
        "org": "NICE",
        "title": "NICE Guideline NG201: Antenatal care",
        "accepted_titles": (
            "NICE Guideline NG201: Antenatal care",
        ),
        "publication_date": "Published August 19, 2021",
        "clinical_scope": "all_trimesters",
        "postpartum_only": False,
        "evidence_label": "NICE Guideline NG201",
    },
    "https://www.nhs.uk/pregnancy/": {
        "org": "NHS",
        "title": "NHS Pregnancy Guide: Care, Checks & Warning Signs",
        "accepted_titles": (
            "NHS Pregnancy Guide: Care, Checks & Warning Signs",
            "NHS Pregnancy Health & Antenatal Checks Guidance",
        ),
        "publication_date": "NHS Live Clinical Guidance",
        "clinical_scope": "all_trimesters",
        "postpartum_only": False,
        "evidence_label": "NHS Official Patient Guidance",
    },
    "https://www.cdc.gov/hearher": {
        "org": "CDC / ACOG",
        "title": "CDC HEAR HER Campaign: Urgent Maternal Warning Signs",
        "accepted_titles": (
            "CDC HEAR HER Campaign: Urgent Maternal Warning Signs",
            "ACOG / CDC HEAR HER Urgent Maternal Warning Signs & WHO Emergency Guidance",
        ),
        "publication_date": "Updated 2024",
        "clinical_scope": "all_trimesters",
        "postpartum_only": False,
        "evidence_label": "CDC / ACOG Urgent Maternal Warning Signs",
    },
    "https://www.cdc.gov/hearher/maternal-warning-signs/index.html": {
        "org": "CDC / ACOG",
        "title": "CDC HEAR HER Campaign: Urgent Maternal Warning Signs",
        "accepted_titles": (
            "CDC HEAR HER Campaign: Urgent Maternal Warning Signs",
        ),
        "publication_date": "Updated 2024",
        "clinical_scope": "all_trimesters",
        "postpartum_only": False,
        "evidence_label": "CDC / ACOG Urgent Maternal Warning Signs",
    },
}

ANTEPARTUM_BLEEDING_REFERENCES: list[dict[str, str]] = [
    {
        "org": "NHS",
        "title": "Vaginal bleeding in pregnancy",
        "publication_date": "Last reviewed: 17 February 2026",
        "url": "https://www.nhs.uk/pregnancy/related-conditions/common-symptoms/vaginal-bleeding/",
    },
    {
        "org": "RCOG",
        "title": "Bleeding and/or pain in early pregnancy",
        "publication_date": "Minor update: July 2025",
        "url": "https://www.rcog.org.uk/for-the-public/browse-our-patient-information/bleeding-and-or-pain-in-early-pregnancy/",
    },
    {
        "org": "RCOG",
        "title": "RCOG Green-top Guideline No. 63: Antepartum Haemorrhage",
        "publication_date": "Published November 2011",
        "url": "https://www.rcog.org.uk/guidance/browse-all-guidance/green-top-guidelines/antepartum-haemorrhage-green-top-guideline-no-63/",
    },
]

_BARE_EVIDENCE_RE = re.compile(r"^\s*level\s+[a-d]\s*$", re.IGNORECASE)

_MISLEADING_BLEEDING_RE = re.compile(
    r"\b(?:any|every)\s+(?:instance\s+of\s+)?bright\s+red\s+(?:or\s+heavy\s+)?vaginal\s+bleeding\b",
    re.IGNORECASE,
)

_POSTPARTUM_CONTEXT_RE = re.compile(
    r"\b(?:postpartum|postnatal|after\s+(?:birth|delivery|giving\s+birth|childbirth)|breastfeed|newborn|lochia|pph)\b",
    re.IGNORECASE,
)

_BLEEDING_TOPIC_RE = re.compile(
    r"\b(?:vaginal\s+bleeding|bleeding|spotting|haemorrhage|hemorrhage|abruption|previa|praevia)\b",
    re.IGNORECASE,
)

_TRANSPORT_RE = re.compile(
    r"\b(?:ambulance|do\s+not\s+drive|don't\s+drive|avoid\s+driving|someone\s+(?:else\s+)?(?:to\s+)?drive|safe\s+transport|999|911|112)\b",
    re.IGNORECASE,
)

_SHOCK_RE = re.compile(
    r"\b(?:shock|clammy|pale|faint(?:ing)?|lightheaded|rapid\s+heart|racing\s+heart|confusion)\b",
    re.IGNORECASE,
)

_FETAL_MOVEMENT_RE = re.compile(
    r"\b(?:fetal\s+movements?|baby(?:'s)?\s+movements?|reduced\s+(?:fetal\s+|baby(?:'s)?\s+)?movements?|kicks?)\b",
    re.IGNORECASE,
)


def _is_postpartum_context(structured: dict, query: str, patient_context: dict | None) -> bool:
    """Return True only when the user query, stage context, or card topic is explicitly postpartum/newborn."""
    ctx = patient_context or {}
    stage_ctx = str(ctx.get("stage") or "")
    card_stage = str(structured.get("stage") or "")
    card_title = str(structured.get("title") or "")
    if _POSTPARTUM_CONTEXT_RE.search(query or "") or _POSTPARTUM_CONTEXT_RE.search(stage_ctx):
        return True
    if not (query or "").strip() and not stage_ctx:
        # When browsing KB directly without a query, trust the card's own stage/title
        if _POSTPARTUM_CONTEXT_RE.search(card_stage) or _POSTPARTUM_CONTEXT_RE.search(card_title):
            return True
    return False


def _is_bleeding_context(structured: dict, query: str) -> bool:
    combined = " ".join(
        [
            str(query or ""),
            str(structured.get("title") or ""),
            str(structured.get("topic") or ""),
        ]
    )
    return bool(_BLEEDING_TOPIC_RE.search(combined))


def _all_card_text(structured: dict) -> str:
    parts: list[str] = []
    for key in (
        "title",
        "summary",
        "detail",
        "emergency_message",
        "severity_distinction",
        "uncertainty_note",
    ):
        val = structured.get(key)
        if isinstance(val, str) and val.strip():
            parts.append(val)
    for key in (
        "possible_causes",
        "recommended_actions",
        "precautions",
        "warning_signs",
        "when_to_seek_care",
        "expected_assessment",
        "follow_up_questions",
        "non_delaying_follow_up_questions",
    ):
        vals = structured.get(key)
        if isinstance(vals, list):
            parts.extend(str(v) for v in vals if v)
    return " ".join(parts)


def _normalize_sentence(s: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9\s]", "", s.lower())).strip()


def _deduplicate_list(items: list[str], seen_norm: set[str]) -> list[str]:
    out: list[str] = []
    for item in items:
        norm = _normalize_sentence(item)
        if norm and norm not in seen_norm:
            seen_norm.add(norm)
            out.append(item)
    return out


def verify_clinical_response(
    structured: dict,
    query: str = "",
    patient_context: dict | None = None,
) -> dict:
    """
    Validate a structured maternal healthcare response before display.

    Returns:
        {"passed": bool, "violations": list[dict], "warnings": list[str]}
    """
    kind = structured.get("kind", "guideline")
    if kind in ("greeting", "introduction", "off_topic", "uncertainty"):
        return {"passed": True, "violations": [], "warnings": []}

    violations: list[dict[str, str]] = []
    warnings: list[str] = []

    is_postpartum = _is_postpartum_context(structured, query, patient_context)
    is_bleeding = _is_bleeding_context(structured, query)
    is_emergency = bool(structured.get("is_emergency")) or structured.get("priority") == "emergency"
    full_text = _all_card_text(structured)

    # 1. Verify clinical_references[] and primary source_url / guideline_reference
    clinical_refs = structured.get("clinical_references") or []
    primary_url = str(structured.get("source_url") or "").strip()
    primary_title = str(structured.get("guideline_reference") or "").strip()

    refs_to_check: list[tuple[str, str]] = []
    if clinical_refs:
        for ref in clinical_refs:
            refs_to_check.append((str(ref.get("url") or "").strip(), str(ref.get("title") or "").strip()))
    elif primary_url or primary_title:
        refs_to_check.append((primary_url, primary_title))

    if not refs_to_check:
        violations.append(
            {
                "code": "missing_citation",
                "message": "Clinical response is missing a verified clinical source citation.",
            }
        )

    for url, title in refs_to_check:
        reg = VERIFIED_SOURCE_REGISTRY.get(url)
        if reg is None:
            violations.append(
                {
                    "code": "unverified_source_url",
                    "message": f"Citation URL '{url}' is not in the verified clinical source registry.",
                }
            )
            continue

        accepted = reg.get("accepted_titles", (reg["title"],))
        if title and title not in accepted:
            violations.append(
                {
                    "code": "mismatched_source_title",
                    "message": (
                        f"Citation title '{title}' does not match verified title '{reg['title']}' for URL '{url}'."
                    ),
                }
            )

        if reg.get("postpartum_only") and not is_postpartum:
            violations.append(
                {
                    "code": "postpartum_source_for_antepartum",
                    "message": (
                        f"Postpartum guideline '{reg['title']}' cannot be cited for an antepartum/pregnancy presentation."
                    ),
                }
            )

    # 2. Reject unsupported/undefined evidence classifications (e.g. bare "Level A" / "Level B")
    ev_level = str(structured.get("evidence_level") or "").strip()
    if ev_level and _BARE_EVIDENCE_RE.match(ev_level):
        violations.append(
            {
                "code": "unsupported_evidence_classification",
                "message": f"Undefined evidence classification '{ev_level}' must be replaced with a verified guideline designation.",
            }
        )

    # 3. Reject misleading blanket bleeding severity claims
    if is_bleeding and not is_postpartum:
        if _MISLEADING_BLEEDING_RE.search(full_text) and not structured.get("severity_distinction"):
            violations.append(
                {
                    "code": "misleading_severity_generalization",
                    "message": "Response treats all bright red bleeding identically instead of distinguishing light spotting from heavy bleeding.",
                }
            )

    # 4. Critical safety instructions for emergency or bleeding responses
    if is_emergency or (is_bleeding and not is_postpartum):
        actions = structured.get("recommended_actions") or []
        if not actions:
            violations.append(
                {
                    "code": "missing_emergency_actions",
                    "message": "Urgent/emergency response is missing immediate recommended actions.",
                }
            )
        if not _TRANSPORT_RE.search(full_text):
            violations.append(
                {
                    "code": "missing_safe_transport",
                    "message": "Urgent/emergency response is missing ambulance or safe transportation guidance (do not drive yourself).",
                }
            )

    if is_bleeding and not is_postpartum:
        if not _SHOCK_RE.search(full_text):
            violations.append(
                {
                    "code": "missing_shock_signs",
                    "message": "Antepartum bleeding response is missing signs of circulatory shock.",
                }
            )
        if not _FETAL_MOVEMENT_RE.search(full_text):
            violations.append(
                {
                    "code": "missing_fetal_movement_warning",
                    "message": "Antepartum bleeding response is missing reduced fetal movement warnings.",
                }
            )
        if not structured.get("expected_assessment"):
            violations.append(
                {
                    "code": "missing_expected_assessment",
                    "message": "Antepartum bleeding response is missing expected clinical assessment details.",
                }
            )
        has_followups = bool(
            structured.get("follow_up_questions") or structured.get("non_delaying_follow_up_questions")
        )
        if not has_followups:
            violations.append(
                {
                    "code": "missing_targeted_followups",
                    "message": "Antepartum bleeding response is missing non-delaying targeted follow-up questions.",
                }
            )

    # 5. Repetition check between summary and detail
    summary_norm = _normalize_sentence(str(structured.get("summary") or ""))
    detail_norm = _normalize_sentence(str(structured.get("detail") or ""))
    if summary_norm and detail_norm and (summary_norm == detail_norm or summary_norm in detail_norm):
        warnings.append("Repetitive text detected between summary and detail.")

    return {
        "passed": len(violations) == 0,
        "violations": violations,
        "warnings": warnings,
    }


def _regenerate_response(
    structured: dict,
    violations: list[dict[str, str]],
    query: str,
    patient_context: dict | None,
) -> dict:
    """Regenerate a rejected clinical response to resolve all citation, evidence, and safety violations."""
    fixed = copy.deepcopy(structured)
    codes = {v["code"] for v in violations}
    is_postpartum = _is_postpartum_context(fixed, query, patient_context)
    is_bleeding = _is_bleeding_context(fixed, query)

    # 1. Fix citations (invalid URL, mismatched title, postpartum-for-antepartum, or missing)
    citation_codes = {
        "missing_citation",
        "unverified_source_url",
        "mismatched_source_title",
        "postpartum_source_for_antepartum",
    }
    if codes & citation_codes:
        if is_bleeding and not is_postpartum:
            fixed["clinical_references"] = copy.deepcopy(ANTEPARTUM_BLEEDING_REFERENCES)
            fixed["source_org"] = "NHS / RCOG"
            fixed["guideline_reference"] = "Vaginal bleeding in pregnancy"
            fixed["publication_date"] = "Last reviewed: 17 February 2026"
            fixed["source_url"] = "https://www.nhs.uk/pregnancy/related-conditions/common-symptoms/vaginal-bleeding/"
        else:
            # Repair any valid URL with its exact canonical title, or replace postpartum/unverified links
            repaired_refs: list[dict[str, str]] = []
            for ref in fixed.get("clinical_references") or []:
                url = str(ref.get("url") or "").strip()
                reg = VERIFIED_SOURCE_REGISTRY.get(url)
                if reg and not (reg.get("postpartum_only") and not is_postpartum):
                    repaired_refs.append(
                        {
                            "org": reg["org"],
                            "title": reg["title"],
                            "publication_date": reg["publication_date"],
                            "url": url,
                        }
                    )
            if repaired_refs:
                fixed["clinical_references"] = repaired_refs
                fixed["source_org"] = repaired_refs[0]["org"]
                fixed["guideline_reference"] = repaired_refs[0]["title"]
                fixed["publication_date"] = repaired_refs[0]["publication_date"]
                fixed["source_url"] = repaired_refs[0]["url"]
            else:
                primary_url = str(fixed.get("source_url") or "").strip()
                reg = VERIFIED_SOURCE_REGISTRY.get(primary_url)
                if reg and not (reg.get("postpartum_only") and not is_postpartum):
                    fixed["source_org"] = reg["org"]
                    fixed["guideline_reference"] = reg["title"]
                    fixed["publication_date"] = reg["publication_date"]
                else:
                    # Safe verified fallback reference
                    fallback_url = (
                        "https://www.cdc.gov/hearher/maternal-warning-signs/index.html"
                        if fixed.get("is_emergency")
                        else "https://www.nhs.uk/pregnancy/"
                    )
                    fb = VERIFIED_SOURCE_REGISTRY[fallback_url]
                    fixed["clinical_references"] = [
                        {
                            "org": fb["org"],
                            "title": fb["title"],
                            "publication_date": fb["publication_date"],
                            "url": fallback_url,
                        }
                    ]
                    fixed["source_org"] = fb["org"]
                    fixed["guideline_reference"] = fb["title"]
                    fixed["publication_date"] = fb["publication_date"]
                    fixed["source_url"] = fallback_url

    # 2. Fix unsupported/bare evidence classification
    if "unsupported_evidence_classification" in codes or _BARE_EVIDENCE_RE.match(str(fixed.get("evidence_level") or "")):
        url_for_ev = str(fixed.get("source_url") or "").strip()
        if not url_for_ev and fixed.get("clinical_references"):
            url_for_ev = str(fixed["clinical_references"][0].get("url") or "").strip()
        reg = VERIFIED_SOURCE_REGISTRY.get(url_for_ev)
        fixed["evidence_level"] = reg["evidence_label"] if reg else ""

    # 3. Fix misleading blanket bleeding severity claim
    if "misleading_severity_generalization" in codes:
        fixed["severity_distinction"] = (
            "Light spotting or mild bleeding without severe pain, clots, or dizziness still requires prompt "
            "same-day advice from a midwife, GP, Early Pregnancy Assessment Unit, or maternity triage—colour "
            "alone does not establish severity. Heavy bleeding (soaking a pad or passing clots), severe pain, "
            "dizziness/shock, or bleeding after 24 weeks requires immediate emergency care."
        )
        if _MISLEADING_BLEEDING_RE.search(str(fixed.get("summary") or "")):
            fixed["summary"] = (
                "Vaginal bleeding during pregnancy should always be assessed by a healthcare professional, "
                "but urgency depends on volume, symptoms, and pregnancy stage—light spotting needs prompt "
                "same-day clinical advice, while heavy bleeding, clots, severe pain, or shock signs require "
                "immediate emergency care."
            )
        if _MISLEADING_BLEEDING_RE.search(str(fixed.get("detail") or "")):
            fixed["detail"] = ""

    # 4. Inject missing critical safety instructions
    actions = list(fixed.get("recommended_actions") or [])
    if "missing_emergency_actions" in codes:
        actions.insert(
            0,
            "Contact your maternity triage unit, obstetrician, midwife, or local emergency services (911 / 999 / 112) immediately.",
        )
    if "missing_safe_transport" in codes:
        actions.append(
            "Call an ambulance or have someone else drive you—do not drive yourself if you are bleeding heavily, dizzy, faint, or having vision changes."
        )
    fixed["recommended_actions"] = actions

    warnings_list = list(fixed.get("warning_signs") or [])
    if "missing_shock_signs" in codes:
        warnings_list.append(
            "Signs of circulatory shock: dizziness, fainting, feeling cold or clammy, pale skin, rapid heartbeat, shortness of breath, or confusion."
        )
    if "missing_fetal_movement_warning" in codes:
        warnings_list.append(
            "Reduced, changed, or absent baby movements (especially from 24–28 weeks onward)."
        )
    fixed["warning_signs"] = warnings_list

    if "missing_expected_assessment" in codes:
        fixed["expected_assessment"] = [
            "Vital signs check (blood pressure, pulse, and signs of blood loss or shock).",
            "Blood tests (including blood group/Rh status and haemoglobin) and urine check.",
            "Ultrasound scan to check the pregnancy and placental position (a digital vaginal exam is avoided until placenta praevia is ruled out).",
            "Fetal heartbeat / CTG monitoring if you are in the second or third trimester.",
        ]

    if "missing_targeted_followups" in codes:
        target_key = (
            "non_delaying_follow_up_questions"
            if fixed.get("is_emergency")
            else "follow_up_questions"
        )
        fixed[target_key] = [
            "How many weeks pregnant are you right now?",
            "Is the bleeding light spotting or heavy (soaking a pad or passing blood clots)?",
            "Are you having abdominal/pelvic pain, one-sided pain, shoulder-tip pain, or dizziness?",
            "If you are past 24 weeks, have you noticed any decrease or change in your baby's movements?",
        ]

    # 5. Deduplicate repetitive summary/detail and list entries
    seen: set[str] = set()
    summary_str = str(fixed.get("summary") or "").strip()
    if summary_str:
        seen.add(_normalize_sentence(summary_str))
    detail_str = str(fixed.get("detail") or "").strip()
    if detail_str:
        det_norm = _normalize_sentence(detail_str)
        if det_norm in seen or (summary_str and _normalize_sentence(summary_str) in det_norm):
            fixed["detail"] = ""
        else:
            seen.add(det_norm)

    for list_key in ("recommended_actions", "precautions", "warning_signs", "when_to_seek_care"):
        if isinstance(fixed.get(list_key), list):
            fixed[list_key] = _deduplicate_list(fixed[list_key], seen)

    return fixed


def verify_and_regenerate_response(
    structured: dict,
    query: str = "",
    patient_context: dict | None = None,
    max_attempts: int = 2,
) -> tuple[dict, dict]:
    """
    Mandatory pre-display verification gate.

    Verifies every maternal healthcare response; if any violation is found, rejects and
    regenerates it until verified, prioritizing patient safety and verified clinical evidence.
    Returns (verified_structured_dict, verification_report).
    """
    current = copy.deepcopy(structured)
    regenerated = False
    all_initial_violations: list[dict[str, str]] = []

    for attempt in range(max_attempts + 1):
        report = verify_clinical_response(current, query=query, patient_context=patient_context)
        if attempt == 0:
            all_initial_violations = list(report["violations"])
        if report["passed"]:
            # Still trim repetitive summary/detail if only warnings exist
            if report["warnings"]:
                current = _regenerate_response(current, [], query, patient_context)
            current["verification_status"] = "verified"
            current["regenerated"] = regenerated
            return current, {
                "passed": True,
                "regenerated": regenerated,
                "initial_violations": all_initial_violations,
                "remaining_violations": [],
            }
        if attempt < max_attempts:
            current = _regenerate_response(current, report["violations"], query, patient_context)
            regenerated = True

    # Safe clinical fallback if regeneration still cannot satisfy all rules
    fallback_url = "https://www.cdc.gov/hearher/maternal-warning-signs/index.html"
    fb = VERIFIED_SOURCE_REGISTRY[fallback_url]
    safe_fallback = {
        "kind": "guideline",
        "priority": "emergency" if structured.get("is_emergency") else "high",
        "is_emergency": bool(structured.get("is_emergency")),
        "emergency_message": (
            "If you are experiencing urgent pregnancy symptoms, please contact your maternity triage unit "
            "or local emergency services immediately. Do not drive yourself if you feel unwell or dizzy."
        )
        if structured.get("is_emergency")
        else None,
        "title": "Verified Maternal Safety Guidance",
        "stage": structured.get("stage", "Pregnancy Care"),
        "evidence_level": fb["evidence_label"],
        "summary": (
            "To prioritize your safety and verified clinical evidence, please contact your midwife, "
            "obstetrician, or maternity triage unit directly for individualized evaluation of your symptoms."
        ),
        "recommended_actions": [
            "Contact your maternity triage unit, obstetrician, or local emergency services (911 / 999 / 112) right away for urgent symptoms.",
            "Call an ambulance or have someone drive you—do not drive yourself if you feel dizzy, faint, or unwell.",
        ],
        "clinical_references": [
            {
                "org": fb["org"],
                "title": fb["title"],
                "publication_date": fb["publication_date"],
                "url": fallback_url,
            }
        ],
        "source_org": fb["org"],
        "guideline_reference": fb["title"],
        "publication_date": fb["publication_date"],
        "source_url": fallback_url,
        "uncertainty_note": (
            "This response prioritizes patient safety over automated template completion. "
            "Please confirm all clinical decisions with a qualified obstetrician or midwife."
        ),
        "verification_status": "fallback_verified",
        "regenerated": True,
    }
    return safe_fallback, {
        "passed": False,
        "regenerated": True,
        "initial_violations": all_initial_violations,
        "remaining_violations": report["violations"],
    }
