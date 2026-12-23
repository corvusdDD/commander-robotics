
from memory import get_recent_missions

print("================================")
print("COMMANDER MEMORY CHECK")
print("================================")

missions = get_recent_missions(5)

if not missions:
    print("No mission records found.")

else:
    for mission in missions:
        mission_id, task, status, result, created_at = mission

        print("\n--------------------------------")
        print("Mission ID:", mission_id)
        print("Task:", task)
        print("Status:", status)
        print("Created:", created_at)
        print("Result length:", len(result or ""))

print("\nMemory check completed.")
