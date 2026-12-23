
import ast
import re


# ==========================================
# EXPERIENCE EVALUATION ENGINE V1.0
# ==========================================

UNVERIFIED_PATTERNS = [
    "not verified",
    "not yet verified",
    "unverified",
    "not tested",
    "untested",
    "not deployed",
    "no deployment",
    "not executed",
    "not run",
    "尚未验证",
    "未经验证",
    "尚未测试",
    "未部署"
]

ESTIMATE_PATTERNS = [
    "estimate",
    "estimated",
    "industry-practice",
    "typical benefit",
    "historical estimate",
    "industry estimate",
    "行业估算",
    "历史估计"
]

PROPOSAL_PATTERNS = [
    "proposed",
    "proposal",
    "illustrative",
    "placeholder",
    "assumed",
    "not yet implemented",
    "建议方案",
    "示例代码",
    "尚未实现"
]

NO_DEPLOYMENT_PATTERNS = [
    "no factory deployment",
    "no deployment evidence",
    "not deployed",
    "not yet deployed",
    "no physical robot",
    "no industrial deployment",
    "未进行工厂部署",
    "没有实际部署"
]


# ==========================================
# EXTRACT STORED RESULT
# ==========================================

def extract_result_content(full_result):

    if not isinstance(full_result, str):
        return "", None

    try:
        data = ast.literal_eval(full_result)

        if isinstance(data, dict):

            return (
                str(data.get("result", "")),
                data
            )

    except (ValueError, SyntaxError):
        pass

    return full_result, None


# ==========================================
# TEXT PATTERN DETECTION
# ==========================================

def contains_patterns(text, patterns):

    text = text.lower()

    return [
        pattern
        for pattern in patterns
        if pattern.lower() in text
    ]


# ==========================================
# EVALUATE HISTORICAL MISSION
# ==========================================

def evaluate_mission(mission):

    full_result = mission.get("full_result", "")

    report_text, stored_data = extract_result_content(
        full_result
    )

    # --------------------------------------
    # MISSION STATUS
    # --------------------------------------

    mission_status = mission.get(
        "status",
        "unknown"
    )

    # --------------------------------------
    # SOFTWARE OUTPUT VALIDATION
    # --------------------------------------

    validation_status = "not_available"

    if isinstance(stored_data, dict):

        validation = stored_data.get("validation", {})

        if isinstance(validation, dict):

            if validation.get("valid") is True:
                validation_status = "passed"

            elif validation.get("valid") is False:
                validation_status = "failed"

    # --------------------------------------
    # IDENTIFY UNCERTAINTY
    # --------------------------------------

    unverified_items = contains_patterns(
        report_text,
        UNVERIFIED_PATTERNS
    )

    estimated_items = contains_patterns(
        report_text,
        ESTIMATE_PATTERNS
    )

    proposed_items = contains_patterns(
        report_text,
        PROPOSAL_PATTERNS
    )

    deployment_warnings = contains_patterns(
        report_text,
        NO_DEPLOYMENT_PATTERNS
    )

    # --------------------------------------
    # EVIDENCE CLASSIFICATION
    # --------------------------------------

    notes = []

    if mission_status != "success":

        notes.append(
            "Historical mission was not recorded as successful."
        )

    if validation_status == "passed":

        notes.append(
            "Agent output passed software validation. "
            "This does not establish factual accuracy."
        )

    elif validation_status == "failed":

        notes.append(
            "Stored agent output failed software validation."
        )

    if estimated_items:

        notes.append(
            "Historical report contains estimated figures. "
            "They require independent verification."
        )

    if unverified_items:

        notes.append(
            "Historical report explicitly identifies "
            "unverified information."
        )

    if proposed_items:

        notes.append(
            "Historical report contains proposed or "
            "illustrative solutions."
        )

    if deployment_warnings:

        notes.append(
            "Historical report explicitly indicates "
            "missing deployment evidence."
        )

    if not notes:

        notes.append(
            "Insufficient evidence for an automatic "
            "reliability conclusion. Human review is required."
        )

    # --------------------------------------
    # REUSE RECOMMENDATION
    # --------------------------------------

    reuse_recommendation = (
        "cautious_reference_only"
        if (
            estimated_items
            or unverified_items
            or proposed_items
            or deployment_warnings
            or mission_status != "success"
        )
        else "requires_human_review"
    )

    # --------------------------------------
    # RETURN EVALUATION
    # --------------------------------------

    return {

        "mission_id": mission.get("mission_id"),

        "relevance_type": mission.get(
            "relevance_type",
            "unknown"
        ),

        "mission_status": mission_status,

        "agent_output_validation": validation_status,

        "contains_estimated_figures": bool(
            estimated_items
        ),

        "contains_unverified_claims": bool(
            unverified_items
        ),

        "contains_proposed_work": bool(
            proposed_items
        ),

        "deployment_evidence": (
            "explicitly_not_verified"
            if deployment_warnings
            else "not_stated"
        ),

        "reuse_recommendation": reuse_recommendation,

        "notes": notes
    }
