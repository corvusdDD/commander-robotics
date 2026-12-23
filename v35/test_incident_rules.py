
from incident_rules import analyze_incident


def main():

    print("COMMANDER INCIDENT RULES TEST")

    test_cases = [
        ("Below minimum", 19, "ABNORMAL_LOW"),
        ("At minimum", 20, "WITHIN_RANGE"),
        ("Normal temperature", 45, "WITHIN_RANGE"),
        ("At maximum", 60, "WITHIN_RANGE"),
        ("Above maximum", 61, "ABNORMAL_HIGH"),
        ("High temperature", 85, "ABNORMAL_HIGH")
    ]

    passed = 0

    for name, temperature, expected_status in test_cases:

        data = {
            "area": "Zone 3",
            "temperature_c": temperature,
            "normal_min_c": 20,
            "normal_max_c": 60
        }

        result = analyze_incident(data)

        actual_status = result["status"]

        success = actual_status == expected_status

        if success:
            passed += 1

        print("\nTest:", name)
        print("Temperature:", temperature)
        print("Expected:", expected_status)
        print("Actual:", actual_status)
        print("Result:", "PASS" if success else "FAIL")

    print("\n================================")
    print("TEST SUMMARY")
    print("Passed:", passed, "/", len(test_cases))

    if passed == len(test_cases):
        print("ALL INCIDENT RULE TESTS PASSED")
    else:
        print("SOME TESTS FAILED")


if __name__ == "__main__":
    main()
