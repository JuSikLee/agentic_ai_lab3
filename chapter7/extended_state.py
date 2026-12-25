import os
from pathlib import Path
from anthropic import Anthropic
from typing import TypedDict, Annotated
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

# 상태 커스터마이징
class ExtendedState(TypedDict):
	messages: Annotated[list, add_messages]
	classification: str    # 분류
	step: int              # 분류
llm = ChatAnthropic(model="claude-sonnet-5")
# 분류 함수
def classify(state: ExtendedState):
	user_msg = state["messages"][-1].content
	res = llm.invoke(f"""
	질문을 다음 중 하나로 분류한다:
	tech / business / general
	질문: {user_msg}
	""")
	return {
		"classification": res.content.strip(),
		"step": state.get("step", 0) + 1
	}
# 응답 함수
def respond(state: ExtendedState):
	category = state["classification"]
	res = llm.invoke(f"""
	당신은 {category} 전문가 입니다.
	질문에 전문지식을 활용해서 답합니다:
	{state["messages"][-1].content}
	""")
	return {
		"messages": [res],
		"step": state["step"] + 1
	}
# 그래프
work_flow = StateGraph(ExtendedState)
work_flow.add_node("classify", classify)
work_flow.add_node("respond", respond)
work_flow.add_edge(START, "classify")
work_flow.add_edge("classify", "respond")
work_flow.add_edge("respond", END)
graph = work_flow.compile()
# 실행
result = graph.invoke({
	"messages": [("user", "랭그래프가 뭐야?")]
})
print("분류:", result["classification"])
print("단계:", result["step"])
print("응답:", result["messages"][-1].content[:100])