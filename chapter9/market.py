from datetime import datetime, timedelta
from config import WATCHLIST
from common import log
import FinanceDataReader as fdr
def _read_closes(symbol: str, lookback_days: int = 12):
	"""심볼의 최근 종가 시리즈를 반환. 휴장일/주말이 섞여 있어도
	실제 거래가 있던 날의 종가만 dropna로 추출"""
	start = (datetime.now() - timedelta(days=lookback_days)).strftime("%Y-%m-%d")
	df = fdr.DataReader(symbol, start)
	if df is None or df.empty or "Close" not in df.columns:
		raise ValueError(f"{symbol}: 응답에 종가(Close)가 없음")
	closes = df["Close"].dropna()
	if len(closes) < 2:
		raise ValueError(f"{symbol}: 비교할 종가가 부족({len(closes)}건)")
	return closes
def fetch_index(symbol: str) -> dict:
	"""지수, 환율의 최근 종가와 전일 대비 등락 계산"""
	closes = _read_closes(symbol)
	# 라이브러리가 제공하는 Change 컬럼을 쓰지 않고,
	# 가장 최근 거래일 종가(last)와 그 직전 종가(prev)로 등락금액(change)을 계산
	last, prev = float(closes.iloc[-1]), float(closes.iloc[-2])
	change = last - prev
	return {
		"last": last,
		"change": change,
		# 등락률(pct)도 직접 공식으로 계산함
		"pct": (change / prev * 100) if prev else 0.0,
		"asof": closes.index[-1].strftime("%Y-%m-%d"),
	}
def fetch_stock(code: str) -> dict:
	"""개별 종목의 종가, 전일 대비 등락, 5일 이동평균 계산
	5일선 대비 위치(vs_ma5)는 단기 추세 판단의 간단한 보조 지표"""
	closes = _read_closes(code, lookback_days=18)
	last, prev = float(closes.iloc[-1]), float(closes.iloc[-2])
	change = last - prev
	ma5 = float(closes.tail(5).mean())
	return {
		"last": last,
		"change": change,
		"pct": (change / prev * 100) if prev else 0.0,
		"ma5": ma5,
		"vs_ma5": (last / ma5 - 1) * 100 if ma5 else 0.0,
		"asof": closes.index[-1].strftime("%Y-%m-%d"),
	}

### [관심 종목 동적 갱신]
def expand_watchlist(top_n: int = 3) -> list:
	"""기존 관심 종목에 그날 크게 움직인(급등·급락) KOSPI 종목을 더한다."""
	base = list(WATCHLIST)
	try:
		snap = fdr.StockListing("KOSPI")
		# 등락률(%) 컬럼. 'Changes'는 등락금액이므로 후보에 넣지 않는다
		rate_col = next((c for c in ("ChangesRatio", "ChagesRatio") if c in snap.columns), None)
		if rate_col is None:
			log.warning("  등락률 컬럼 없음: 기존 목록만 사용")
			return base
		# 급락도 포함하도록 절댓값 기준으로 정렬
		movers = snap.sort_values(rate_col, ascending=False, key=lambda s: s.abs()).head(top_n)
		existing = {w["code"] for w in base}
		for _, row in movers.iterrows():
			code = str(row["Code"]).zfill(6)
			if code not in existing:
				base.append({"code": code, "name": row.get("Name", code)})
	except Exception as e:
		log.warning("  급등락 종목 조회 실패: %s", e)
	return base
