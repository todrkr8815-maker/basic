"""네이버 검색광고 API로 사업자 대상 고기·식자재 키워드의 월간 검색량을 모은다.

매번 data/YYYY-MM-DD.csv 에 스냅샷을 남기고, data/latest.md 에
사업자 키워드 순위, 새로 나타난 키워드, 지난 수집보다 크게 오르내린 키워드를 정리한다.

필요한 환경변수 (GitHub Secrets):
  NAVER_AD_API_KEY      검색광고 API 액세스라이선스
  NAVER_AD_SECRET_KEY   검색광고 API 비밀키
  NAVER_AD_CUSTOMER_ID  검색광고 고객 ID (CUSTOMER_ID)
"""
import argparse, base64, csv, datetime as dt, hashlib, hmac, json, os, sys, time
import urllib.error, urllib.parse, urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
API = "https://api.searchad.naver.com"
URI = "/keywordstool"
KST = dt.timezone(dt.timedelta(hours=9))


def to_num(v):
    """'< 10' 같은 값은 5로 본다. 표시할 때는 <10 으로 되돌린다."""
    if isinstance(v, (int, float)):
        return int(v)
    v = str(v).replace(",", "").strip()
    if v.startswith("<"):
        return 5
    try:
        return int(float(v))
    except ValueError:
        return 0


def sign(secret, ts, method="GET", uri=URI):
    msg = f"{ts}.{method}.{uri}".encode()
    return base64.b64encode(hmac.new(secret.encode(), msg, hashlib.sha256).digest()).decode()


def fetch(hints, key, secret, customer, tries=4):
    q = urllib.parse.urlencode({"hintKeywords": ",".join(hints), "showDetail": "1"})
    for i in range(tries):
        ts = str(int(time.time() * 1000))
        req = urllib.request.Request(f"{API}{URI}?{q}", headers={
            "X-Timestamp": ts, "X-API-KEY": key, "X-Customer": str(customer),
            "X-Signature": sign(secret, ts)})
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r).get("keywordList", [])
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", "replace")[:300]
            if e.code == 429 or e.code >= 500:
                time.sleep(3 * (i + 1)); continue
            raise SystemExit(f"검색광고 API 오류 {e.code}: {body}")
        except urllib.error.URLError:
            time.sleep(3 * (i + 1))
    raise SystemExit("검색광고 API에 연결하지 못했습니다.")


def collect(cfg, key, secret, customer):
    rows = {}
    hints = [h.replace(" ", "") for h in cfg["hint"]]
    for i in range(0, len(hints), 5):
        chunk = hints[i:i + 5]
        for k in fetch(chunk, key, secret, customer):
            kw = k.get("relKeyword", "").strip()
            if not kw:
                continue
            pc, mo = to_num(k.get("monthlyPcQcCnt")), to_num(k.get("monthlyMobileQcCnt"))
            if kw not in rows:
                rows[kw] = {"keyword": kw, "pc": pc, "mobile": mo, "total": pc + mo,
                            "comp": k.get("compIdx", ""), "seed": "|".join(chunk)}
        time.sleep(1)
    return list(rows.values())


def is_b2b(kw, cfg):
    return any(w in kw for w in cfg["b2b_words"])


def region_of(kw, cfg):
    return next((r for r in cfg["regions"] if r in kw), "")


def show(n):
    return "<10" if n == 5 else f"{n:,}"


def load_prev(data_dir, today):
    files = sorted(p for p in data_dir.glob("20*.csv") if p.stem < today)
    if not files:
        return None, {}
    with open(files[-1], encoding="utf-8") as f:
        return files[-1].stem, {r["keyword"]: int(r["total"]) for r in csv.DictReader(f)}


