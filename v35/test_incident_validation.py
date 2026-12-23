
from local_engine import LocalAIEngine
from validator import validate_incident_data


def main():

    print("COMMANDER INCIDENT VALIDATION TEST")

    engine = LocalAIEngine()

    # Trusted data supplied by the operator
    expected = {
        "area": "Zone 3",
        "temperature_c": 85,
        "normal_min_c": 20,
        "normal_max_c": 60
    }

    task = """
Extract the following industrial monitoring data.

Area: Zone 3
Temperature: 85 Celsius
Normal minimum: 20 Celsius
Normal maximum: 60 Celsius

Return ONLY a JSON object with these exact fields:
{
    "area": "Zone 3",
    "temperature_c": 85,
    "normal_min_c": 20,
    "normal_max_c": 60,
    "requires_human_approval": true
}

Important:
- Preserve all numerical values exactly.
- Do not change 85 to another number.
- Do not classify the temperature as normal or safe.
- Human approval must be required.
"""

    print("\nCalling local Qwen engine...")

    try:
        ai_result = engine.generate(task)

        print("\nAI RESULT:")
        print(ai_result)

        print("\nRunning independent validation...")

        validation = validate_incident_data(
            ai_result,
            expected=expected
        )

        print("\nVALIDATION RESULT:")
        print(validation)

        if validation["valid"]:
            print("\nINCIDENT VALIDATION TEST PASSED")
        else:
            print("\nINCIDENT VALIDATION TEST REJECTED AI OUTPUT")

    except Exception as error:
        print("\nTEST ERROR:")
        print(error)


if __name__ == "__main__":
    main()
