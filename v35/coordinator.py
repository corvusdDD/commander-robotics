
import sys
from pathlib import Path

# ==========================================
# PROJECT PATH CONFIGURATION
# ==========================================

CURRENT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = CURRENT_DIR.parent

for directory in (PROJECT_ROOT, CURRENT_DIR):
    directory = str(directory)

    if directory not in sys.path:
        sys.path.insert(0, directory)


# ==========================================
# SYSTEM MODULES
# ==========================================

from validator import validate_agent_result
from agent_result import create_agent_result
from incident_pipeline import run_incident_pipeline
from memory_context import build_memory_context
from models import ask_local_model
from decision_engine import assess_task, build_decision_context
from robot_coordination.robot_interface import (
    run_robot_schedule,
    validate_inputs,
    schedule_to_dict,
    task_states_to_dict
)

from robot_coordination.scheduler import AuctionScheduler

from robot_coordination.execution_state import ExecutionStateManager
from robot_coordination.execution_monitor import ExecutionMonitor
from robot_coordination.failure_recovery import FailureRecovery
from robot_coordination.execution_event_log import ExecutionEventLog

class TaskCoordinator:

    def __init__(self, agents=None, gpu_manager=None):

        self.agents = agents if agents is not None else {}

        # Default general agent: Qwen3:8B
        self.agents.setdefault("general", ask_local_model)

        self.gpu_manager = gpu_manager

        # Store execution state managers by execution ID.
        self.execution_state_managers = {}

        # Store robot schedulers by execution ID.
        self.robot_schedulers = {}

        # Store execution event logs by execution ID.
        self.execution_event_logs = {}
    
    
    # ==========================================
    # GPU INFORMATION
    # ==========================================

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
    def _get_execution_event_log(self, execution_id):
        """Retrieve an existing event log."""

        return self.execution_event_logs.get(execution_id)

    def _record_execution_event(
        self,
        execution_id,
        event_type,
        task_id=None,
        robot_id=None,
        simulation_time=None,
        details=None
    ):
        """Record an event when an event log exists."""

        event_log = self._get_execution_event_log(execution_id)

        if event_log is None:
            return None

        return event_log.record_event(
            event_type=event_type,
            simulation_time=simulation_time,
            task_id=task_id,
            robot_id=robot_id,
            details=details or {}
        )

    @staticmethod
    def _get_state_status(state):
        """Safely extract task status from a task-state dictionary."""

        if isinstance(state, dict):
            return state.get("status")

        return None

    # ==========================================
    # TASK ANALYSIS
    # ==========================================

    def analyze_task(self, task):

        task_lower = task.lower()

        # 1. Report tasks
        report_keywords = [
            "report",
            "报告",
            "生成报告",
            "撰写报告",
            "项目进展报告",
            "总结报告"
        ]

        if any(word in task_lower for word in report_keywords):
            return "report"

        # 2. Coding tasks
        
        coding_keywords = [
             "coding",
             "programming",
             "write code",
             "write python code",
             "python code",
             "write a function",
             "python function",
             "create code",
             "implement code",
             "编写",
             "编程",
             "代码",
             "函数",
             "脚本",
             "实现程序"

        ]

        if any(word in task_lower for word in coding_keywords):
            return "coding"

        # 3. Industrial incident tasks
        incident_keywords = [
            "incident",
            "industrial monitoring",
            "anomaly",
            "alarm",
            "异常",
            "温度",
            "工业监测",
            "告警",
            "事件分析"
        ]

        if any(word in task_lower for word in incident_keywords):
            return "incident"

        # 4. Research tasks
        research_keywords = [
            "research",
            "analysis",
            "研究",
            "分析"
        ]

        if any(word in task_lower for word in research_keywords):
            return "research"

        # 5. General tasks
        return "general"

    # ==========================================
    # AGENT SELECTION
    # ==========================================

    def select_agent(self, task_type):

        if task_type in self.agents:
            return self.agents[task_type]

        return self.agents.get("general")

    # ==========================================
    # MEMORY RETRIEVAL
    # ==========================================

    def retrieve_memory(self, task):

        try:

            memory_context = build_memory_context(task)

            if (
                memory_context
                and not memory_context.startswith("No ")
            ):
                return memory_context

            return ""

        except Exception as error:

            # Memory is optional.
            # Retrieval failure must not stop task execution.

            print(f"[Memory Warning] {error}")

            return ""
    # ==========================================
    # INTELLIGENT DECISION ENGINE
    # ==========================================

    def retrieve_decision_context(self, task):

        try:
            print("[Decision Engine] Assessing historical experience...")

            report = assess_task(task, max_results=3)

            decision_context = build_decision_context(report)

            print(
                "[Decision Engine] Historical missions assessed:",
                report.get("total_found", 0)
            )

            return decision_context

        except Exception as error:

            print(f"[Decision Engine Warning] {error}")

            return ""

    # ==========================================
    # BUILD ENHANCED AGENT INPUT
    # ==========================================

    def build_agent_input(
        self,
        task,
        memory_context,
        decision_context=""
    ):

        if not memory_context and not decision_context:
            return task

        agent_input = f"""
CURRENT TASK:

{task}


HISTORICAL MEMORY:

{memory_context}


INTELLIGENT DECISION ENGINE ASSESSMENT:

{decision_context}


INSTRUCTIONS:

1. Prioritize the current task.
2. Use historical experience only when relevant.
3. Do not treat historical results as verified facts.
4. Do not blindly repeat previous solutions.
5. Explain uncertainty when necessary.
6. Do not invent information absent from historical records.
7. Treat cautious references as references, not proven solutions.
8. Do not claim physical deployment without supporting evidence.
"""

        return agent_input


    # ==========================================
    # MAIN EXECUTION
    # ==========================================

    def execute(self, task, incident_data=None, agent_override=None):

        # Explicit agent selection for multi-agent workflows.
        # Normal tasks still use automatic routing.

        if agent_override is not None:

            allowed_agents = (
                "research",
                "coding",
                "report",
                "general"
            )

            if agent_override not in allowed_agents:
                result = create_agent_result(
                    agent="none",
                    status="failed",
                    error="Invalid agent override."
                )

                result["validation"] = {
                    "valid": False,
                    "reason": "Invalid agent override."
                }
                result["gpu"] = self.get_gpu_info()

                return result

            task_type = agent_override

        else:
            task_type = self.analyze_task(task)

        # --------------------------------------
        # INDUSTRIAL INCIDENT PIPELINE
        # --------------------------------------

        if task_type == "incident":

            if incident_data is None:

                return {
                    "agent": "incident",
                    "status": "failed",
                    "result": "",
                    "validation": {
                        "valid": False,
                        "errors": [
                            "Trusted incident data is required."
                        ]
                    },
                    "gpu": self.get_gpu_info()
                }

            try:

                result = run_incident_pipeline(incident_data)

                result["gpu"] = self.get_gpu_info()

                return result

            except Exception as error:

                return {
                    "agent": "incident",
                    "status": "failed",
                    "result": "",
                    "validation": {
                        "valid": False,
                        "errors": [str(error)]
                    },
                    "gpu": self.get_gpu_info()
                }

        # --------------------------------------
        # SELECT AI AGENT
        # --------------------------------------

        agent = self.select_agent(task_type)

        if agent is None:

            error_message = "No suitable agent found."

            result = create_agent_result(
                agent="none",
                status="failed",
                error=error_message
            )

            result["validation"] = {
                "valid": False,
                "reason": error_message
            }
            result["gpu"] = self.get_gpu_info()

            return result

        # --------------------------------------
        # NORMAL AI TASK EXECUTION
        # --------------------------------------

        try:

            # 1. Retrieve historical memory
            print("[Memory] Retrieving historical missions...")

            memory_context = self.retrieve_memory(task)

            if memory_context:
                print("[Memory] Relevant historical memory found.")
            else:
                print("[Memory] No relevant historical memory found.")

            # 2. Assess historical experience
            decision_context = self.retrieve_decision_context(task)

            # 3. Build enhanced task input
            agent_input = self.build_agent_input(
                task,
                memory_context,
                decision_context
            )

            # 4. Execute selected AI agent
            print(f"[Coordinator] Selected agent: {task_type}")

            raw_result = agent(agent_input)

            # 5. Preserve the legacy validation interface
            legacy_result = {
                "agent": task_type,
                "status": "success",
                "result": raw_result
            }

            validation = validate_agent_result(legacy_result)

            # 6. Normalize the result using AgentResult contract
            if validation["valid"]:

                agent_result = create_agent_result(
                    agent=task_type,
                    status="success",
                    result=raw_result
                )

            else:

                error_message = validation.get(
                    "reason",
                    "Agent output validation failed."
                )

                agent_result = create_agent_result(
                    agent=task_type,
                    status="failed",
                    error=error_message
                )

            agent_result["validation"] = validation

            # 7. Attach GPU information
            agent_result["gpu"] = self.get_gpu_info()

            return agent_result

        except Exception as error:

            error_message = str(error).strip()

            if not error_message:
                error_message = (
                    f"{type(error).__name__ or 'UnknownError'}: "
                    "Agent execution failed."
                )

            validation = {
                "valid": False,
                "reason": error_message
            }

            agent_result = create_agent_result(
                agent=task_type,
                status="failed",
                error=error_message
            )

            agent_result["validation"] = validation
            agent_result["gpu"] = self.get_gpu_info()

            return agent_result

    # ==========================================
    # ROBOT SCHEDULING INTERFACE
    # ==========================================

    def execute_robot_schedule(
        self,
        robots,
        zones,
        tasks,
        safety=None
    ):
        """
        Execute robot task scheduling through the
        deterministic scheduling engine.

        Simulation only. No physical robot control.
        """

        try:
            result = run_robot_schedule(
                robots=robots,
                zones=zones,
                tasks=tasks,
                safety=safety
            )

            result["component"] = "robot_coordination"
            result["gpu"] = self.get_gpu_info()

            return result

        except Exception as error:

            return {
                "component": "robot_coordination",
                "status": "failed",
                "validation": {
                    "valid": False,
                    "errors": [str(error)]
                },
                "schedule": None,
                "gpu": self.get_gpu_info()
            }

    
    def create_robot_execution(
        self,
        execution_id,
        robots,
        zones,
        tasks,
        safety=None
    ):
        """Create a persistent robot execution session.

        The scheduler and execution state manager share
        the same Task objects.

        Simulation only. No physical robot control.
        """

        try:
            if not execution_id:
                raise ValueError(
                    "execution_id cannot be empty."
                )

            if (
                execution_id in self.execution_state_managers
                or execution_id in self.robot_schedulers
            ):
                raise ValueError(
                    f"Execution already exists: {execution_id}"
                )

            errors = validate_inputs(
                robots,
                zones,
                tasks
            )

            if errors:
                return {
                    "component": "robot_coordination",
                    "status": "failed",
                    "execution_id": execution_id,
                    "validation": {
                        "valid": False,
                        "errors": errors
                    },
                    "schedule": None,
                    "task_states": None
                }

            scheduler = AuctionScheduler(
                robots=robots,
                zones=zones,
                safety=safety
            )

            schedule = scheduler.schedule_tasks(tasks)

            manager = ExecutionStateManager(tasks)

            assigned_ids = {
                item.task_id
                for item in schedule.assignments
            }

            schedulable_tasks = [
                task for task in tasks
                if task.status != "completed"
            ]

            unassigned_ids = [
                task.task_id
                for task in schedulable_tasks
                if task.task_id not in assigned_ids
            ]

            all_assigned = len(unassigned_ids) == 0

            completed_count = sum(
                1 for task in tasks
                if task.status == "completed"
            )

    # Create an independent event log for this execution.
            event_log = ExecutionEventLog(execution_id)

    # Save all execution components under the same execution ID.
            self.execution_state_managers[execution_id] = manager
            self.robot_schedulers[execution_id] = scheduler
            self.execution_event_logs[execution_id] = event_log

    # Record execution creation.
            event_log.record_event(
                event_type="execution_created",
                simulation_time=0,
                details={
                    "total_tasks": len(tasks),
                    "assigned_tasks": len(assigned_ids),
                    "completed_tasks": completed_count,
                    "unassigned_tasks": unassigned_ids
                }
            )

            return {
                "component": "robot_coordination",
                "status": (
                    "success" if all_assigned else "partial"
                ),
                "execution_id": execution_id,
                "validation": {
                    "valid": all_assigned,
                    "total_tasks": len(tasks),
                    "completed_tasks": completed_count,
                    "schedulable_tasks": len(schedulable_tasks),
                    "assigned_tasks": len(assigned_ids),
                    "unassigned_tasks": unassigned_ids,
                    "errors": []
                },
                "schedule": schedule_to_dict(schedule),
                "task_states": task_states_to_dict(tasks),
                "gpu": self.get_gpu_info()
            }

        except Exception as error:
            return {
                "component": "robot_coordination",
                "status": "failed",
                "execution_id": execution_id,
                "validation": {
                    "valid": False,
                    "errors": [str(error)]
                },
                "schedule": None,
                "task_states": None,
                "gpu": self.get_gpu_info()
            }

    # ==========================================
    # EXECUTION STATE MANAGEMENT
    # ==========================================

    def create_execution_state(self, execution_id, tasks):
        """Create an independent execution state manager."""

        try:
            if not execution_id:
                raise ValueError("execution_id cannot be empty.")

            if execution_id in self.execution_state_managers:
                raise ValueError(
                    f"Execution already exists: {execution_id}"
                )

            manager = ExecutionStateManager(tasks)

            self.execution_state_managers[execution_id] = manager

            return {
                "component": "execution_state",
                "status": "success",
                "execution_id": execution_id,
                "task_states": manager.get_all_task_states()
            }

        except Exception as error:
            return {
                "component": "execution_state",
                "status": "failed",
                "error": str(error)
            }

    def _get_execution_manager(self, execution_id):
        """Retrieve an existing execution manager."""

        manager = self.execution_state_managers.get(execution_id)

        if manager is None:
            raise ValueError(
                f"Execution not found: {execution_id}"
            )

        return manager

    def start_robot_task(self, execution_id, task_id):
        """Start a simulated robot task."""

        try:
            manager = self._get_execution_manager(execution_id)

            state = manager.start_task(task_id)

            self._record_execution_event(
                execution_id=execution_id,
                event_type="task_started",
                task_id=task_id,
                details={
                    "task_state": state
                }
            )

            return {
                "component": "execution_state",
                "status": "success",
                "execution_id": execution_id,
                "task_state": state
            }

        except Exception as error:
            return {
                "component": "execution_state",
                "status": "failed",
                "error": str(error)
            }

    def update_robot_task_progress(
        self,
        execution_id,
        task_id,
        completed_work
    ):
        """Update simulated task progress and record events."""

        try:
            manager = self._get_execution_manager(execution_id)

            state = manager.update_progress(
                task_id,
                completed_work
            )

            # Record progress only after a successful update.
            self._record_execution_event(
                execution_id=execution_id,
                event_type="progress_updated",
                task_id=task_id,
                details={
                    "completed_work": completed_work,
                    "task_state": state
                }
            )

            # ExecutionStateManager may automatically complete
            # a task when its remaining work reaches zero.
            if self._get_state_status(state) == "completed":

                self._record_execution_event(
                    execution_id=execution_id,
                    event_type="task_completed",
                    task_id=task_id,
                    details={
                        "completion_trigger": "progress_update",
                        "task_state": state
                    }
                )

            return {
                "component": "execution_state",
                "status": "success",
                "execution_id": execution_id,
                "task_state": state
            }

        except Exception as error:
            return {
                "component": "execution_state",
                "status": "failed",
                "error": str(error)
            }

    def complete_robot_task(self, execution_id, task_id):
        """Mark a task as completed and record the event."""

        try:
            manager = self._get_execution_manager(execution_id)

            previous_state = manager.get_task_state(task_id)
            previous_status = self._get_state_status(previous_state)

            state = manager.complete_task(task_id)

            # Avoid duplicate completion events.
            if previous_status != "completed":

                self._record_execution_event(
                    execution_id=execution_id,
                    event_type="task_completed",
                    task_id=task_id,
                    details={
                        "completion_trigger": "manual_completion",
                        "task_state": state
                    }
                )

            return {
                "component": "execution_state",
                "status": "success",
                "execution_id": execution_id,
                "task_state": state
            }

        except Exception as error:
            return {
                "component": "execution_state",
                "status": "failed",
                "error": str(error)
            }

    def fail_robot_task(self, execution_id, task_id):
        """Mark a task as failed and record the event."""

        try:
            manager = self._get_execution_manager(execution_id)

            state = manager.fail_task(task_id)

            self._record_execution_event(
                execution_id=execution_id,
                event_type="task_failed",
                task_id=task_id,
                details={
                    "task_state": state
                }
            )

            return {
                "component": "execution_state",
                "status": "success",
                "execution_id": execution_id,
                "task_state": state
            }

        except Exception as error:
            return {
                "component": "execution_state",
                "status": "failed",
                "error": str(error)
            }

    def get_robot_task_state(self, execution_id, task_id):
        """Get the state of one task."""

        try:
            manager = self._get_execution_manager(execution_id)

            state = manager.get_task_state(task_id)

            return {
                "component": "execution_state",
                "status": "success",
                "execution_id": execution_id,
                "task_state": state
            }

        except Exception as error:
            return {
                "component": "execution_state",
                "status": "failed",
                "error": str(error)
            }

    def get_all_robot_task_states(self, execution_id):
        """Get all task states for one execution."""

        try:
            manager = self._get_execution_manager(execution_id)

            states = manager.get_all_task_states()

            return {
                "component": "execution_state",
                "status": "success",
                "execution_id": execution_id,
                "task_states": states
            }

        except Exception as error:
            return {
                "component": "execution_state",
                "status": "failed",
                "error": str(error)
            }
    def get_execution_events(
        self,
        execution_id,
        event_type=None,
        task_id=None
    ):
        """Query execution events."""

        try:
            event_log = self._get_execution_event_log(execution_id)

            if event_log is None:
                raise ValueError(
                    f"Execution event log not found: {execution_id}"
                )

            events = event_log.get_events(
                event_type=event_type,
                task_id=task_id
            )

            return {
                "component": "execution_event_log",
                "status": "success",
                "execution_id": execution_id,
                "event_count": len(events),
                "events": events
            }

        except Exception as error:
            return {
                "component": "execution_event_log",
                "status": "failed",
                "execution_id": execution_id,
                "error": str(error),
                "events": []
            }
    # ==========================================
    # EXECUTION MONITORING
    # ==========================================

    def get_execution_report(self, execution_id):
        """Get an execution monitoring report."""

        try:
            manager = self._get_execution_manager(execution_id)

            monitor = ExecutionMonitor(manager)

            report = monitor.get_execution_report()

            report["execution_id"] = execution_id

            return report

        except Exception as error:
            return {
                "component": "execution_monitor",
                "status": "failed",
                "execution_id": execution_id,
                "error": str(error)
            }
    
    
    def recover_robot_failure(
        self,
        execution_id,
        failed_robot_id,
        current_time
    ):
        """Recover a failed robot and record recovery events."""

        try:
            manager = self._get_execution_manager(
                execution_id
            )

            scheduler = self.robot_schedulers.get(
                execution_id
            )

            if scheduler is None:
                raise ValueError(
                    "No robot scheduler found for this execution. "
                    "Use create_robot_execution() first."
                )

            # Save original task assignments before recovery.
            old_assignments = {
                assignment.task_id: assignment.robot_id
                for assignment in scheduler.current_schedule.assignments
            }

            recovery = FailureRecovery(
                scheduler=scheduler,
                state_manager=manager
            )

            result = recovery.recover_robot_failure(
                failed_robot_id=failed_robot_id,
                current_time=current_time
            )

            result["execution_id"] = execution_id
            result["gpu"] = self.get_gpu_info()

            # Both success and partial mean recovery processing completed.
            if result.get("status") in ("success", "partial"):

                # Record the robot failure.
                self._record_execution_event(
                    execution_id=execution_id,
                    event_type="robot_failed",
                    robot_id=failed_robot_id,
                    simulation_time=current_time,
                    details={
                        "recovery_status": result.get("status")
                    }
                )

                # Record every successfully reassigned task.
                for assignment in result.get(
                    "reassigned_tasks", []
                ):

                    task_id = assignment.get("task_id")
                    new_robot_id = assignment.get("robot_id")
                    old_robot_id = old_assignments.get(task_id)

                    self._record_execution_event(
                        execution_id=execution_id,
                        event_type="task_reassigned",
                        task_id=task_id,
                        robot_id=new_robot_id,
                        simulation_time=current_time,
                        details={
                            "from_robot": old_robot_id,
                            "to_robot": new_robot_id,
                            "start": assignment.get("start"),
                            "end": assignment.get("end"),
                            "reason": assignment.get("reason")
                        }
                    )

                    self._record_execution_event(
                        execution_id=execution_id,
                        event_type="task_recovered",
                        task_id=task_id,
                        robot_id=new_robot_id,
                        simulation_time=current_time,
                        details={
                            "from_robot": old_robot_id,
                            "to_robot": new_robot_id,
                            "recovery_status": result.get("status")
                        }
                    )

            return result

        except Exception as error:
            return {
                "component": "failure_recovery",
                "status": "failed",
                "execution_id": execution_id,
                "error": str(error),
                "gpu": self.get_gpu_info()
            }
