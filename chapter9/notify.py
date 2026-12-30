import json
import requests
from dotenv import dotenv_values, set_key
from common import with_retry, log
from config import ENV_PATH
KAKAO_TOKEN_URL = "https://kauth.kakao.com/oauth/token"
KAKAO_SEND_URL = "https://kapi.kakao.com/v2/api/talk/memo/default/send"
SLACK_LIMIT = 3500

def _post(name: str, url: str, **kwargs):
	"""POST 요청. 예외 메시지에 URL(Webhook 비밀값)이 남지 않게 바꿔서 던진다."""
	try:
		r = requests.post(url, timeout=10, **kwargs)
	except requests.RequestException as e:
		raise RuntimeError(f"{name} 요청 실패: {type(e).__name__}") from None
	if not r.ok:
		raise RuntimeError(f"{name} 응답 오류 {r.status_code}: {r.text[:300]}")
	return r

def _split_text(text: str, limit: int = SLACK_LIMIT) -> list:
	"""가능하면 줄 경계에서 limit 이하 조각으로 나눈다."""
	chunks = []
	while len(text) > limit:
		cut = text.rfind("\n", 0, limit)
		if cut <= 0:
			cut = limit
		chunks.append(text[:cut])
		text = text[cut:].lstrip("\n")
	chunks.append(text)
	return chunks

@with_retry(tries=2)
def _send_slack_chunk(text: str, webhook: str) -> None:
	_post("Slack", webhook, json={"text": text})

def send_slack(text: str, webhook: str) -> None:
	if not webhook:
		raise ValueError("SLACK_WEBHOOK_URL 미설정")
	# 길면 잘라 버리지 않고 여러 메시지로 나눠 보낸다(재시도는 조각 단위).
	for chunk in _split_text(text):
		_send_slack_chunk(chunk, webhook)

def _refresh_kakao_token(rest_api_key: str, client_secret: str, refresh_token: str) -> str:
	"""refresh_token으로 새 access_token을 발급받는다
	access_token은 만료 기간이 짧아서, 실행할 때마다 토큰을 새로 받는 것이 안전"""
	data = {
		"grant_type": "refresh_token",
		"client_id": rest_api_key,
		"refresh_token": refresh_token,
		"client_secret": client_secret
	}
	tokens = _post("Kakao 토큰", KAKAO_TOKEN_URL, data=data).json()
	# refresh token 만료가 가까우면 새 토큰이 함께 온다. 저장하지 않으면 결국 만료된다.
	if tokens.get("refresh_token"):
		try:
			set_key(ENV_PATH, "KAKAO_REFRESH_TOKEN", tokens["refresh_token"])
			log.info("  새 Kakao refresh token을 .env에 저장")
		except OSError as e:
			log.warning("  Kakao refresh token 저장 실패: %s", e)
	return tokens["access_token"]
def send_kakao(text: str, rest_api_key: str, client_secret: str, refresh_token: str) -> None:
	"""카카오톡 '나에게 보내기'. 텍스트 템플릿은 최대 200자까지만 표시되므로 한 줄 요약 같은 핵심만 담아 보낸다(전체 본문은 슬랙으로 전송)."""
	if not (rest_api_key and refresh_token):
		raise ValueError("KAKAO_REST_API_KEY 또는 KAKAO_REFRESH_TOKEN 미설정")
	# 스케줄러처럼 오래 실행 중일 때를 위해 .env의 최신 토큰을 우선 사용
	refresh_token = dotenv_values(ENV_PATH).get("KAKAO_REFRESH_TOKEN") or refresh_token
	access_token = _refresh_kakao_token(rest_api_key, client_secret, refresh_token)
	template = {
		"object_type": "text",
		"text": text[:200],
		"link": {"web_url": "https://m.stock.naver.com",
				"mobile_web_url": "https://m.stock.naver.com"},
		"button_title": "시세 보기",
	}
	headers = {"Authorization": f"Bearer {access_token}"}
	data = {"template_object": json.dumps(template, ensure_ascii=False)}
	r = _post("Kakao 전송", KAKAO_SEND_URL, headers=headers, data=data)
	# 카카오는성공 시 result_code 0을 돌려줍니다.
	if r.json().get("result_code") != 0:
		raise RuntimeError(f"카카오 전송 실패: {r.text}")