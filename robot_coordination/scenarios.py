
"""合成仿真场景：示例数据，非真实机器人测试。"""

try:
    from .models import Task, Robot, Zone
except ImportError:
    from models import Task, Robot, Zone
try:
    from .scheduler import SafetyConstraintLayer
except ImportError:
    from scheduler import SafetyConstraintLayer


def scenario_basic():
    """基础多机器人任务调度场景。"""

    robots = [
        Robot("R1", {"pick", "weld"}, "A"),
        Robot("R2", {"pick", "inspect"}, "B"),
        Robot("R3", {"weld", "inspect"}, "C"),
    ]

    zones = {
        "Z1": Zone("Z1", shared=True),
        "Z2": Zone("Z2", shared=True),
    }

    tasks = [
        Task("T1", 10, {"pick"}, zone="Z1", priority=2),
        Task("T2", 12, {"weld"}, zone="Z1", priority=1),
        Task("T3", 8, {"inspect"}, zone="Z2", priority=1),
        Task("T4", 6, {"pick", "weld"}, zone="Z1", priority=3),
        Task("T5", 9, {"inspect"}, zone="Z2", priority=0),
    ]

    safety = SafetyConstraintLayer()

    return robots, zones, tasks, safety


def scenario_human_presence():
    """模拟人员进入作业区域时的调度约束。"""

    robots, zones, tasks, safety = scenario_basic()

    safety.set_human_presence("Z1", True)
    safety.add_pause_window("Z2", 30.0, 45.0)

    return robots, zones, tasks, safety
