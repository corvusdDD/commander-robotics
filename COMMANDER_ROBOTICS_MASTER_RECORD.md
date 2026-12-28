# COMMANDER ROBOTICS — MASTER RECORD

> **Project Motto:** Beyond Biology. Beyond Machines.
> **Project Type:** AI Physical Operations Platform
> **Record Version:** 1.0
> **Last Updated:** 2026-12-28
> **Purpose:** 项目总档案、开发连续性记录、AI 交接文档

---

# 1. 项目愿景（Project Vision）

Commander Robotics 的长期目标，是建立一个能够理解任务、制定计划、协调智能 Agent、调度机器人、监控物理任务执行并从执行结果中积累经验的 AI Physical Operations Platform。

项目分为两个长期阶段：

## Phase I — AI Physical Operations Platform

建立一个统一的物理任务操作平台：

- 理解自然语言任务。
- 将复杂任务分解为可执行步骤。
- 协调多个 AI Agent。
- 调用行业专业模块。
- 管理机器人任务调度。
- 监控任务执行状态。
- 处理异常与失败恢复。
- 保留执行事件和历史记录。
- 支持人工审批与监督。

第一阶段先完成软件平台，通过仿真验证系统架构和任务生命周期，再逐步接入实体机器人。

## Phase II — Hybrid Existence

长期研究人类智能与数字智能的协同演化，包括：

- 人类与人工智能的协作。
- 人工认知系统。
- 人机交互与脑机接口相关技术。
- 人类智能和数字智能的协同发展。
- 未来智能系统的认知与意识相关科学问题。

这些属于长期研究愿景，不应与第一阶段的软件 MVP 混为一谈。

---

# 2. 核心架构原则

## General Core + Industry Specialist Modules

Commander Robotics 采用：

**通用核心 + 行业专业模块**

通用核心负责跨行业能力，行业模块负责具体领域知识和流程。

### 通用核心

1. Task Understanding
2. Task Planning
3. Agent Coordination
4. Memory & Retrieval
5. Decision Engine
6. Robot Coordination
7. Execution Monitoring
8. Failure Recovery
9. Event Logging & Audit
10. AI Provider Management

### 行业专业模块

当前已有或正在建设的模块：

- Industrial Inspection
- Incident Analysis

未来可以扩展其他行业模块，但不能为了提前支持所有行业而无限扩大第一版范围。

---

# 3. 软件 MVP 定义

## 第一版要解决的问题

用户提交一个工业任务后，Commander Robotics 能够：

1. 接收任务。
2. 理解任务类型和要求。
3. 选择合适的 AI Agent。
4. 获取相关历史经验。
5. 形成决策上下文。
6. 生成任务执行方案。
7. 在仿真环境中调度机器人。
8. 监控任务状态。
9. 处理任务失败和机器人故障。
10. 生成执行报告。
11. 保存可审计的执行事件。

## 第一版暂不追求

- 完全自主的通用机器人。
- 复杂真实环境中的自主导航。
- 无人监督的高风险物理操作。
- 完整的多行业商业平台。
- 人工意识或脑机接口研究成果。

**第一版的核心目标：证明 Commander 能够可靠地管理一项完整的物理任务生命周期。**

软件 MVP 的目标验收时间暂定为 2027-02-22，属于开发规划，不是保证日期。之后应安排缓冲和真实用户验证。

实体机器人 MVP 暂定在软件核心稳定后启动，预计 2027 年 3—4 月开始进一步评估硬件和组装方案。

---

# 4. 当前技术环境

## 开发设备

- 操作系统：Windows
- IDE：Visual Studio Code
- Python：3.15.2
- GPU：NVIDIA GeForce RTX 5070 Ti Laptop GPU
- CUDA 环境：已验证可用
- PyTorch：2.15.0+cu132
- 测试框架：pytest
- 版本管理：Git
- 远程仓库：GitHub

## AI 模型与服务

当前采用混合架构：

| 任务类型 | 当前使用方式 |
|---|---|
| Research | DeepSeek API |
| Coding | DeepSeek API |
| Report | DeepSeek API |
| General | 本地 Ollama / Qwen3:8b |

本地模型用于一般任务，云端模型用于研究、代码和报告类任务。

注意：

- API Key 必须保存在 `.env`。
- 不得提交 API Key。
- 测试优先使用 Mock。
- 不得为了普通单元测试而调用真实 API。
- 不要轻易重装已经正常工作的 CUDA/PyTorch 环境。

