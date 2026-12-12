import os
from pathlib import Path
from anthropic import Anthropic
from typing import Annotated, TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langchain_anthropic import ChatAnthropic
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
# LLM
llm = ChatAnthropic(model="claude-sonnet-5", streaming=True)
# 노드
def chatbot(state: State):
	response = llm.invoke(state["messages"])
	return {"messages": [response]}
# 그래프 구성
work_flow = StateGraph(State)
work_flow.add_node("chatbot", chatbot)
work_flow.add_edge(START, "chatbot")
work_flow.add_edge("chatbot", END)
graph = work_flow.compile()

for event in graph.stream(
	{"messages": [("user", "AI가 세상을 바꾸는 이유 3가지만 말해줘")]},
	stream_mode="messages"
):
	chunk, metadata = event
	if chunk.content:
		print(chunk.content, end="", flush=True)