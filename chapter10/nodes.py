from langgraph.graph import END
from langgraph.types import interrupt, Command
from config import SCHEMA_HINT, EXEC_TIMEOUT, MAX_RETRIES, MAX_REVIEW
from state import llm, KERNEL, MEMORY, AnalystState
from safety import find_risky
# [생성] 코드 생성 노드 - 세 가지 모드로 자기수정을 구현한다.
#  (a) 최초: 질문 + 과거 성공 사례       > 계층 1(외부 메모리)
#  (b) 에러 수정: 직전 코드 + 트레이스백       > 계층 2(코드, 실행)
#  (c) 검토 반영: 리뷰 피드백       > 계층 1, 4(자기검토, 원칙)
SYSTEM = """당신은 시니어 데이터 분석가입니다. DuckDB 연결 'con'과 동일 데이터의
pandas 'df'가 이미 메모리에 있습니다. 집계는 가급적 con.sql(\"...\").df() 로,
가공, 시각화는 pandas/matplotlib으로 하세요.
규칙:
1. con, df는 이미 존재하므로 다시 만들지 마세요.
2. 답이 되는 값은 반드시 print()로 출력하세요.
3. 차트가 필요하면 matplotlib로 그리세요(plt.show(), savefig 없이도 자동 표시됨).
4. 코드 외의 설명, 마크다운 코드펜스는 쓰지 마세요.
5. 파일 쓰기, 외부 네트워크, 시스템 명령은 사용자가 명시적으로 요청할 때만 쓰세요.
{schema}"""
FEWSHOT_TMPL = """\n\n[참고: 과거 비슷한 질문의 성공 코드]
	질문: {q}\n코드:\n{code}"""
RETRY_TMPL = """직전 코드가 에러로 실패했습니다.
	에러를 보고 고친 코드를 다시 쓰세요.
	[직전 코드]\n{code}\n\n[에러]\n{error}\n{traceback}"""
REVISE_TMPL = """직전 분석이 검토에서 보완 요청을 받았습니다.
	아래 피드백을 반영해 코드를 다시 쓰세요.
	[직전 코드]\n{code}\n\n[검토 피드백]\n{feedback}"""
def _extract_code(content) -> str:
	t = content if isinstance(content, str) else "".join(
		b.get("text", "") for b in content if isinstance(b, dict))
	t = t.strip()
	if t.startswith("```"):
		t = t.split("```")[1]
		if t.startswith("python"):
			t = t[len("python"):]
	return t.strip()
def codegen(state: AnalystState) -> dict:
	system = SYSTEM.format(schema=SCHEMA_HINT)
	if state.get("error"):                # (b) 에러 수정
		user = RETRY_TMPL.format(code=state["code"], error=state["error"], traceback=state["traceback"][:1500])
	elif state.get("review_feedback"):    # (c) 검토 반영
		user = REVISE_TMPL.format(code=state["code"], feedback=state["review_feedback"])
	else:                                 # (a) 최초 + 과거 사례
		user = state["question"]
		for ex in state.get("few_shots", []):
			system += FEWSHOT_TMPL.format(q=ex["question"], code=ex["code"])
	res = llm.invoke([{"role": "system", "content": system}, {"role": "user", "content": user}])
	code = _extract_code(res.content)
	return {"code": code, "risky": find_risky(code), "code_attempts": state.get("code_attempts", 0) + 1, "review_feedback": ""}  # 피드백은 1회 소비 후 비운다