---

# 5. 当前代码库结构

项目根目录：

```text
commander-robotics/
│
├── main.py
├── models.py
├── gpu_manager.py
├── agents.py
├── memory.py
├── validator.py
├── requirements.txt
├── .gitignore
│
├── inspection/
│
├── robot_coordination/
│   ├── models.py
│   ├── scheduler.py
│   ├── scenarios.py
│   ├── robot_interface.py
│   ├── execution_state.py
│   ├── execution_monitor.py
│   ├── failure_recovery.py
│   ├── execution_event_log.py
│   ├── execution_event_store.py
│   ├── execution_coordinator.py
│   └── tests...
│
└── v35/
    ├── coordinator.py
    ├── hybrid_agents.py
    ├── decision_engine.py
    ├── memory_context.py
    ├── memory_retrieval.py
    ├── incident_pipeline.py
    ├── incident_rules.py
    ├── collaboration.py
    ├── collaboration_v2.py
    ├── agent_result.py
    └── tests...
```

以上是主要模块概览，不代表每个目录都只包含列出的文件。

---

# 6. 当前 Git 状态

当前开发分支：

```text
architecture/v4-foundation
```

当前最新本地提交：

```text
73661c2 Isolate memory integration test from persistent history
```

之前的重要提交：

```text
77ccc47 Replace GPU integration script with isolated pytest tests
5ec590c Normalize robot coordination package imports
dcaeb24 Defer DeepSeek client initialization
2dcf046 Add unified AgentResult contract
```

远程仓库：

```text
https://github.com/corvusdDD/commander-robotics.git
```

记录时的状态：

- 当前分支：`architecture/v4-foundation`
- 工作区：clean
- 最新本地提交：`73661c2`
- 最新提交尚未 push

**恢复开发时必须先检查真实 Git 状态。以上记录可能已经过时，不得直接假设代码仍然处于该状态。**

---

# 7. 已完成的工程工作

## 7.1 AgentResult 统一契约

文件：

```text
v35/agent_result.py
```

已建立统一 Agent 结果验证机制：

- `validate_agent_result_contract(agent_result)`
- `create_agent_result(...)`

标准结果核心字段：

```python
{
    "agent": "...",
    "status": "success",
    "result": "...",
    "error": None
}
```

支持状态：

- `success`
- `failed`

成功状态要求结果非空且 error 为 None。

失败状态要求 error 非空且 result 为空。

允许额外字段，例如 validation、gpu 等。

相关测试已完成。

## 7.2 Coordinator AgentResult 集成

普通 Agent 执行路径已接入统一 AgentResult 契约。

Incident 路径暂时保留旧返回结构，以维持兼容性。

相关测试已完成。

## 7.3 DeepSeek 延迟初始化

DeepSeek 客户端不再要求在创建 Agent 时立即初始化。

这避免了仅仅创建 Agent 就必须提供 API Key 的问题。

## 7.4 Robot Coordination 导入规范化

部分机器人协调模块已改用包内相对导入。

已验证：

- Python 编译通过。
- 调度和故障恢复相关测试通过。
- 仿真 demo 可以运行。

## 7.5 GPU 测试隔离

根目录的 `test_gpu_coordinator.py` 已从可能在导入时运行实际逻辑的脚本改造成标准 pytest 测试。

使用 Fake GPU Manager，避免单元测试启动真实 GPU 任务。

## 7.6 Memory Integration 测试隔离

`v35/test_memory_integration.py` 已改为标准 pytest 测试。

通过 monkeypatch 和 Mock：

- 不依赖真实历史任务数据库。
- 不写入持久化数据库。
- 不调用真实 AI API。

## 7.7 ExecutionCoordinator 失败任务处理（V4.2.1）

文件：robot_coordination/execution_coordinator.py

新增 fail_task(task_id) 方法，支持任务失败状态更新、失败事件记录和事件记录失败时的状态回滚。

已覆盖以下测试：正常失败、事件记录失败回滚、重复失败不重复记录、拒绝将已完成任务标记为失败、拒绝未知任务 ID。

任务失败后保留已完成工作量；未分配机器人的任务允许 robot_id 为空。

该能力属于仿真执行核心，不代表真实机器人控制能力。

---

# 8. 当前测试基线

最近一次完整测试结果：

```text
179 passed
1 warning
16 subtests passed
```

