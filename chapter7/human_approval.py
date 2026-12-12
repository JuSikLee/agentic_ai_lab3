from typing import Annotated
from typing_extensions import TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode, tools_condition
from langgraph.checkpoint.memory import MemorySaver
from langchain_anthropic import ChatAnthropic
from langchain_core.tools import tool
from dotenv import load_dotenv
load_dotenv()
class State(TypedDict):
	messages: Annotated[list, add_messages]
@tool
def send_email(to: str, subject: str, body: str) -> str:
	"""이메일을 발송한다."""
	return f"{to}에게 '{subject}' 이메일 발송 완료"