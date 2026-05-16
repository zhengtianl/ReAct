# ReAct Agent

基于 **ReAct（Reasoning + Acting）** 范式的轻量 Agent：模型先输出推理与动作，运行时执行工具并把 **Observation** 写回对话，形成多轮闭环，直至调用结束工具或达到步数上限。

---

## 技术方案

### 1. ReAct 在本项目中的含义

- **Reasoning（推理）**：每一轮由模型输出 `Thought`，说明当前判断与下一步计划。
- **Acting（行动）**：模型输出 `Action` 与 `Action Input`，由运行时映射到具体工具并执行。
- **闭环**：工具返回的字符串作为 **Observation** 以用户消息形式追加到对话历史，再次调用 LLM，直到 `Action` 为 `finish` 或步数耗尽。

该流程与 Yao et al. 提出的 ReAct 论文思路一致：用自然语言轨迹把推理与外部环境（工具）结果交织在一起，降低纯链式推理的幻觉风险。

### 2. 设计要点

| 要点 | 说明 |
|------|------|
| **结构化输出** | 通过系统提示词约束为 `Thought` / `Action` / `Action Input` 三段式，便于正则解析。 |
| **Observation 不外泄** | 提示中明确禁止模型编造 Observation；仅由 `ReActAgent` 在收到工具结果后注入。 |
| **可插拔 LLM** | `LLMClient` 协议（`complete(system, messages) -> str`），默认实现为 OpenAI 兼容 Chat Completions。 |
| **可插拔工具** | `Tool(name, description, run)`；`run` 为 `(str) -> str`。工具清单注入系统提示词，供模型选型。 |
| **终止条件** | 必须注册名为 `finish` 的工具；其 `Action Input` 即面向用户的最终答案。 |
| **健壮性** | 解析失败时下发修复指令重试；未知工具名返回错误 Observation；单步异常捕获为字符串反馈。 |
| **计算器安全** | `calculator` 使用 `ast` 白名单运算节点，避免 `eval` 任意代码执行。 |

### 3. 模块职责

- **`react/prompts.py`**：根据工具列表生成系统提示词。
- **`react/llm.py`**：`OpenAIChatLLM` 与环境变量（`OPENAI_API_KEY`、`OPENAI_MODEL`、`OPENAI_BASE_URL`）。
- **`react/tools.py`**：工具定义与默认工具集（含 `calculator`、`finish`）。
- **`react/agent.py`**：`ReActAgent.run` 主循环、解析、调度与 `AgentResult`。
- **`run_agent.py`**：加载 `.env` 的命令行示例入口。

### 4. 配置与运行

1. 复制 `.env.example` 为 `.env`，配置 `OPENAI_API_KEY`（可选 `OPENAI_MODEL`、`OPENAI_BASE_URL`）。
2. `pip install -r requirements.txt` 后执行 `python run_agent.py`。

---

## 技术架构图

### 模块与依赖关系（静态视图）

```mermaid
flowchart TB
  subgraph Entry["入口"]
    CLI["run_agent.py"]
  end

  subgraph Core["核心编排"]
    AG["ReActAgent"]
    PR["build_system_prompt"]
    PARSE["_parse_model_turn"]
  end

  subgraph Infra["基础设施"]
    LLM["OpenAIChatLLM\n(LLMClient)"]
    API["OpenAI 兼容 API"]
  end

  subgraph Ext["扩展点"]
    TOOLS["Tool 列表\ncalculator / finish / 自定义"]
  end

  CLI --> AG
  AG --> PR
  AG --> PARSE
  AG --> LLM
  AG --> TOOLS
  PR --> TOOLS
  LLM --> API
```

### ReAct 执行流程（运行时视图）

```mermaid
flowchart TD
  A[用户 Query] --> B[组装 system + messages]
  B --> C{步数小于 max_steps?}
  C -->|否| Z[返回超时说明 + 轨迹]
  C -->|是| D[LLM.complete]
  D --> E{解析 Thought/Action/Input 成功?}
  E -->|否| F[assistant + 格式修复 user]
  F --> C
  E -->|是| G{Action 是否为已知工具?}
  G -->|否| H[Observation: 未知工具错误]
  G -->|是| I[执行 tool.run]
  I --> J{Action 是否为 finish?}
  J -->|是| K[AgentResult.answer = Observation]
  J -->|否| L[assistant 原文 + Observation user]
  L --> C
  H --> L
```