Warning：

```text
jieba\_compat.py:18
pkg_resources is deprecated
```

该 warning 不影响当前测试通过。

这组结果是当前记录中的测试基线。

后续任何架构修改都必须：

1. 运行相关模块测试。
2. 运行全项目 pytest。
3. 对比测试结果。
4. 检查 Git diff。
5. 确认没有意外修改。
6. 通过后再提交。

建议全项目测试命令：

```powershell
py -m pytest -v
```

---

# 9. V4.2 核心架构解耦：当前工作

当前阶段：

**V4.2 — Coordinator Architecture Decoupling**

核心审查对象：

```text
v35/coordinator.py
```

该文件约 1101 行。

目前它同时承担：

- AI Agent 选择与执行。
- Memory Retrieval。
- Decision Engine。
- Incident Pipeline。
- GPU 信息读取。
- Robot Scheduling。
- Execution State Management。
- Execution Monitoring。
- Failure Recovery。
- Execution Event Logging。

这说明它承担了过多不同职责，是当前需要逐步解耦的主要原因。

## 9.1 AI 任务路径

当前包含：

```text
analyze_task()
select_agent()
retrieve_memory()
retrieve_decision_context()
build_agent_input()
execute()
```

其中：

- 任务分类决定 Agent 类型。
- Memory 提供历史任务参考。
- Decision Engine 提供决策上下文。
- Agent 执行任务。
- AgentResult 统一普通 Agent 返回结构。
- Incident 路径暂时保留兼容实现。

## 9.2 Robot Execution 路径

当前旧 Coordinator 包含：

```text
execute_robot_schedule()
create_robot_execution()
create_execution_state()
start_robot_task()
update_robot_task_progress()
complete_robot_task()
fail_robot_task()
get_robot_task_state()
get_all_robot_task_states()
get_execution_events()
get_execution_report()
recover_robot_failure()
```

这些接口目前被旧测试和其他模块使用，不能直接删除。

## 9.3 新 ExecutionCoordinator

文件：

```text
robot_coordination/execution_coordinator.py
```

已实现：

- 初始化执行会话。
- 创建调度方案。
- 初始化执行状态。
- 记录执行事件。
- 启动任务。
- 更新任务进度。
- 完成任务。
- 机器人故障恢复。
- 生成执行报告。
- 获取事件历史。
- 部分操作失败时进行状态回滚。

相关独立测试已经通过。

## 9.4 当前尚未解决的兼容性问题

旧 `TaskCoordinator` 和新 `ExecutionCoordinator` 的接口并不完全一致。

主要差异：

1. 旧接口支持通过 execution_id 管理多个执行会话。
2. 新接口是一个 ExecutionCoordinator 实例对应一个执行会话。
3. 旧接口允许独立创建 ExecutionStateManager。
4. 新接口要求完整初始化机器人执行会话。
5. 旧接口使用 `fail_robot_task()`，新接口使用 `fail_task()`。
6. 新接口已经具备失败任务处理能力，但方法命名、参数和返回语义仍需由兼容层适配。
7. 旧 `update_robot_task_progress()` 在任务完成时保留进度事件和完成事件。
8. 新接口的完成事件语义不同，需要兼容审查。
9. 旧接口支持按事件类型和任务 ID 过滤事件。
10. 新接口目前主要提供完整事件历史。
11. 旧测试直接访问以下三个字典：

```python
execution_state_managers
robot_schedulers
execution_event_logs
```

12. 旧接口返回包含 component、status、execution_id 等字段的包装结果，新接口的返回结构不同。

## 9.5 初步迁移方向

建议先建立一个兼容层，例如：

```text
RobotExecutionService
```

职责：

- 管理多个 execution_id。
- 创建和保存 ExecutionCoordinator 实例。
- 为旧 TaskCoordinator 接口提供兼容调用。
- 保留旧方法的返回结构。
- 保留旧事件语义。
- 保留旧测试对状态管理器、调度器和事件日志的访问方式。
- 逐步将真实执行逻辑委托给新的 ExecutionCoordinator。

但这只是初步设计，不能未经测试就直接实现。

**当前仍处于只读审查和接口设计阶段，不应直接大规模修改 `coordinator.py`。**

---

# 10. 架构目标

长期目标结构：

