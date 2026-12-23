
import json


def check_temperature(current_temp, min_normal, max_normal):
    """判断工业设备温度是否异常。"""

    if min_normal > max_normal:
        return json.dumps({
            "status": "error",
            "message": "正常温度范围配置错误"
        }, ensure_ascii=False)

    if current_temp < min_normal:
        result = {
            "status": "abnormal",
            "message": f"温度过低：当前 {current_temp}℃"
        }

    elif current_temp > max_normal:
        result = {
            "status": "abnormal",
            "message": f"温度过高：当前 {current_temp}℃"
        }

    else:
        result = {
            "status": "normal",
            "message": f"温度正常：当前 {current_temp}℃"
        }

    return json.dumps(result, ensure_ascii=False)


if __name__ == "__main__":

    test_cases = [
        (65.0, 40.0, 80.0, "normal"),
        (95.5, 40.0, 80.0, "abnormal"),
        (25.0, 40.0, 80.0, "abnormal")
    ]

    print("===== TEMPERATURE CHECKER TEST =====")

    for i, (current, low, high, expected) in enumerate(
        test_cases, 1
    ):
        result = json.loads(
            check_temperature(current, low, high)
        )

        print(f"\nTest {i}:")
        print(result)

        assert result["status"] == expected, (
            f"Test {i} failed"
        )

    print("\nALL 3 TESTS PASSED")
