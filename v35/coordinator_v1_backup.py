
from validator import validate_agent_result


class TaskCoordinator:

    def __init__(self, agents, gpu_manager=None):
        self.agents = agents
        self.gpu_manager = gpu_manager

    def get_gpu_info(self):

        if self.gpu_manager is None:
            return {
                "connected": False,
                "message": "GPU Manager not connected"
            }

        try:
            info = self.gpu_manager.get_gpu_info()

            return {
                "connected": True,
                **info
            }

        except Exception as error:
            return {
                "connected": False,
                "error": str(error)
            }

    def analyze_task(self, task):

        task_lower = task.lower()

        if "research" in task_lower or "分析" in task or "研究" in task:
            return "research"

        if "code" in task_lower or "编程" in task or "代码" in task:
            return "coding"

        if "report" in task_lower or "报告" in task:
            return "report"

        return "general"

    def select_agent(self, task_type):

        if task_type in self.agents:
            return self.agents[task_type]

        return self.agents.get("general")

    def execute(self, task):

        task_type = self.analyze_task(task)
        agent = self.select_agent(task_type)

        if agent is None:
            return {
                "agent": "none",
                "status": "failed",
                "result": "",
                "validation": {
                    "valid": False,
                    "reason": "No suitable agent found."
                },
                "gpu": self.get_gpu_info()
            }

        try:
            result = agent(task)

            agent_result = {
                "agent": task_type,
                "status": "success",
                "result": result
            }

            validation = validate_agent_result(agent_result)

            if not validation["valid"]:
                agent_result["status"] = "failed"

            agent_result["validation"] = validation

            # Attach GPU information after validation
            agent_result["gpu"] = self.get_gpu_info()

            return agent_result

        except Exception as error:

            return {
                "agent": task_type,
                "status": "failed",
                "result": "",
                "validation": {
                    "valid": False,
                    "reason": str(error)
                },
                "gpu": self.get_gpu_info()
            }