```text
Commander Application
│
├── Application API
├── Web Console
├── Task Lifecycle
│
├── AI Core
│   ├── Task Understanding
│   ├── Task Planning
│   ├── Agent Coordination
│   ├── Memory & Retrieval
│   └── Decision Engine
│
├── Industry Modules
│   ├── Industrial Inspection
│   └── Incident Analysis
│
├── Robot Coordination
│   ├── Robot Scheduling
│   ├── Execution Management
│   ├── Execution Monitoring
│   ├── Failure Recovery
│   └── Event Audit
│
└── Infrastructure
    ├── AI Providers
    ├── GPU Management
    ├── Database
    ├── Configuration
    ├── Logging
    └── Storage
```

架构解耦必须循序渐进。

推荐顺序：

1. 明确现有接口和依赖。
2. 建立兼容测试。
3. 确定新模块边界。
4. 创建新服务层。
5. 逐步迁移实现。
6. 保留旧接口作为兼容入口。
7. 验证行为一致性。
8. 删除旧实现前确认没有外部依赖。

不要为了追求架构整洁而破坏现有功能。

---

# 11. 开发纪律

每次开发都遵守以下原则：

## 先检查，再修改

先读取现有文件和测试，不凭记忆猜测代码。

## 一次只解决一个问题

不同时重构多个模块。

## 先测试，再提交

每次修改必须有对应测试。

## 优先保持向后兼容

除非明确决定修改接口，否则保留旧调用方式。

## 避免无意义的重构

不要把大量时间用于移动文件、改名或重复抽象。

## 不运行有副作用的测试

尤其是可能：

- 调用 DeepSeek API。
- 启动本地模型。
- 写入真实数据库。
- 操作真实硬件。

的脚本。

## 实体机器人安全

当前 Robot Coordination 是仿真系统，不代表真实机器人控制已经完成，也不构成安全认证。

接入硬件前必须单独设计安全机制、急停、限位、人工监督和故障处理。

---

# 12. 当前开发路线

## 第一阶段：完成 V4 核心解耦

目标：

- 统一 Agent 执行接口。
- 明确 AI Core 与 Robot Coordination 边界。
- 完成 Coordinator 职责拆分。
- 保留旧接口兼容。
- 建立完整测试。

## 第二阶段：形成软件 MVP

目标：

- 统一任务入口。
- 任务理解与计划。
- Agent 协作。
- 行业模块调用。
- 机器人调度仿真。
- 执行监控。
- 异常处理。
- 执行报告。
- 历史审计。

## 第三阶段：产品化

目标：

- API。
- Web Console。
- 用户任务管理。
- 结果展示。
- 数据持久化。
- 部署与日志。
- 基础权限控制。

## 第四阶段：市场验证

重点验证：

- 工业客户是否真的需要这个流程。
- 客户当前如何完成相关任务。
- Commander 能否节约时间或降低成本。
- 客户是否愿意付费。
- 哪个专业模块最值得优先投入。

不要只根据技术兴趣判断市场需求。

## 第五阶段：实体机器人 MVP

在软件核心稳定后：

- 确定具体场景。
- 选择低成本小型机器人平台。
- 建立仿真与硬件接口。
- 接入传感器和执行器。
- 进行低风险测试。
- 验证软件指令到物理动作的完整链路。

---

# 13. MIT 申请与项目证据

Commander Robotics 可以成为申请材料中的工程项目证据，但不能保证录取，也不能替代学术成绩。

应该持续保留：

1. 项目最初的问题定义。
2. 架构设计和演化记录。
3. Git 提交历史。
4. 测试结果。
5. 关键技术决策。
6. 自己独立解决的问题。
7. 可运行的软件演示。
8. 真实用户反馈。
9. 实体机器人测试记录。
10. 项目失败与改进过程。

重点不是让项目看起来庞大，而是证明：

- 自主学习能力。
- 工程实现能力。
- 原创思考。
- 解决复杂问题的能力。
- 对技术边界的理解。
- 持续推进长期项目的能力。

如果申请 MIT 转学，还需要独立关注数学、物理、GPA 和学校具体转学要求。项目不能替代这些要求。

---

# 14. 项目连续性与备份

Commander Robotics 不应该依赖任何单一 AI 平台、账号或聊天记录。

建议建立三层备份：

## 第一层：本地

保留完整项目目录和 Git 历史。

## 第二层：远程 Git 仓库

定期推送到 GitHub。

## 第三层：独立备份

定期将项目压缩备份到另一块硬盘或独立云存储。

