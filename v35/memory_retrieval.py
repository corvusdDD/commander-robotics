
import re

from memory import get_recent_missions


# ==========================================
# GENERIC KEYWORDS
# ==========================================

# Words that are too general to establish relevance.
GENERIC_KEYWORDS = {
    # Chinese
    "智能",
    "系统",
    "设计",
    "工业",
    "方案",
    "技术",
    "应用",
    "研究",
    "任务",
    "实现",
    "自动化",

    # English
    "system",
    "design",
    "industrial",
    "solution",
    "technology",
    "application",
    "research",
    "task",
    "implementation",
    "automation"
}


# ==========================================
# KEYWORD MATCHING
# ==========================================

def keyword_exists(keyword, text):
    """
    Match English keywords as complete words.
    Match Chinese keywords as text fragments.

    This helps reduce accidental substring matches.
    """

    if not keyword or not text:
        return False

    if keyword.isascii():

        pattern = (
            r"(?<![a-z0-9])"
            + re.escape(keyword)
            + r"(?![a-z0-9])"
        )

        return re.search(
            pattern,
            text,
            flags=re.IGNORECASE
        ) is not None

    return keyword in text


# ==========================================
# MEMORY RETRIEVAL
# ==========================================

def find_relevant_missions(
    keywords,
    limit=30,
    max_results=3,
    min_task_matches=2,
    min_result_matches=2
):
    """
    Retrieve historical missions and distinguish:

    1. Direct task matches
    2. Potentially transferable technical experience

    Retrieval is keyword-based, not semantic search.

    Direct task matches require at least two
    matching task keywords.

    Transferable experience requires at least two
    matching keywords in the historical result.
    """

    # --------------------------------------
    # NORMALIZE KEYWORDS
    # --------------------------------------

    normalized_keywords = list(dict.fromkeys(
        keyword.strip().lower()
        for keyword in keywords
        if isinstance(keyword, str) and keyword.strip()
    ))

    useful_keywords = [
        keyword
        for keyword in normalized_keywords
        if keyword not in GENERIC_KEYWORDS
    ]

    if not useful_keywords:
        return []

    if max_results <= 0:
        return []

    # --------------------------------------
    # LOAD HISTORICAL MISSIONS
    # --------------------------------------

    missions = get_recent_missions(limit)

    matches = []

    # --------------------------------------
    # ANALYZE EACH MISSION
    # --------------------------------------

    for mission in missions:

        mission_id, task, status, result, created_at = mission

        # Only use successfully completed missions.
        if status != "success":
            continue

        task_text = (task or "").lower()
        result_text = (result or "").lower()

        # ----------------------------------
        # MATCH ORIGINAL TASK
        # ----------------------------------

        task_matches = [
            keyword
            for keyword in useful_keywords
            if keyword_exists(keyword, task_text)
        ]

        # ----------------------------------
        # MATCH HISTORICAL RESULT
        # ----------------------------------

        result_matches = [
            keyword
            for keyword in useful_keywords
            if keyword_exists(keyword, result_text)
        ]

        # ----------------------------------
        # CLASSIFY RELEVANCE
        # ----------------------------------

        if len(task_matches) >= min_task_matches:

            relevance_type = "direct_task_match"

        elif len(result_matches) >= min_result_matches:

            relevance_type = "transferable_technical_match"

        else:
            continue

        # ----------------------------------
        # CALCULATE RELEVANCE SCORE
        # ----------------------------------

        score = (
            len(task_matches) * 5
            + len(result_matches)
        )

        # ----------------------------------
        # REMOVE DUPLICATE MATCHED KEYWORDS
        # ----------------------------------

        matched_keywords = list(
            dict.fromkeys(
                task_matches + result_matches
            )
        )

        # ----------------------------------
        # STORE MATCHED MISSION
        # ----------------------------------

        matches.append({

            "mission_id": mission_id,

            "task": task,

            "status": status,

            "created_at": created_at,

            "result_length": len(result or ""),

            "task_matches": task_matches,

            "result_matches": result_matches,

            "matched_keywords": matched_keywords,

            "relevance_type": relevance_type,

            "score": score,

            "full_result": result or ""

        })

    # --------------------------------------
    # RANK HISTORICAL MISSIONS
    # --------------------------------------

    matches.sort(
        key=lambda item: (
            1 if item["relevance_type"] == "direct_task_match" else 0,
            item["score"],
            item["mission_id"]
        ),
        reverse=True
    )

    return matches[:max_results]
