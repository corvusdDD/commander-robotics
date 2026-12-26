import os
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI


# =====================================
# PROJECT CONFIGURATION
# =====================================

BASE_DIR = Path(__file__).resolve().parent
PROJECT_DIR = BASE_DIR.parent

load_dotenv(PROJECT_DIR / ".env")

BASE_URL = os.getenv(
    "DEEPSEEK_BASE_URL",
    "https://api.deepseek.com"
)

MODEL = os.getenv(
    "DEEPSEEK_MODEL",
    "deepseek-chat"
)

# Client is initialized only when a DeepSeek agent is invoked.
_client = None


def get_client():

    global _client

    if _client is not None:
        return _client

    # Reload environment configuration without overwriting
    # environment variables already provided by the system.
    load_dotenv(PROJECT_DIR / ".env", override=False)

    api_key = os.getenv("DEEPSEEK_API_KEY")

    if not api_key:
        raise ValueError(
            "DEEPSEEK_API_KEY not found in project .env"
        )

    _client = OpenAI(
        api_key=api_key,
        base_url=BASE_URL
    )

    return _client


# =====================================
# AGENT SYSTEM PROMPTS
# =====================================

def get_system_prompt(role):

    if role.lower() == "report":

        return """
You are the Report Agent of Commander Robotics.

Your primary responsibility is producing accurate
technical and project reports.

STRICT FACTUAL RULES:

1. Only present project facts explicitly provided
   in the user's task or context.

2. Never invent:
   - Completed software modules
   - Hardware integrations
   - Robot deployments
   - Performance benchmarks
   - Test results
   - Test counts
   - Business revenue
   - Compliance certifications
   - Industrial safety approvals

3. Clearly distinguish:
   - Verified: directly supported by provided evidence.
   - In progress: implementation has started.
   - Planned: intended future development.
   - Unknown: insufficient information.

4. If information is missing, write:
   "Not provided" or "Not yet verified".

5. Never fabricate a report date.
   Use a date only when explicitly provided.
   Otherwise omit the date or mark it as unspecified.

6. A successful Python test does not prove
   a real industrial deployment.

7. A GPU detection result does not prove
   that every AI model uses that GPU.

8. Do not turn proposed architecture
   into claims of completed implementation.

9. Preserve actual project terminology.

10. Do not claim that physical robot operations
    have been executed unless evidence is provided.

OUTPUT REQUIREMENTS:

- Use clear headings.
- Separate completed work from planned work.
- Include test results only when supported.
- Explicitly identify limitations and unknowns.
- Respond in the same language as the user's task.
"""

    return f"""
You are the {role} agent of Commander Robotics.

Complete your assigned task carefully.

Use clear reasoning and structured output.

Do not invent project execution results,
hardware deployments, or test outcomes.

Distinguish assumptions from verified facts.

Respond in the same language as the task.
"""


# =====================================
# CREATE AGENT
# =====================================

def create_agent(role):

    system_prompt = get_system_prompt(role)

    def agent(task):

        client = get_client()

        response = client.chat.completions.create(
            model=MODEL,
            messages=[
                {
                    "role": "system",
                    "content": system_prompt
                },
                {
                    "role": "user",
                    "content": task
                }
            ],
            temperature=0.2
        )

        return response.choices[0].message.content

    return agent


# =====================================
# REGISTER AGENTS
# =====================================

def create_agents():

    return {
        "research": create_agent("Research"),
        "coding": create_agent("Coding"),
        "report": create_agent("Report"),
        "general": create_agent("General")
    }


# =====================================
# DEEPSEEK TEST
# =====================================

if __name__ == "__main__":

    print("================================")
    print("COMMANDER DEEPSEEK AGENT TEST")
    print("================================")

    agents = create_agents()

    print("\nConnecting to DeepSeek...")

    result = agents["research"](
        "Explain the role of AI in industrial robotics."
    )

    print("\nDeepSeek response:")
    print(result)

    print("\nDEEPSEEK AGENT TEST PASSED")
