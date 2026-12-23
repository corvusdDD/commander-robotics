from openai import OpenAI
from dotenv import load_dotenv
import os
import json

# =====================================
# 1. INITIALIZATION
# =====================================

load_dotenv()

api_key = os.getenv("DEEPSEEK_API_KEY")

if not api_key:
    raise ValueError("API key not found. Check .env")

client = OpenAI(
    api_key=api_key,
    base_url="https://api.deepseek.com"
)

AGENTS = {
    "planning": {
        "name": "Planning Agent",
        "role": "Break the task into clear and ordered steps."
    },
    "research": {
        "name": "Research Agent",
        "role": "Analyze technical requirements and assumptions."
    },
    "execution": {
        "name": "Execution Agent",
        "role": "Design practical implementation procedures."
    },
    "safety": {
        "name": "Safety Agent",
        "role": "Identify hazards, safeguards and verification."
    }
}


# =====================================
# 2. AI TASK ANALYZER
# =====================================

def analyze_task(task):

    print("\n[Commander] Analyzing mission...")

    response = client.chat.completions.create(
        model="deepseek-chat",
        messages=[
            {
                "role": "system",
                "content": """
You are a task scheduling engine.

Select only the necessary agents from:
planning, research, execution, safety.

Rules:
- planning: needed for multi-step tasks.
- research: needed for technical analysis.
- execution: needed for implementation planning.
- safety: mandatory for industrial, physical,
  machinery or robot-related tasks.

Return ONLY valid JSON in this format:

{
  "mission_type": "industrial",
  "agents": ["planning", "execution", "safety"],
  "reason": "Explain the selection",
  "order": ["planning", "execution", "safety"]
}
"""
            },
            {
                "role": "user",
                "content": task
            }
        ],
        response_format={"type": "json_object"}
    )

    return json.loads(
        response.choices[0].message.content
    )


# =====================================
# 3. PLAN VALIDATION
# =====================================

def validate_plan(plan):

    if not isinstance(plan, dict):
        raise ValueError("Invalid plan.")

    selected = plan.get("agents")
    order = plan.get("order")

    if not isinstance(selected, list) or not selected:
        raise ValueError("No valid agents selected.")

    if not isinstance(order, list):
        raise ValueError("Invalid execution order.")

    allowed = set(AGENTS.keys())

    if len(selected) != len(set(selected)):
        raise ValueError("Duplicate agents detected.")

    if not all(
        isinstance(agent, str) and agent in allowed
        for agent in selected
    ):
        raise ValueError("Unknown agent detected.")

    if len(order) != len(set(order)):
        raise ValueError("Duplicate agents in execution order.")

    if set(order) != set(selected):
        raise ValueError("Order does not match selected agents.")

    mission_type = plan.get("mission_type")

    if not isinstance(mission_type, str) or not mission_type.strip():
        raise ValueError("Invalid mission type.")

    reason = plan.get("reason")

    if not isinstance(reason, str) or not reason.strip():
        raise ValueError("Missing scheduling reason.")

    # Industrial and physical tasks require safety review.
    physical_keywords = [
        "robot", "industrial", "factory",
        "machine", "production line",
        "搬运", "机器人", "工厂", "机械",
        "生产线", "设备", "自动化"
    ]

    if any(word in mission_type.lower() for word in
           ["industrial", "physical", "robot"]):
        selected.append("safety")

    # Check task text separately in the scheduler.
    return plan


# =====================================
# 4. AGENT EXECUTION
# =====================================

def run_agent(agent_id, task, retry=1):

    agent = AGENTS[agent_id]

    print(f"\n[{agent['name']}] Working...")

    for attempt in range(retry + 1):

        try:
            response = client.chat.completions.create(
                model="deepseek-chat",
                messages=[
                    {
                        "role": "system",
                        "content": agent["role"]
                    },
                    {
                        "role": "user",
                        "content": task
                    }
                ]
            )

            result = response.choices[0].message.content

            if not result or not result.strip():
                raise ValueError("Empty response.")

            return {
                "status": "success",
                "agent": agent_id,
                "result": result
            }

        except Exception as error:

            print(
                f"[Warning] Attempt {attempt + 1} failed: {error}"
            )

    return {
        "status": "failed",
        "agent": agent_id,
        "result": "Agent failed after retry."
    }


# =====================================
# 5. DYNAMIC SCHEDULER
# =====================================

def commander(task):

    plan = analyze_task(task)

    # Detect physical tasks independently.
    physical_keywords = [
        "robot", "industrial", "factory",
        "machine", "production line",
        "搬运", "机器人", "工厂", "机械",
        "生产线", "设备", "自动化"
    ]

    is_physical = any(
        word in task.lower()
        for word in physical_keywords
    )

    if is_physical:
        if "safety" not in plan["agents"]:
            plan["agents"].append("safety")

        if "safety" not in plan["order"]:
            plan["order"].append("safety")

    validate_plan(plan)

    print("\n================================")
    print(" COMMANDER ROBOTICS V3.0")
    print("================================")

    print("\nMission type:", plan["mission_type"])
    print("Reason:", plan["reason"])

    print("\nSelected agents:")

    for agent_id in plan["order"]:
        print("-", AGENTS[agent_id]["name"])

    results = []

    for agent_id in plan["order"]:

        result = run_agent(agent_id, task)

        results.append(result)

        if result["status"] == "failed":
            print(
                f"\n[Commander] Warning: {agent_id} failed."
            )

    print("\n========== FINAL REPORT ==========")

    for result in results:

        print(f"\n[{result['agent'].upper()}]")
        print("Status:", result["status"])
        print(result["result"])

    print("\n========== MISSION COMPLETE ==========")


# =====================================
# 6. MAIN PROGRAM
# =====================================

if __name__ == "__main__":

    print("\nCOMMANDER ROBOTICS V3.0")

    task = input("\nEnter your mission: ")

    if task.strip():
        commander(task)
    else:
        print("Mission cannot be empty.")