
from memory import get_recent_missions


def find_relevant_missions(keywords, limit=20, max_results=3):
    """
    Search successful historical missions and return their full results.
    """

    normalized_keywords = [
        keyword.strip().lower()
        for keyword in keywords
        if keyword.strip()
    ]

    if not normalized_keywords:
        raise ValueError("At least one keyword is required.")

    missions = get_recent_missions(limit)
    matches = []

    for mission in missions:
        mission_id, task, status, result, created_at = mission

        if status != "success":
            continue

        searchable_text = (
            f"{task or ''}\n{result or ''}"
        ).lower()

        matched_keywords = [
            keyword
            for keyword in normalized_keywords
            if keyword in searchable_text
        ]

        if matched_keywords:
            matches.append({
                "mission_id": mission_id,
                "task": task,
                "status": status,
                "created_at": created_at,
                "result_length": len(result or ""),
                "matched_keywords": matched_keywords,
                "full_result": result or ""
            })

    matches.sort(
        key=lambda item: (
            len(item["matched_keywords"]),
            item["mission_id"]
        ),
        reverse=True
    )

    return matches[:max_results]


if __name__ == "__main__":

    print("================================")
    print("COMMANDER MEMORY RETRIEVAL TEST")
    print("================================")

    search_keywords = [
        "汽车零部件工厂",
        "视觉质检",
        "视觉检测"
    ]

    results = find_relevant_missions(search_keywords)

    for item in results:
        print("\n--------------------------------")
        print("Mission ID:", item["mission_id"])
        print("Task:", item["task"])
        print("Matched keywords:", item["matched_keywords"])
        print("Result length:", item["result_length"])
        print("Full result available:", bool(item["full_result"]))

    print("\nMemory retrieval test completed.")
