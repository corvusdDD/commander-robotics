
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "v35"))

from coordinator import TaskCoordinator
from gpu_manager import GPUManager


def research_agent(task):
    return "Research completed: " + task


gpu_manager = GPUManager()

agents = {
    "research": research_agent
}

commander = TaskCoordinator(
    agents=agents,
    gpu_manager=gpu_manager
)

result = commander.execute(
    "Research industrial robot automation"
)

print("\n===== COMMANDER GPU INTEGRATION =====")
print("\nAGENT:")
print(result["agent"])

print("\nSTATUS:")
print(result["status"])

print("\nGPU INFORMATION:")
print(result["gpu"])

print("\nVALIDATION:")
print(result["validation"])

if (
    result["validation"]["valid"]
    and result["gpu"].get("connected")
    and result["gpu"].get("available")
):
    print("\nCOMMANDER GPU INTEGRATION PASSED")
else:
    print("\nCOMMANDER GPU INTEGRATION FAILED")
