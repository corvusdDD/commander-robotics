
from coordinator import TaskCoordinator
from hybrid_agents import create_hybrid_agents


def main():

    print("COMMANDER ROUTING SYSTEM TEST")

    agents = create_hybrid_agents()
    commander = TaskCoordinator(agents)

    test_cases = [
        ("Research industrial robotics", "research"),
        ("分析工业机器人市场", "research"),
        ("Write Python code", "coding"),
        ("编程实现任务调度", "coding"),
        ("Generate an industrial report", "report"),
        ("生成工业报告", "report"),
        ("Explain artificial intelligence", "general"),
        ("分析工业温度异常", "incident"),
        ("Analyze temperature anomaly", "incident")
    ]

    passed = 0

    for task, expected in test_cases:

        actual = commander.analyze_task(task)

        success = actual == expected

        if success:
            passed += 1

        print("\nTask:", task)
        print("Expected:", expected)
        print("Actual:", actual)
        print("Result:", "PASS" if success else "FAIL")

    print("\n================================")
    print("ROUTING TEST SUMMARY")
    print("================================")

    print("Passed:", passed, "/", len(test_cases))

    if passed == len(test_cases):
        print("ALL ROUTING TESTS PASSED")
    else:
        print("ROUTING TEST FAILED")


if __name__ == "__main__":
    main()
