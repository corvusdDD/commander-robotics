from openai import OpenAI
from dotenv import load_dotenv
import os

# Load API configuration
load_dotenv()

client = OpenAI(
    api_key=os.getenv("DEEPSEEK_API_KEY"),
    base_url="https://api.deepseek.com"
)

def commander(task):
    print("\n[Commander] Analyzing task...\n")

    response = client.chat.completions.create(
        model="deepseek-chat",
        messages=[
            {
                "role": "system",
                "content": """
You are Commander Core, the central intelligence
of Commander Robotics.

Your responsibilities:
1. Understand the user's task.
2. Break it into smaller subtasks.
3. Assign each subtask to a specialized AI Agent.
4. Explain the execution order.
5. Identify risks and verification methods.

Do not claim that physical robots have been
controlled or tasks have been executed.
"""
            },
            {
                "role": "user",
                "content": task
            }
        ]
    )

    return response.choices[0].message.content


if __name__ == "__main__":
    print("================================")
    print("   COMMANDER ROBOTICS V1.0")
    print("================================")

    task = input("\nEnter your mission: ")

    result = commander(task)

    print("\n===== COMMANDER REPORT =====\n")
    print(result)
from openai import OpenAI
from dotenv import load_dotenv
import os

load_dotenv()

api_key = os.getenv("DEEPSEEK_API_KEY")

if not api_key:
    raise ValueError("API key not found. Check your .env file.")

client = OpenAI(
    api_key=api_key,
    base_url="https://api.deepseek.com"
)


def commander(task):
    print("\n[Commander] Analyzing mission...\n")

    response = client.chat.completions.create(
        model="deepseek-chat",
        messages=[
            {
                "role": "system",
                "content": """
You are Commander Core, the central intelligence
of Commander Robotics.

Your responsibilities:
1. Understand the mission.
2. Break it into smaller subtasks.
3. Assign subtasks to specialized AI Agents.
4. Explain the execution order.
5. Identify risks and verification methods.

Do not claim that physical robots have actually
executed any task.
"""
            },
            {
                "role": "user",
                "content": task
            }
        ]
    )

    return response.choices[0].message.content


if __name__ == "__main__":
    print("================================")
    print("     COMMANDER ROBOTICS V1.0")
    print("================================")

    task = input("\nEnter your mission: ")

    result = commander(task)

    print("\n===== COMMANDER REPORT =====\n")
    print(result)