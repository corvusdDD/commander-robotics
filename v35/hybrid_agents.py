import json

from agents import create_agents as create_deepseek_agents
from local_engine import LocalAIEngine


def create_hybrid_agents():

    # Creating DeepSeek agent wrappers does not initialize
    # the DeepSeek client. The client is loaded on first use.
    deepseek_agents = create_deepseek_agents()

    # Local engine construction does not make an API request.
    local_engine = LocalAIEngine()

    def local_agent(task):

        result = local_engine.generate(task)

        if not isinstance(result, dict):
            raise TypeError(
                "LocalAIEngine.generate() must return a dictionary."
            )

        # Convert the Qwen dictionary into valid JSON text.
        return json.dumps(
            result,
            ensure_ascii=False
        )

    return {
        "research": deepseek_agents["research"],
        "coding": deepseek_agents["coding"],
        "report": deepseek_agents["report"],
        "general": local_agent
    }


if __name__ == "__main__":

    print("================================")
    print("COMMANDER HYBRID AGENT TEST")
    print("================================")

    agents = create_hybrid_agents()

    print("\nRegistered agents:")

    for name in agents:
        print("-", name)

    print("\nHYBRID AGENT INITIALIZATION PASSED")
