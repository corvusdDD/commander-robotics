
import jieba.posseg as pseg

from memory_retrieval import find_relevant_missions
from experience_evaluation import evaluate_mission


# -----------------------------------------
# KEYWORD EXTRACTION
# -----------------------------------------

STOP_WORDS = {
    "设计", "一个", "使用", "进行", "通过",
    "系统", "任务", "方案", "实现", "相关",
    "如何", "研究", "分析", "以及", "并且",
    "可以", "能够", "对于", "其中",
    "produce", "final", "report", "create",
    "develop", "using", "based", "identify",
    "explain", "propose", "comprehensive",
    "the", "and", "for", "with", "from",
    "this", "that", "how", "can", "into""research", "improve", "in", "an",
    "how", "can", "produce", "final",
    "comprehensive", "identify", "explain",
    "propose", "practical", "historical",
    "mission", "memory"
}


def extract_task_keywords(task, max_keywords=10):

    if not task or not task.strip():
        return []

    keywords = []
    seen = set()

    for word, flag in pseg.cut(task):

        word = word.strip()
        normalized = word.lower()

        if len(word) < 2:
            continue

        if normalized in STOP_WORDS:
            continue

        if not flag.startswith(("n", "v", "eng")):
            continue

        if normalized not in seen:
            keywords.append(normalized)
            seen.add(normalized)

        if len(keywords) >= max_keywords:
            break

    return keywords


# -----------------------------------------
# EXPERIENCE EVALUATION
# -----------------------------------------

def build_evaluation_context(mission):

    evaluation = evaluate_mission(mission)

    evaluation_notes = "\n".join(
        f"- {note}"
        for note in evaluation.get("notes", [])
    )

    return f"""
Experience Evaluation:

Mission Status:
{evaluation.get('mission_status', 'unknown')}

Agent Output Validation:
{evaluation.get('agent_output_validation', 'not_available')}

Estimated Figures:
{evaluation.get('contains_estimated_figures', False)}

Unverified Claims:
{evaluation.get('contains_unverified_claims', False)}

Proposed Work:
{evaluation.get('contains_proposed_work', False)}

Deployment Evidence:
{evaluation.get('deployment_evidence', 'not_stated')}

Reuse Recommendation:
{evaluation.get('reuse_recommendation', 'cautious_reference_only')}

Evaluation Notes:
{evaluation_notes}
"""


# -----------------------------------------
# BUILD HISTORICAL MEMORY CONTEXT
# -----------------------------------------

def build_memory_context(
    task,
    max_results=3,
    max_chars_per_mission=2500
):

    if not task or not task.strip():
        return "No valid task provided."

    print("[Memory] Retrieving historical missions...")

    keywords = extract_task_keywords(task)

    if not keywords:
        return "No useful task keywords found."

    missions = find_relevant_missions(
        keywords,
        limit=30,
        max_results=max_results
    )

    if not missions:
        print("[Memory] No relevant historical missions found.")
        return "No relevant historical missions found."

    print("[Memory] Relevant historical memory found.")

    context_parts = []

    for mission in missions:

        mission_id = mission.get("mission_id", "unknown")
        original_task = mission.get("task", "")
        relevance_type = mission.get(
            "relevance_type",
            "unknown"
        )

        matched_keywords = mission.get(
            "matched_keywords",
            []
        )

        full_result = mission.get("full_result", "")

        # ---------------------------------
        # EVALUATE HISTORICAL EXPERIENCE
        # ---------------------------------

        try:
            evaluation_context = build_evaluation_context(
                mission
            )

        except Exception as error:

            evaluation_context = f"""
Experience Evaluation:
Unavailable

Reason:
{error}

Reuse Recommendation:
cautious_reference_only
"""

        # ---------------------------------
        # CLASSIFY RELEVANCE
        # ---------------------------------

        if relevance_type == "direct_task_match":

            relevance_label = "Direct Task Match"

        else:

            relevance_label = (
                "Potentially Transferable Technical Experience"
            )

        # ---------------------------------
        # LIMIT HISTORICAL RESULT LENGTH
        # ---------------------------------

        excerpt = full_result[:max_chars_per_mission]

        if len(full_result) > max_chars_per_mission:

            excerpt += (
                "\n[Historical result excerpt truncated.]"
            )

        # ---------------------------------
        # BUILD MEMORY RECORD
        # ---------------------------------

        context_parts.append(
            f"""
Historical Mission ID:
{mission_id}

Original Task:
{original_task}

Relevance Classification:
{relevance_label}

Matched Keywords:
{matched_keywords}

{evaluation_context}

Historical Result Excerpt:
{excerpt}
"""
        )

    return "\n\n".join(context_parts)


# -----------------------------------------
# STANDALONE TEST
# -----------------------------------------

if __name__ == "__main__":

    print("===================================")
    print("COMMANDER MEMORY CONTEXT TEST")
    print("===================================")

    test_task = (
        "Research how AI can improve quality inspection "
        "in an automotive parts factory. "
        "Produce a final report."
    )

    print("\nExtracted Keywords:")

    keywords = extract_task_keywords(test_task)

    print(keywords)

    print("\nMemory Context:")

    context = build_memory_context(test_task)

    print(context)

    print("\nTotal Context Characters:", len(context))

    print("\nMemory context test completed.")
