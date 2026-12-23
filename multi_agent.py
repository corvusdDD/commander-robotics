from openai import OpenAI
from dotenv import load_dotenv
import os

# Load API configuration
load_dotenv()

api_key = os.getenv("DEEPSEEK_API_KEY")

if not api_key:
    raise ValueError("API key not found. Check your .env file.")

client = OpenAI(
    api_key=api_key,
    base_url="https://api.deepseek.com"
)


# Independent AI Agent
def run_agent(agent_name, role, task):

    print(f"\n[{agent_name}] Working...\n")

    response = client.chat.completions.create(
        model="deepseek-chat",
        messages=[
            {
                "role": "system",
                "content": role
            },
            {
                "role": "user",
                "content": task
            }
        ]
    )

    return response.choices[0].message.content


# Four specialized agents
def planning_agent(task):
    return run_agent(
        "Planning Agent",
        "You are an industrial task planning specialist. "
        "Break missions into clear, ordered subtasks.",
        task
    )


def research_agent(task):
    return run_agent(
        "Research Agent",
        "You are an industrial systems analysis specialist. "
        "Analyze technical requirements, assumptions and "
        "information needed. Do not invent external research.",
        task
    )


def execution_agent(task):
    return run_agent(
        "Execution Agent",
        "You are an industrial automation execution specialist. "
        "Design practical implementation steps and resource needs. "
        "Do not claim physical actions have been executed.",
        task
    )


def safety_agent(task, previous_results):
    return run_agent(
        "Safety Agent",
        "You are an industrial safety specialist. "
        "Identify hazards, operational risks, safeguards "
        "and verification requirements.",
        task + "\n\nOther agents' reports:\n" + previous_results
    )


# Commander Core
def commander(task):

    print("\n================================")
    print(" COMMANDER ROBOTICS V2.0")
    print("================================")

    planning = planning_agent(task)
    research = research_agent(task)
    execution = execution_agent(task)

    previous_results = (
        "\nPLANNING:\n" + planning +
        "\nRESEARCH:\n" + research +
        "\nEXECUTION:\n" + execution
    )

    safety = safety_agent(task, previous_results)

    print("\n\n========== FINAL MISSION REPORT ==========")

    print("\n[PLANNING REPORT]\n", planning)
    print("\n[RESEARCH REPORT]\n", research)
    print("\n[EXECUTION REPORT]\n", execution)
    print("\n[SAFETY REPORT]\n", safety)

    print("\n========== MISSION COMPLETE ==========")


if __name__ == "__main__":

    print("\nCOMMANDER ROBOTICS V2.0")

    task = input("\nEnter your mission: ")

    commander(task)