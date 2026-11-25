import os
from pathlib import Path
from anthropic import Anthropic
from dotenv import load_dotenv
from datetime import datetime

CURRENT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = CURRENT_DIR.parent
ENV_PATH = PROJECT_ROOT / ".env"
load_dotenv(dotenv_path=ENV_PATH, override=True)
api_key = os.getenv("ANTHROPIC_API_KEY")
if not api_key:
    raise RuntimeError("ANTHROPIC_API_KEY가 설정되지 않았습니다.")
client = Anthropic(api_key=api_key)

class CostGuard:
	"""Claude API 호출 비용을 추적하고 제한한다."""
	# claude-sonnet-5 가격 (1M 토큰당, USD). 최신 단가는 공식 가격 페이지에서 확인
	INPUT_COST_PER_M = 2.00        # 기본 입력
	OUTPUT_COST_PER_M = 10.00      # 출력
	CACHE_WRITE_MULTIPLIER = 1.25  # 캐시 쓰기 = 기본 입력 X 1.25 (5분 캐시)
	CACHE_READ_MULTIPLIER = 0.10   # 캐시 읽기(적중) = 기본 입력 X 0.1 (90% 할인)
	def __init__(self, daily_limit_usd: floot = 10.0):
		self.daily_limit = daily_limit_usd
		self.costs: list[dict] = []
	def count_tokens(self, messages: list[dict], system: str = "") -> int:
		"""보낼 메시지의 입력 토큰 수를 count_tokens API로 계산한다."""
		params = {"model": "claude-sonnet-5", "messages": messages}
		if system:
			params["system"] = system
		return client.messages.count_tokens(**params).input_tokens
	def estimate_cost(self, input_tokens: int, output_tokens: int, cache_write_tokens: int = 0, cache_read_tokens: int = 0) -> float:
		"""토큰 종류별 단가를 적용해 비용을 계산한다 (USD)."""
		rate_in = self.INPUT_COST_PER_M / 1_000_000
		rate_out = self.OUTPUT_COST_PER_M / 1_000_000
		cost = input_tokens * rate_in
		cost += output_tokens * rate_out
		cost += cache_write_tokens * rate_in * self.CACHE_WRITE_MULTIPLIER
		cost += cache_read_tokens * rate_in * self.CACHE_READ_MULTIPLIER
		return cost
	def get_daily_total(self) -> float:
		"""오늘 누적 비용을 반환한다."""
		today = datetime.now().date()
		return sum(
			c["cost"] for c in self.costs
			if c["timestamp"].date() == today
		)
	def check_budget(self, estimated_input_tokens: int, max_output_tokens: int = 1024) -> tuple[bool, str]:
		"""호출 전 예산 확인. 출력은 최악의 경우(max_tokens)로 잡는다."""
		daily_total = self.get_daily_total()
		estimated_cost = self.estimate_cost(
			estimated_input_tokens,
			max_output_tokens,
		)
		if daily_total + estimated_cost > self.daily_limit:
			return False, (f"일일 예산 초과 예상: " f"현재 ${daily_total:.4f} + " f"예상 ${estimated_cost:.4f} > " f"한도 ${self.daily_limit:.2f}")
		return True, f"예산 여부: ${self.daily_limit - daily_total:.4f}"
	def record(self, usage) -> float:
		"""API 응답의 usage 객체를 받아 '실제' 비용을 기록한다."""
		# 캐싱을 안 쓰면 두 필드는 없거나 0 → getattr로 안전하게 처리
		cache_write = getattr(usage, "cache_creation_input_tokens", 0) or 0
		cache_read = getattr(usage, "cache_read_input_tokens", 0) or 0
		cost = self.estimate_cost(
			usage.input_tokens, usage.output_tokens, cache_write, cache_read
		)
		self.costs.append({
			"timestamp": datetime.now(),
			"input_tokens": usage.input_tokens,
			"output_tokens": usage.output_tokens,
			"cache_write_tokens": cache_write,
			"cache_read_tokens": cache_read,
			"cost": cost,
		})
		return cost

if __name__ == "__main__":
	# 1. 비용 가드 생성 (하루 한도 $10)
	guard = CostGuard(daily_limit_usd=10.0)
	system = "당신은 친절한 AI 비서입니다."
	messages = [{"role": "user", "content": "파이썬의 리스트와 튜플 차이를 알려줘."}]
	# 2. 보내기 전 입력 토큰을 세고 예산을 확인
	input_tokens = guard.count_tokens(messages, system=system)
	ok, reason = guard.check_budget(input_tokens)
	print(f"입력 토큰: {input_tokens}개")
	print(f"예산 확인: {reason}")
	# 3. 예산을 넘으면 호출하지 않고 중단
	if not ok:
		print("예산 초과로 요청을 보내지 않습니다.")
	else:
		# 4. 실제 API 호출
		response = client.messages.create(
			model="claude-sonnet-5",
			max_tokens=1024,
			system=system,
			messages=messages,
		)
		print("\nAI 응답: ", "".join(b.text for b in response.content if b.type == "text"))
		# 5. 호출 후 응답에 들어 있는 '실제' 사용량을 기록
		guard.record(response.usage)
		# 6. 오늘 누적 비용 출력
		last = guard.costs[-1]
		print(f"\n이번 호출 비용: ${last['cost']:.6f}")
		print(f"오늘 누적 비용: ${guard.get_daily_total():.6f}")