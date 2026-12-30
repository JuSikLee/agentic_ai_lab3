import calendar, urllib.parse
from config import NEWS_RSS
from datetime import datetime, timezone
from common import with_retry
import feedparser
def _lookback_hours() -> int:
	"""월요일에는 금요일 장 마감 이후 뉴스까지 보도록 72시간"""
	return 72 if datetime.now().weekday() == 0 else 24
def _is_recent(entry, hours: int | None = None) -> bool:
	"""발행 시각이 최근 hours 시간 이내인지 확인 (긴밤 뉴스만 추리기)"""
	hours = hours or _lookback_hours()
	pp = entry.get("published_parsed")
	if not pp:
		return True   # 시각 정보가 없으면 일단 포함
	published = datetime.fromtimestamp(calendar.timegm(pp), tz=timezone.utc)
	return (datetime.now(timezone.utc) - published).total_seconds() <= hours * 3600
@with_retry(tries=2, delay=2.0)
def fetch_news(keyword: str, max_items: int = 3) -> list:
	url = NEWS_RSS.format(q=urllib.parse.quote(keyword))
	feed = feedparser.parse(url)
	# bozo=1 이면서 항목도 없으면 파싱 실패로 간주
	if getattr(feed, "bozo", 0) and not feed.entries:
		raise ValueError(f"'{keyword}' RSS 파싱 실패")
	items = []
	for e in feed.entries:
		if not _is_recent(e):
			continue
		items.append({
			"keyword": keyword,
			# 구글 뉴스 제목은 '기사 제목 - 언론사' 형태
			"title": e.get("title", "").strip(),
			"source": (e.get("source") or {}).get("title", ""),
			"link": e.get("link", ""),
			"published": e.get("published", ""),
		})
		if len(items) >= max_items:
			break
	return items