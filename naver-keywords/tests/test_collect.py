import csv, json, subprocess, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import collect

HERE = Path(__file__).resolve().parents[1]


def test_to_num():
    assert collect.to_num("< 10") == 5 and collect.to_num(1230) == 1230 and collect.to_num("2,340") == 2340


def test_sign_matches_known_hmac():
    # HMAC-SHA256("secret", "1700000000000.GET./keywordstool") base64
    import base64, hashlib, hmac
    exp = base64.b64encode(hmac.new(b"secret", b"1700000000000.GET./keywordstool", hashlib.sha256).digest()).decode()
    assert collect.sign("secret", "1700000000000") == exp


def run(tmp, date, items):
    fx = Path(tmp) / f"{date}.json"; fx.write_text(json.dumps(items, ensure_ascii=False), encoding="utf-8")
    subprocess.run([sys.executable, str(HERE / "collect.py"), "--fixture", str(fx), "--data", tmp, "--date", date], check=True)
    return (Path(tmp) / "latest.md").read_text(encoding="utf-8")


def test_report_and_diff():
    with tempfile.TemporaryDirectory() as tmp:
        k = lambda kw, pc, mo, c="중간": {"relKeyword": kw, "monthlyPcQcCnt": pc, "monthlyMobileQcCnt": mo, "compIdx": c}
        run(tmp, "2027-01-04", [k("업소용고기", 300, 900), k("청주식자재", 40, 60), k("삼겹살맛집", 5000, 9000)])
        md = run(tmp, "2027-01-11", [k("업소용고기", 400, 1400), k("청주식자재", "< 10", 30), k("고기도매", 200, 300)])
        assert "| 1 | 업소용고기 | 1,800 |" in md
        assert "삼겹살맛집" not in md            # 사업자 키워드 아님
        assert "새로 나옴" in md                 # 고기도매
        assert "## 많이 오른 키워드" in md and "+600" in md
        assert "| 청주식자재 |" in md
        rows = list(csv.DictReader(open(Path(tmp) / "2027-01-11.csv", encoding="utf-8")))
        assert rows[0]["keyword"] == "업소용고기"
