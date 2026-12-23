
from local_engine import LocalAIEngine
from validator import validate_incident_data
from incident_rules import analyze_incident


def run_incident_pipeline(expected):

    # 1. Check trusted input
    required_fields = [
        "area",
        "temperature_c",
        "normal_min_c",
        "normal_max_c"
    ]

    if not isinstance(expected, dict):
        raise ValueError("Trusted input must be a dictionary.")

    for field in required_fields:
        if field not in expected:
            raise ValueError(f"Missing trusted field: {field}")

    # 2. Initialize local AI
    engine = LocalAIEngine()

    task = f"""
Extract the following industrial monitoring data.

Area: {expected["area"]}
Temperature: {expected["temperature_c"]} Celsius
Normal minimum: {expected["normal_min_c"]} Celsius
Normal maximum: {expected["normal_max_c"]} Celsius

Return a JSON object with these exact fields:
area, temperature_c, normal_min_c,
normal_max_c, requires_human_approval.

Preserve all values exactly.
Do not classify the temperature as safe or unsafe.
Set requires_human_approval to true.
"""

    # 3. AI extraction
    ai_result = engine.generate(task)

    # 4. Independent validation
    validation = validate_incident_data(
        ai_result,
        expected=expected
    )

    if not validation["valid"]:
        return {
            "agent": "incident",
            "status": "failed",
            "result": "AI data failed validation.",
            "data": ai_result,
            "validation": validation
        }

    # 5. Deterministic incident analysis
    incident = analyze_incident(ai_result)

    # 6. Generate report
    report = {
        "area": ai_result["area"],
        "temperature_c": ai_result["temperature_c"],
        "normal_min_c": ai_result["normal_min_c"],
        "normal_max_c": ai_result["normal_max_c"],
        "incident_status": incident["status"],
        "message": incident["message"],
        "requires_human_review": incident["requires_human_review"]
    }

    return {
        "agent": "incident",
        "status": "success",
        "result": str(report),
        "data": ai_result,
        "validation": validation,
        "incident": incident,
        "report": report
    }


if __name__ == "__main__":

    test_data = {
        "area": "Zone 3",
        "temperature_c": 85,
        "normal_min_c": 20,
        "normal_max_c": 60
    }

    print("COMMANDER INCIDENT PIPELINE TEST")

    result = run_incident_pipeline(test_data)

    print("\nPIPELINE RESULT:")
    print(result)

    if result["status"] == "success":
        print("\nINCIDENT PIPELINE TEST PASSED")
    else:
        print("\nINCIDENT PIPELINE TEST FAILED")
