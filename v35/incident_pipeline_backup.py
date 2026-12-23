
from local_engine import LocalAIEngine
from validator import validate_incident_data
from incident_rules import analyze_incident


def run_incident_pipeline():

    print("================================")
    print("COMMANDER INCIDENT PIPELINE")
    print("================================")

    # 1. Trusted input
    expected = {
        "area": "Zone 3",
        "temperature_c": 85,
        "normal_min_c": 20,
        "normal_max_c": 60
    }

    # 2. Initialize local AI
    engine = LocalAIEngine()

    task = """
    Extract the industrial monitoring data below.

    Area: Zone 3
    Temperature: 85 Celsius
    Normal minimum: 20 Celsius
    Normal maximum: 60 Celsius

    Return a JSON object with:
    area, temperature_c, normal_min_c,
    normal_max_c, requires_human_approval.

    Preserve all numerical values exactly.
    Do not classify the temperature as safe or unsafe.
    Set requires_human_approval to true.
    """

    # 3. AI extraction
    print("\n[1] Calling Qwen AI...")

    ai_result = engine.generate(task)

    print("\nAI DATA:")
    print(ai_result)

    # 4. Independent validation
    print("\n[2] Validating AI data...")

    validation = validate_incident_data(
        ai_result,
        expected=expected
    )

    print("VALIDATION:")
    print(validation)

    if not validation["valid"]:
        print("\nPIPELINE REJECTED")
        print("Reason: AI data failed validation.")
        return

    # 5. Deterministic incident analysis
    print("\n[3] Running incident rules...")

    incident = analyze_incident(ai_result)

    print("INCIDENT ANALYSIS:")
    print(incident)

    # 6. Generate final report
    print("\n[4] COMMANDER FINAL REPORT")
    print("--------------------------------")

    print("Area:", ai_result["area"])
    print("Temperature:", ai_result["temperature_c"], "C")
    print(
        "Normal range:",
        ai_result["normal_min_c"],
        "-",
        ai_result["normal_max_c"],
        "C"
    )

    print("Incident status:", incident["status"])
    print("Message:", incident["message"])
    print(
        "Human review required:",
        incident["requires_human_review"]
    )

    print("--------------------------------")
    print("INCIDENT PIPELINE COMPLETED")


if __name__ == "__main__":
    try:
        run_incident_pipeline()
    except Exception as error:
        print("\nPIPELINE ERROR:")
        print(error)
