
from openai import OpenAI

# 连接本地 Ollama
local_client = OpenAI(
    base_url="http://localhost:11434/v1",
    api_key="ollama"
)


def ask_local_model(prompt, system_prompt=None):
    """
    调用本地 Qwen3:8B 模型
    """

    if system_prompt is None:
        system_prompt = (
            "你是 Commander Robotics 的 AI 助手。"
            "你负责工业机器人任务分析、规划和执行建议。"
            "请使用中文回答，保持逻辑清晰。"
        )

    try:
        response = local_client.chat.completions.create(
            model="qwen3:8b",
            messages=[
                {
                    "role": "system",
                    "content": system_prompt
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            temperature=0.3
        )

        return response.choices[0].message.content

    except Exception as e:
        return f"本地模型调用失败：{str(e)}"


if __name__ == "__main__":

    print("===== Commander Robotics 本地模型测试 =====")

    result = ask_local_model(
        "请设计一个工业机器人搬运任务的基本执行流程。"
    )

    print("\n===== Qwen3 回复 =====")
    print(result)

    print("\n===== TEST COMPLETED =====")
