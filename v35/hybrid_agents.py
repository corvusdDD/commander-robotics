
from agents import create_agents as create_deepseek_agents
from local_engine import LocalAIEngine


def create_hybrid_agents():

    # Initialize both engines
    deepseek_agents = create_deepseek_agents()
    local_engine = LocalAIEngine()

    def local_agent(task):

        result = local_engine.generate(task)

        return str(result)

    # Route tasks to different engines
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
