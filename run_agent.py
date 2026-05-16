"""命令行运行 ReAct Agent。需配置 OPENAI_API_KEY。"""

from dotenv import load_dotenv

from react.agent import ReActAgent
from react.llm import OpenAIChatLLM


def main() -> None:
    load_dotenv()
    llm = OpenAIChatLLM()
    agent = ReActAgent(llm=llm)
    query = input("请输入任务（回车使用示例）: ").strip() or "帮我算 (128 + 256) * 2 - 50 等于多少，并一句话说明结果。"
    result = agent.run(query)
    print("\n========== 轨迹 ==========\n")
    for block in result.trajectory:
        print(block)
        print()
    print("========== 最终答案 ==========")
    print(result.answer)


if __name__ == "__main__":
    main()