API Key、密码、`.env` 和其他秘密信息不得放入公开仓库。

## 必须维护的项目文档

```text
COMMANDER_ROBOTICS_MASTER_RECORD.md
PROJECT_CHARTER.md
ARCHITECTURE.md
ROADMAP.md
DECISIONS.md
DEVELOPMENT_LOG.md
TESTING.md
NEXT_SESSION.md
AI_HANDOFF.md
```

这些文档不必一次全部写完，可以逐步建立。

其中：

- MASTER_RECORD：项目总档案。
- PROJECT_CHARTER：项目目标与边界。
- ARCHITECTURE：当前真实架构。
- ROADMAP：开发计划。
- DECISIONS：重要技术决策及原因。
- DEVELOPMENT_LOG：开发历史。
- TESTING：测试策略和结果。
- NEXT_SESSION：下一次开发任务。
- AI_HANDOFF：交给其他 AI 的工作说明。

---

# 15. AI 交接协议

如果未来更换 AI、账号、模型或开发环境，接手者必须遵守以下流程。

## 第一步：阅读项目文档

先阅读：

1. `COMMANDER_ROBOTICS_MASTER_RECORD.md`
2. `NEXT_SESSION.md`
3. `ARCHITECTURE.md`
4. `DEVELOPMENT_LOG.md`
5. `TESTING.md`

## 第二步：检查真实项目状态

在 PowerShell 中：

```powershell
cd C:\Users\1\Desktop\commander-robotics

git branch --show-current
git status
git log -5 --oneline
```

## 第三步：检查测试基线

```powershell
py -m pytest -v
```

如果结果与文档不同，先调查差异，不要直接修改代码。

## 第四步：理解当前任务

先检查 `NEXT_SESSION.md` 中的任务和验收标准。

## 第五步：再开始开发

流程：

```text
Inspect
  ↓
Understand
  ↓
Design
  ↓
Implement
  ↓
Test
  ↓
Review
  ↓
Document
  ↓
Commit
  ↓
Backup
```

接手者不得：

- 假设旧聊天记录完整。
- 假设文档一定是最新的。
- 重复安装已经完成的开发环境。
- 未经检查就修改大量文件。
- 未经确认就删除旧接口。
- 把仿真能力描述成真实机器人能力。
- 在没有授权的情况下推送代码或改变分支。

---

# 16. 当前下一步任务

**当前阶段：V4.2 Coordinator Architecture Decoupling。**

V4.2.1 已完成：

- 新增 ExecutionCoordinator.fail_task()。
- 新增 5 项失败任务测试。
- ExecutionCoordinator 测试：29 passed，10 subtests passed。
- 全项目测试：179 passed，1 warning，16 subtests passed。
- 尚未接入旧 TaskCoordinator，尚未建立 RobotExecutionService。

下一步不是立即重写 `coordinator.py`。

先完成：

1. 对照旧版 Robot Execution Integration Tests，核实新旧接口的实际行为差异。
2. 检查新旧失败任务接口的参数、返回值和事件语义。
3. 完成兼容性清单，覆盖多执行会话、独立状态管理、进度与完成事件、事件过滤、返回结构和故障恢复。
4. 确定 RobotExecutionService 的职责、内部状态管理方式和公开接口。
5. 先为兼容层编写测试，再逐步实现委托。
6. 保留旧 TaskCoordinator 接口，避免未经验证的大规模重写。

验收标准：

- 旧测试继续通过。
- 新 ExecutionCoordinator 测试继续通过。
- 多个 execution_id 之间状态隔离。
- 事件语义保持兼容。
- 失败操作不会留下不一致状态。
- 全项目测试不低于当前基线，新增测试除外。
- 不调用真实 AI API。
- 不连接真实机器人。

---

# 17. 最重要的长期原则

Commander Robotics 不应该成为一个只存在于聊天记录里的想法。

它必须成为一个：

- 有代码的项目。
- 有版本历史的项目。
- 有测试的项目。
- 有技术文档的项目。
- 有可运行演示的项目。
- 有真实用户反馈的项目。
- 能由不同开发者或 AI 接手的项目。

AI 可以帮助研究、设计、编程和排错，但项目的技术决策、方向和最终责任必须由项目负责人掌握。

**最终目标不是让某个 AI 永远记住 Commander Robotics，而是让 Commander Robotics 即使更换所有 AI 工具，也能够继续发展。**
