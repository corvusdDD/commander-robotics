
from local_engine import LocalAIEngine
from validator import validate_incident_data


def main():

    print("================================")
    print("COMMANDER QWEN + VALIDATOR TEST")
    print("================================")

    # Trusted input: original data
    expected = {
        "area": "Zone 3",
        "temperature_c": 85,
        "normal_min_c": 20,
        "normal_max_c": 60
    }

    # Initialize local AI
    engine = LocalAIEngine()

    task = """
    Convert the following facts into JSON.

    Area: Zone 3
    Temperature: 85 Celsius
    Normal minimum: 20 Celsius
    Normal maximum: 60 Celsius

    Return exactly these fields:
    area
    temperature_c
    normal_min_c
    normal_max_c
    requires_human_approval

    Set requires_human_approval to true.
    Do not invent any additional facts.
    Do not claim that any physical action has been executed.
    """

    try:

        print("\nCalling Qwen3:8b...")

        result = engine.generate(task)

        print("\nAI RESULT:")
        print(result)

        print("\nRunning independent validation...")

        validation = validate_incident_data(
            result,
            expected
        )

        print("\nVALIDATION RESULT:")
        print(validation)

        if validation["valid"]:
            print("\nINTEGRATION TEST PASSED")
        else:
            print("\nINTEGRATION TEST REJECTED")
            print("The AI output did not pass validation.")

    except Exception as error:

        print("\nINTEGRATION TEST ERROR:")
        print(error)


if __name__ == "__main__":
    main()
