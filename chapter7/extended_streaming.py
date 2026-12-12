import os
from pathlib import Path
from anthropic import Anthropic
from typing import Annotated, Type
from typing import Annotated, TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langchain_anthropic import ChatAnthropic
from langchain_core.tools import tool
from langgraph.prebuilt import ToolNode, tools_condition
from dotenv import load_dotenv

CURRENT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = CURRENT_DIR.parent
ENV_PATH = PROJECT_ROOT / ".env"
load_dotenv(dotenv_path=ENV_PATH, override=True)
api_key = os.getenv("ANTHROPIC_API_KEY")
if not api_key:
    raise RuntimeError("ANTHROPIC_API_KEY가 설정되지 않았습니다.")
client = Anthropic(api_key=api_key)

# 상태 정의
class State(TypedDict):
	messages: Annotated[list, add_messages]
	classification: str    # 분류
	step: int              # 분류
@tool
def add(a: int, b: int) -> int:
	"""두 수를 더한다."""
	return a + b
tools = [add]
llm = ChatAnthropic(model="claude-sonnet-5", streaming=True, thinking={"type": "disabled"}).bind_tools(tools)
def agent(state: State):
	return {"messages": [llm.invoke(state["messages"])]}
work_flow = StateGraph(State)
work_flow.add_node("agent", agent)
work_flow.add_node("tools", ToolNode(tools))
work_flow.add_edge(START, "agent")
work_flow.add_conditional_edges("agent", tools_condition)
work_flow.add_edge("tools", "agent")
graph = work_flow.compile()


for event in graph.stream(
	{"messages": [("user", "3 + 5 계산해줘")]},
	stream_mode="messages"
):
	chunk, metadata = event
	if chunk.content:
		print(chunk.content, end="", flush=True)