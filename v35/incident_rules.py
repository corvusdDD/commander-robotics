
def analyze_incident(data):

    temperature = data["temperature_c"]
    normal_min = data["normal_min_c"]
    normal_max = data["normal_max_c"]

    if temperature > normal_max:

        return {
            "status": "ABNORMAL_HIGH",
            "message": "Temperature exceeds the normal maximum.",
            "requires_human_review": True
        }

    elif temperature < normal_min:

        return {
            "status": "ABNORMAL_LOW",
            "message": "Temperature is below the normal minimum.",
            "requires_human_review": True
        }

    else:

        return {
            "status": "WITHIN_RANGE",
            "message": "Temperature is within the configured range.",
            "requires_human_review": False
        }


if __name__ == "__main__":

    test_data = {
        "area": "Zone 3",
        "temperature_c": 85,
        "normal_min_c": 20,
        "normal_max_c": 60
    }

    print("COMMANDER INCIDENT RULE ENGINE")

    result = analyze_incident(test_data)

    print("\nINPUT:")
    print(test_data)

    print("\nANALYSIS:")
    print(result)
