# 네이버 사업자 키워드 검색량 수집

매주 **월요일 오전 6시 30분**에 네이버 검색광고 키워드 도구에서
업소용 고기·고기 도매·식자재 납품 같은 **사업자 키워드의 월간 검색수**를 모아 저장합니다.

- `data/YYYY-MM-DD.csv`: 그 주에 모은 키워드 전체 (PC·모바일 검색수, 경쟁 정도)
- `data/latest.md`: 사업자 키워드 상위 50, 충청권 지역 키워드, 지난주보다 많이 오르거나 내린 키워드

블로그 원고를 쓸 때 이 결과를 보고 키워드 후보를 골라 **사장님 검토를 받은 뒤** 글에 반영합니다.

## 설정 (한 번만)

### 1. 검색광고 API 키 받기
1. [네이버 검색광고](https://searchad.naver.com) 로그인 (광고 계정이 없으면 무료로 만들 수 있고, 광고를 집행하지 않아도 됩니다)
2. **도구 → API 사용 관리** → **네이버 검색광고 API 서비스 신청**
3. 화면에 나오는 세 가지를 확인합니다: **CUSTOMER_ID**, **액세스라이선스**, **비밀키**

### 2. GitHub에 넣기
저장소 → **Settings → Secrets and variables → Actions → New repository secret** 으로 아래 셋을 만듭니다.

| 이름 | 값 |
|---|---|
| `NAVER_AD_CUSTOMER_ID` | CUSTOMER_ID |
| `NAVER_AD_API_KEY` | 액세스라이선스 |
| `NAVER_AD_SECRET_KEY` | 비밀키 |

### 3. 첫 실행
저장소 → **Actions → 네이버 사업자 키워드 검색량 수집 → Run workflow**.
끝나면 `naver-keywords/data/latest.md` 가 생깁니다.

## 씨앗 키워드 바꾸기
`seeds.json` 의 `hint` 에 키워드를 넣거나 뺍니다 (띄어쓰기 없이). 네이버가 씨앗마다 연관 키워드를 함께 돌려줍니다.
`b2b_words` 에 들어간 말이 포함된 키워드만 "사업자 키워드"로 순위에 올립니다.