def report(rows, cfg, today, prev_date, prev):
    b2b = sorted((r for r in rows if is_b2b(r["keyword"], cfg)), key=lambda r: -r["total"])
    L = [f"# 사업자 키워드 수집 {today}", "",
         f"- 모은 키워드 {len(rows)}개, 그중 사업자 키워드 {len(b2b)}개",
         f"- 검색량은 네이버 검색광고 기준 최근 30일 월간 검색수(PC+모바일). '<10'은 10회 미만.",
         f"- 비교 기준: {prev_date or '이전 수집 없음 (첫 수집)'}", "",
         "## 사업자 키워드 상위 50", "", "| 순위 | 키워드 | 월간 검색수 | 모바일 | 경쟁 | 지역 | 지난번 대비 |", "|---|---|---|---|---|---|---|"]
    for i, r in enumerate(b2b[:50], 1):
        p = prev.get(r["keyword"])
        d = "새로 나옴" if prev and p is None else ("" if p is None else f"{r['total'] - p:+,}")
        L.append(f"| {i} | {r['keyword']} | {show(r['total'])} | {show(r['mobile'])} | {r['comp']} | {region_of(r['keyword'], cfg)} | {d} |")
    reg = [r for r in b2b if region_of(r["keyword"], cfg)]
    L += ["", "## 충청권 지역 키워드", "", "| 키워드 | 월간 검색수 | 경쟁 |", "|---|---|---|"]
    L += [f"| {r['keyword']} | {show(r['total'])} | {r['comp']} |" for r in reg[:40]] or ["| (없음) | | |"]
    if prev:
        moved = []
        for r in b2b:
            p = prev.get(r["keyword"])
            if p and max(p, r["total"]) >= 50:
                moved.append((r["total"] - p, (r["total"] - p) / p, r, p))
        up = sorted((m for m in moved if m[0] > 0), key=lambda m: -m[1])[:15]
        down = sorted((m for m in moved if m[0] < 0), key=lambda m: m[1])[:15]
        L += ["", "## 많이 오른 키워드 (지난번 대비)", "", "| 키워드 | 지난번 | 이번 | 변화 |", "|---|---|---|---|"]
        L += [f"| {r['keyword']} | {show(p)} | {show(r['total'])} | {d:+,} ({pct:+.0%}) |" for d, pct, r, p in up] or ["| (없음) | | | |"]
        L += ["", "## 많이 내린 키워드 (지난번 대비)", "", "| 키워드 | 지난번 | 이번 | 변화 |", "|---|---|---|---|"]
        L += [f"| {r['keyword']} | {show(p)} | {show(r['total'])} | {d:+,} ({pct:+.0%}) |" for d, pct, r, p in down] or ["| (없음) | | | |"]
    return "\n".join(L) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fixture", help="API 대신 읽을 JSON (테스트용)")
    ap.add_argument("--data", default=str(HERE / "data"))
    ap.add_argument("--date", default=dt.datetime.now(KST).strftime("%Y-%m-%d"))
    a = ap.parse_args()
    cfg = json.loads((HERE / "seeds.json").read_text(encoding="utf-8"))
    data = Path(a.data); data.mkdir(parents=True, exist_ok=True)
    if a.fixture:
        raw = json.loads(Path(a.fixture).read_text(encoding="utf-8"))
        rows = [{"keyword": k["relKeyword"], "pc": to_num(k["monthlyPcQcCnt"]), "mobile": to_num(k["monthlyMobileQcCnt"]),
                 "total": to_num(k["monthlyPcQcCnt"]) + to_num(k["monthlyMobileQcCnt"]), "comp": k.get("compIdx", ""), "seed": "fixture"} for k in raw]
    else:
        env = [os.environ.get(n, "").strip() for n in ("NAVER_AD_API_KEY", "NAVER_AD_SECRET_KEY", "NAVER_AD_CUSTOMER_ID")]
        if not all(env):
            raise SystemExit("NAVER_AD_API_KEY, NAVER_AD_SECRET_KEY, NAVER_AD_CUSTOMER_ID 를 GitHub Secrets에 넣어 주세요.")
        rows = collect(cfg, *env)
    prev_date, prev = load_prev(data, a.date)
    rows.sort(key=lambda r: -r["total"])
    with open(data / f"{a.date}.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["keyword", "pc", "mobile", "total", "comp", "seed"]); w.writeheader(); w.writerows(rows)
    (data / "latest.md").write_text(report(rows, cfg, a.date, prev_date, prev), encoding="utf-8")
    print(f"{len(rows)}개 저장 → {data / (a.date + '.csv')}")


if __name__ == "__main__":
    main()
