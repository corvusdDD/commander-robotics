
from coordinator import TaskCoordinator
from hybrid_agents import create_hybrid_agents


def main():

    print("================================")
    print("COMMANDER V3.6 COORDINATOR TEST")
    print("================================")

    agents = create_hybrid_agents()
    commander = TaskCoordinator(agents)

    # Test 1: Research routing
    print("\nTEST 1: Research Routing")

    research = commander.execute(
        "Research industrial robot automation."
    )

    print("Agent:", research["agent"])
    print("Status:", research["status"])
    print("Validation:", research["validation"])

    # Test 2: General routing
    print("\nTEST 2: General Routing")

    general = commander.execute(
        "Explain what an industrial robot is."
    )

    print("Agent:", general["agent"])
    print("Status:", general["status"])
    print("Validation:", general["validation"])

    # Test 3: Incident routing
    print("\nTEST 3: Incident Routing")

    trusted_data = {
        "area": "Zone 3",
        "temperature_c": 85,
        "normal_min_c": 20,
        "normal_max_c": 60
    }

    incident = commander.execute(
        "Analyze industrial temperature incident.",
        incident_data=trusted_data
    )

    print("Agent:", incident["agent"])
    print("Status:", incident["status"])
    print("Validation:", incident["validation"])
    print("Incident:", incident.get("incident"))

    # Test 4: Missing trusted data
    print("\nTEST 4: Missing Incident Data")

    rejected = commander.execute(
        "Analyze industrial temperature incident."
    )

    print("Agent:", rejected["agent"])
    print("Status:", rejected["status"])
    print("Validation:", rejected["validation"])

    # Final checks
    checks = [
        research["agent"] == "research"
        and research["status"] == "success",

        general["agent"] == "general"
        and general["status"] == "success",

        incident["agent"] == "incident"
        and incident["status"] == "success"
        and incident.get("incident", {}).get("status")
        == "ABNORMAL_HIGH",

        rejected["status"] == "failed"
        and not rejected["validation"]["valid"]
    ]

    print("\n================================")
    print("V3.6 TEST SUMMARY")
    print("================================")

    print("Research:", checks[0])
    print("General:", checks[1])
    print("Incident:", checks[2])
    print("Missing Data Rejection:", checks[3])

    if all(checks):
        print("\nCOMMANDER V3.6 TEST PASSED")
    else:
        print("\nCOMMANDER V3.6 TEST FAILED")


if __name__ == "__main__":
    main()
