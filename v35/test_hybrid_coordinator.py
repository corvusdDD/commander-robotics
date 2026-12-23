
from coordinator import TaskCoordinator
from hybrid_agents import create_hybrid_agents


def show_result(name, result):

    print("\n================================")
    print(name)
    print("================================")

    print("Selected Agent:", result.get("agent"))
    print("Status:", result.get("status"))
    print("Validation:", result.get("validation"))
    print("Result:")
    print(result.get("result"))


def main():

    print("COMMANDER HYBRID COORDINATOR TEST")

    agents = create_hybrid_agents()
    commander = TaskCoordinator(agents)

    # Test 1: DeepSeek route
    print("\nTEST 1: DeepSeek Research Agent")

    research_result = commander.execute(
        "Research industrial robot automation."
    )

    show_result("DEEPSEEK RESULT", research_result)

    # Test 2: Local Qwen route
    print("\nTEST 2: Local Qwen General Agent")

    local_result = commander.execute(
        "Analyze the following data: "
        "Zone 3 temperature is 85 Celsius."
    )

    show_result("QWEN RESULT", local_result)

    # Final checks
    deepseek_passed = (
        research_result.get("agent") == "research"
        and research_result.get("status") == "success"
        and research_result.get("validation", {}).get("valid")
    )

    qwen_passed = (
        local_result.get("agent") == "general"
        and local_result.get("status") == "success"
        and local_result.get("validation", {}).get("valid")
    )

    print("\n================================")
    print("HYBRID COORDINATOR SUMMARY")
    print("================================")

    print("DeepSeek:", deepseek_passed)
    print("Qwen:", qwen_passed)

    if deepseek_passed and qwen_passed:
        print("\nHYBRID COORDINATOR TEST PASSED")
    else:
        print("\nHYBRID COORDINATOR TEST FAILED")


if __name__ == "__main__":
    main()
