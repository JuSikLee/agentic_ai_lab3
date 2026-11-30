from langchain_anthropic import ChatAnthropic
from dotenv import load_dotenv
load_dotenv()
# LLM에서 응답받을 JSON 포맷
RERANK_SCHEMA = {
	"title": "RerankResult",
	"description": "질문과 관련도가 높은 순서대로 정렬된 문서 인덱스 목록.",
	"type": "object",
	"properties": {
		"relevant_indices": {
			"type": "array",
			"items": {"type": "integer"},
			"description": "관련도 높은 순서로 정렬된 문서 인덱스. " "관련 없는 문서는 제외.",
		}
	},
	"required": ["relevant_indices"],
}
# LLM 초기화
llm = ChatAnthropic(model="claude-sonnet-5")
structured_llm = llm.with_structured_output(RERANK_SCHEMA)