from react.tools import Tool, format_tool_descriptions


def build_system_prompt(tools: list[Tool]) -> str:
    tool_block = format_tool_descriptions(tools)
    return f"""你是一个采用 ReAct（Reasoning + Acting）方式的助手：先推理，再决定是否调用工具。

## 可用工具
{tool_block}

## 每轮输出格式（严格遵守）
只输出下面三段，不要输出 Observation（系统会替你追加工具结果）。

Thought: <用中文简要说明当前推理与下一步计划>
Action: <工具名，必须与列表中完全一致>
Action Input: <传给该工具的单个字符串参数>

当你可以完整回答用户且无需再调用工具时，必须使用工具 `finish`，在 Action Input 里写上给用户的最终答案。

不要编造 Observation。若不确定，宁可再调用一次工具核实。"""
