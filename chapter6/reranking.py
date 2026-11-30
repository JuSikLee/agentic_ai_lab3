import os
from pathlib import Path
from langchain_anthropic import ChatAnthropic
from dotenv import load_dotenv

CURRENT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = CURRENT_DIR.parent
ENV_PATH = PROJECT_ROOT / ".env"
load_dotenv(dotenv_path=ENV_PATH, override=True)
api_key = os.getenv("ANTHROPIC_API_KEY")
if not api_key:
	raise RuntimeError("ANTHROPIC_API_KEY가 설정되지 않았습니다.")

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

def rerank_documents(
	question: str,
	documents: list[str],
	top_k: int = 3
) -> list[str]:
	"""검색된 문서를 LLM으로 재평가하여 관련도순으로 정렬한다."""
	doc_list = "\n".join(f"[{i}] {doc[:200]}" for i, doc in enumerate(documents))
	prompt = f"""질문과 관련도가 높은 문서 번호를 순서대로 나열하세요.
	관련 없는 문서는 제외하세요.
	질문: {question}
	문서 목록:
	{doc_list}"""
	result = structured_llm.invoke(prompt)
	# 응답에서 관련도가 높은 문서 index
	indices = result["relevant_indices"][:top_k]
	# 해당 index 의 문서만 반환
	return [documents[i] for i in indices if 0 <= i < len(documents)]

# 예제 문서
documents = [
	"포도는 당분이 많아 피로 회복에 효과적입니다.", # [0] 관련 낮음
	# [1] 관련 높음
	"사과는 비타민 C와 식이섬유가 풍부하여 면역력 강화에 도움을 줍니다.",
	"운동은 근육량을 늘리고 신진대사를 활발하게 합니다.", # [2] 관련 낮음
	# [3] 관련 높음
	"아침에 먹는 사과는 유기산 성분이 소화를 도와 '금사과'라고 불립니다."
]
# 리랭킹 함수 실행
print("--- [Reranking 시작] ---")
question = "아침에 먹는 사과는 어때?"
reranked_docs = rerank_documents(question, documents, top_k=2)
# 결과 출력
print(f"\n질문: {question}")
print("-" * 30)
for i, doc in enumerate(reranked_docs):
	print(f"순위 {i+1}: {doc}")