from __future__ import annotations

import re
from dataclasses import dataclass

from react.llm import LLMClient
from react.prompts import build_system_prompt
from react.tools import DEFAULT_TOOLS, Tool


@dataclass
class AgentResult:
    answer: str
    trajectory: list[str]


_ACTION_RE = re.compile(
    r"Thought:\s*(?P<thought>.+?)\s*Action:\s*(?P<action>\S+)\s*Action Input:\s*(?P<input>.+)",
    re.DOTALL | re.IGNORECASE,
)


def _parse_model_turn(text: str) -> tuple[str, str, str] | None:
    m = _ACTION_RE.search(text.strip())
    if not m:
        return None
    thought = m.group("thought").strip()
    action = m.group("action").strip()
    action_input = m.group("input").strip()
    return thought, action, action_input


class ReActAgent:
    """Thought → Action → Observation 循环，直到调用 finish 或达到步数上限。"""

    def __init__(
        self,
        llm: LLMClient,
        tools: list[Tool] | None = None,
        max_steps: int = 12,
    ) -> None:
        self.llm = llm
        self.tools = tools if tools is not None else list(DEFAULT_TOOLS)
        self.max_steps = max_steps
        self._by_name = {t.name: t for t in self.tools}
        if "finish" not in self._by_name:
            raise ValueError("工具列表必须包含名为 finish 的结束工具。")

    def run(self, user_query: str) -> AgentResult:
        system = build_system_prompt(self.tools)
        messages: list[dict[str, str]] = [{"role": "user", "content": user_query}]
        trajectory: list[str] = []

        for step in range(self.max_steps):
            raw = self.llm.complete(system, messages)
            trajectory.append(f"[模型原始输出 #{step + 1}]\n{raw}")

            parsed = _parse_model_turn(raw)
            if not parsed:
                repair = (
                    "你的上一段回复无法解析。请严格使用格式：\n"
                    "Thought: ...\nAction: <工具名>\nAction Input: <单个字符串>\n"
                    "不要输出 Observation。"
                )
                messages.append({"role": "assistant", "content": raw})
                messages.append({"role": "user", "content": repair})
                continue

            thought, action_name, action_input = parsed
            tool = self._by_name.get(action_name)
            if tool is None:
                names = ", ".join(sorted(self._by_name))
                obs = f"错误：未知工具 `{action_name}`。可用工具：{names}"
            else:
                try:
                    obs = tool.run(action_input)
                except Exception as e:
                    obs = f"工具执行异常：{e}"

            step_log = (
                f"--- 步 {step + 1} ---\n"
                f"Thought: {thought}\n"
                f"Action: {action_name}\n"
                f"Action Input: {action_input}\n"
                f"Observation: {obs}"
            )
            trajectory.append(step_log)

            if action_name == "finish":
                return AgentResult(answer=obs, trajectory=trajectory)

            messages.append({"role": "assistant", "content": raw})
            messages.append({"role": "user", "content": f"Observation: {obs}"})

        return AgentResult(
            answer="已达到最大步数仍未结束。请提高 max_steps 或简化任务。",
            trajectory=trajectory,
        )
