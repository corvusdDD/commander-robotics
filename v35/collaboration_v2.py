
from coordinator import TaskCoordinator
from hybrid_agents import create_hybrid_agents
from validator import validate_agent_result
from memory import initialize_database, save_mission


def run_collaboration(task):
    """
    Commander Robotics V3.0
    Research -> Coding -> Report

    Each stage uses TaskCoordinator,
    including memory retrieval, decision assessment,
    agent routing and output validation.
    """

    if not isinstance(task, str) or not task.strip():
        return {
            "success": False,
            "error": "Task must be a non-empty string."
        }

    initialize_database()

    agents = create_hybrid_agents()
    coordinator = TaskCoordinator(agents=agents)

    workflow = [
        {
            "agent": "research",
            "name": "Research Agent",
            "instruction": (
                "请研究以下任务。"
                "提供可靠的技术背景、问题分析、"
                "可行方案和需要进一步验证的事项。"
            )
        },
        {
            "agent": "coding",
            "name": "Coding Agent",
            "instruction": (
                "请编写 Python 代码。"
                "必须参考前一阶段的研究结果。"
                "提供实现方案、完整代码和测试方法。"
            )
        },
        {
            "agent": "report",
            "name": "Report Agent",
            "instruction": (
                "请生成一份完整报告。"
                "整合研究结果和代码实现结果。"
                "区分已验证事实、推测和未完成工作。"
                "不得虚构硬件部署或实际机器人运行结果。"
            )
        }
    ]

    previous_results = []
    stage_records = []

    for stage in workflow:

        previous_context = "\n\n".join(previous_results)

        stage_task = f"""
Original Mission:
{task}

Current Stage:
{stage["name"]}

Instructions:
{stage["instruction"]}

Previous Stage Results:
{previous_context}

Complete only your current stage.
Use previous results when available.
Do not invent facts or claim physical operations were executed.
"""

        print("\n" + "=" * 50)
        print("Starting:", stage["name"])
        print("=" * 50)

        result = coordinator.execute(
    stage_task,
    agent_override=stage["agent"]
)

        # Check execution status
        if result.get("status") != "success":
            return {
                "success": False,
                "failed_stage": stage["agent"],
                "stage_result": result,
                "completed_stages": stage_records
            }

        # Check actual routing
        if result.get("agent") != stage["agent"]:
            return {
                "success": False,
                "failed_stage": stage["agent"],
                "error": (
                    "Unexpected agent routing: "
                    + str(result.get("agent"))
                ),
                "stage_result": result
            }

        # Check validation
        validation = result.get("validation", {})

        if not validation.get("valid", False):
            return {
                "success": False,
                "failed_stage": stage["agent"],
                "validation": validation
            }

        output = result.get("result")

        if not isinstance(output, str) or not output.strip():
            return {
                "success": False,
                "failed_stage": stage["agent"],
                "error": "Agent returned empty output."
            }

        previous_results.append(
            f"{stage['name']} result:\n{output}"
        )

        stage_records.append({
            "agent": stage["agent"],
            "status": "success",
            "validation": validation
        })

        print(stage["name"], "completed successfully.")

    # Combine all stage results
    final_result = "\n\n".join(previous_results)

    # Final workflow validation
    final_validation = validate_agent_result({
        "agent": "collaboration",
        "status": "success",
        "result": final_result
    })

    if not final_validation["valid"]:
        return {
            "success": False,
            "error": "Final workflow validation failed.",
            "validation": final_validation
        }

    # Save one complete mission record
    mission_id = save_mission(
        task,
        "success",
        final_result
    )

    return {
        "success": True,
        "mission_id": mission_id,
        "agents_used": [
            stage["agent"] for stage in workflow
        ],
        "stages": stage_records,
        "final_result": final_result,
        "validation": final_validation
    }


if __name__ == "__main__":

    test_task = (
        "研究人工智能如何改善工业机器人协作，"
        "然后编写一个 Python 协作调度示例，"
        "最后生成完整技术报告。"
    )

    result = run_collaboration(test_task)

    print("\n" + "=" * 50)
    print("COMMANDER ROBOTICS V3.0")
    print("COLLABORATION TEST")
    print("=" * 50)

    print("Success:", result.get("success"))
    print("Mission ID:", result.get("mission_id"))
    print("Agents:", result.get("agents_used"))

    if result.get("success"):
        print("\nFinal Result:")
        print(result["final_result"])
    else:
        print("\nFailure Details:")
        print(result)
