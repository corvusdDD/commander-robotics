
"""
COMMANDER ROBOTICS V3.0
Intelligent Decision Engine V1.0

Purpose:
1. Retrieve relevant historical missions.
2. Evaluate historical mission reliability.
3. Distinguish reusable experience from uncertain information.
4. Generate a cautious, traceable decision report.

This module does not control physical robots.
"""

from typing import Any, Dict, List
import re

from memory_retrieval import find_relevant_missions
from experience_evaluation import evaluate_mission


STOP_WORDS = {
    "任务", "系统", "进行", "实现", "设计", "使用",
    "分析", "研究", "一个", "这个", "那个",
    "the", "and", "for", "with", "from", "this",
    "that", "how", "what", "write", "create"
}


def extract_keywords(task: str) -> List[str]:
    """Extract useful keywords from a task."""
    try:
        import jieba.posseg as pseg

        words = [
            word.strip().lower()
            for word, flag in pseg.cut(task)
            if len(word.strip()) >= 2
            and flag not in ("x", "uj", "ul", "e")
        ]

    except ImportError:
        words = re.findall(r"[a-zA-Z0-9_]+|[\u4e00-\u9fff]{2,}", task.lower())

    result = []
    for word in words:
        if word not in STOP_WORDS and word not in result:
            result.append(word)

    return result[:20]


def _get_evaluation(mission: Dict[str, Any]) -> Dict[str, Any]:
    """Evaluate a retrieved historical mission safely."""
    try:
        result = evaluate_mission(mission)

        if isinstance(result, dict):
            return result

        return {
            "reuse_recommendation": "cautious_reference_only",
            "notes": ["Evaluation returned an unexpected data format."]
        }

    except Exception as exc:
        return {
            "reuse_recommendation": "do_not_reuse",
            "notes": [f"Evaluation failed: {exc}"]
        }


def _make_decision(
    mission: Dict[str, Any],
    evaluation: Dict[str, Any]
) -> Dict[str, Any]:
    """Determine how historical experience may be reused."""

    status = str(mission.get("status", "")).lower()
    recommendation = str(
        evaluation.get(
            "reuse_recommendation",
            "cautious_reference_only"
        )
    ).lower()

    if status != "success":
        decision = "do_not_reuse"
        reason = "Historical mission was not marked successful."

    elif recommendation in ("do_not_reuse", "reject", "unsafe"):
        decision = "do_not_reuse"
        reason = "Experience evaluation does not permit reuse."

    else:
        decision = "cautious_reference_only"
        reason = (
            "May be used as a reference, but must not be treated "
            "as verified evidence for the current task."
        )

    return {
        "mission_id": mission.get("mission_id", mission.get("id")),
        "task": mission.get("task", ""),
        "status": status,
        "relevance_type": mission.get("relevance_type", "unknown"),
        "score": mission.get("score", 0),
        "decision": decision,
        "reason": reason,
        "evaluation": evaluation
    }


def assess_task(
    task: str,
    max_results: int = 3
) -> Dict[str, Any]:
    """
    Retrieve and assess historical experience for a new task.
    """

    if not isinstance(task, str) or not task.strip():
        raise ValueError("Task must be a non-empty string.")

    keywords = extract_keywords(task)

    if not keywords:
        return {
            "status": "success",
            "task": task,
            "keywords": [],
            "historical_missions": [],
            "decision_summary": "No useful keywords were extracted."
        }

    missions = find_relevant_missions(
        keywords,
        limit=30,
        max_results=max_results,
        min_result_matches=2
    )

    decisions = []

    for mission in missions:
        evaluation = _get_evaluation(mission)
        decision = _make_decision(mission, evaluation)
        decisions.append(decision)

    reusable = [
        item for item in decisions
        if item["decision"] == "cautious_reference_only"
    ]

    blocked = [
        item for item in decisions
        if item["decision"] == "do_not_reuse"
    ]

    if not decisions:
        summary = "No relevant historical missions were found."

    elif reusable:
        summary = (
            f"{len(reusable)} historical mission(s) may be used "
            "as cautious references. Verification is still required."
        )

    else:
        summary = (
            "Historical missions were found, but none are approved "
            "for reference."
        )

    return {
        "status": "success",
        "task": task,
        "keywords": keywords,
        "total_found": len(decisions),
        "cautious_references": len(reusable),
        "blocked_missions": len(blocked),
        "historical_missions": decisions,
        "decision_summary": summary
    }


def build_decision_context(report: Dict[str, Any]) -> str:
    """Format the decision report for an AI agent."""

    lines = [
        "COMMANDER INTELLIGENT DECISION ENGINE",
        "Historical Experience Assessment",
        "",
        f"Current Task: {report.get('task', '')}",
        f"Decision Summary: {report.get('decision_summary', '')}",
        "",
        "IMPORTANT: Historical information is not automatically "
        "verified evidence."
    ]

    for item in report.get("historical_missions", []):
        lines.extend([
            "",
            f"Mission ID: {item.get('mission_id')}",
            f"Historical Task: {item.get('task')}",
            f"Status: {item.get('status')}",
            f"Relevance: {item.get('relevance_type')}",
            f"Reuse Decision: {item.get('decision')}",
            f"Reason: {item.get('reason')}"
        ])

        evaluation = item.get("evaluation", {})

        for field in (
            "agent_output_validation",
            "contains_estimated_figures",
            "contains_unverified_claims",
            "contains_proposed_work",
            "deployment_evidence",
            "reuse_recommendation",
            "notes"
        ):
            if field in evaluation:
                lines.append(f"{field}: {evaluation[field]}")

    return "\n".join(lines)


if __name__ == "__main__":
    test_task = (
        "Research how AI can improve quality inspection "
        "in an automotive parts factory."
    )

    result = assess_task(test_task)

    print("=" * 60)
    print("COMMANDER INTELLIGENT DECISION ENGINE V1.0")
    print("=" * 60)
    print("Task:", result["task"])
    print("Keywords:", result["keywords"])
    print("Historical missions found:", result.get("total_found", 0))
    print("Cautious references:", result.get("cautious_references", 0))
    print("Blocked missions:", result.get("blocked_missions", 0))
    print()
    print(result["decision_summary"])
    print()
    print(build_decision_context(result))
