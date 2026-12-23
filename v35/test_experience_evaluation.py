
from memory_context import extract_task_keywords
from memory_retrieval import find_relevant_missions
from experience_evaluation import evaluate_mission


test_task = (
    "Build a sensor anomaly detection and edge inference "
    "module for a warehouse mobile robot monitoring system."
)

print("======================================")
print("COMMANDER EXPERIENCE EVALUATION TEST")
print("======================================")

keywords = extract_task_keywords(test_task)

missions = find_relevant_missions(
    keywords,
    limit=30,
    max_results=3
)

if not missions:

    print("No relevant historical missions found.")

else:

    for mission in missions:

        evaluation = evaluate_mission(mission)

        print("\nMission ID:", evaluation["mission_id"])

        print(
            "Relevance:",
            evaluation["relevance_type"]
        )

        print(
            "Mission Status:",
            evaluation["mission_status"]
        )

        print(
            "Agent Validation:",
            evaluation["agent_output_validation"]
        )

        print(
            "Estimated Figures:",
            evaluation["contains_estimated_figures"]
        )

        print(
            "Unverified Claims:",
            evaluation["contains_unverified_claims"]
        )

        print(
            "Proposed Work:",
            evaluation["contains_proposed_work"]
        )

        print(
            "Deployment Evidence:",
            evaluation["deployment_evidence"]
        )

        print(
            "Reuse Recommendation:",
            evaluation["reuse_recommendation"]
        )

        print("Evaluation Notes:")

        for note in evaluation["notes"]:
            print("-", note)

print("\n======================================")
print("EXPERIENCE EVALUATION TEST COMPLETED")
print("======================================")
