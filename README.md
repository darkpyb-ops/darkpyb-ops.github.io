# 데일리 생활정책 브리핑 (100% GitHub 무인 자동화 블로그)

별도의 유료 서버나 외부 데이터베이스 없이 **오직 GitHub(GitHub Actions + GitHub Pages + Git 저장소)**만으로 매일 아침 새로운 법규·세금·정부 혜택 정보를 수집·요약·검증하여 웹 블로그로 자동 발행하는 시스템입니다.

---

## 핵심 특징

1. **100% GitHub 단독 운영 (서버비 0원)**
   - **스케줄러**: GitHub Actions (`매일 아침 07:30 KST` 자동 구동 + 수동 원클릭 실행 지원)
   - **웹 호스팅**: GitHub Pages (모바일 최적화 뉴스레터·매거진 UI, 다크모드, 실시간 키워드·분야 필터, RSS 피드, Sitemap 자동 생성)
   - **상태 저장(중복 방지)**: `data/seen_ids.json` 및 `content/posts/` 폴더에 Git 커밋으로 자동 기록
   - **외부 패키지 의존성 Zero**: Python 표준 라이브러리만으로 구축되어 패키지 버전 충돌로 자동화가 멈추는 일이 없습니다.

2. **환각(Hallucination) 방지 3중 안전장치**
   - **정부 공식 소스만 수집**: 공공데이터포털(`정책브리핑 정책뉴스 API`, `보조금24 공공서비스 API`), 법제처(`국가법령정보 API`), 월별 세무·바우처 캘린더(`data/seasonal_calendar.json`) 연동
   - **2-Pass AI 검증**: Gemini 1차 요약 작성 후 → 2차 팩트체크 프롬프트(`temperature=0.0`)가 원문 대비 금액·세율·연령·날짜 일치 여부를 재검증
   - **공식 링크 강제 매핑**: AI가 URL을 생성하지 않고, 코드가 원문 API의 공식 URL을 직접 주입하여 깨진 링크를 원천 차단

---

## 5분 만에 내 GitHub에 올리고 자동화 켜는 방법

### 1단계: GitHub 저장소 생성 및 코드 업로드
1. GitHub에서 새 저장소(Public 권장 — 무료 계정에서 GitHub Pages 무료 사용 가능)를 만듭니다. (예: `daily-policy-briefing`)
2. 이 폴더에서 아래 명령어로 업로드합니다:
   ```bash
   git init
   git add .
   git commit -m "feat: initial setup for daily policy briefing automation"
   git branch -M main
   git remote add origin https://github.com/<내아이디>/<저장소이름>.git
   git push -u origin main
   ```

### 2단계: GitHub Pages 배포 소스를 `GitHub Actions`로 변경
1. GitHub 저장소 상단 **[Settings]** → 왼쪽 메뉴 **[Pages]** 클릭
2. **Build and deployment** 아래 **Source** 드롭다운을 `Deploy from a branch`에서 **`GitHub Actions`**로 변경합니다.

### 3단계: API 키 등록 (`Settings` → `Secrets and variables` → `Actions`)
**[New repository secret]** 버튼을 눌러 아래 키를 등록합니다:

| Secret 이름 | 필수 여부 | 발급처 (모두 무료) |
| :--- | :---: | :--- |
| `GEMINI_API_KEY` | **필수** | [Google AI Studio](https://aistudio.google.com/apikey)에서 즉시 발급 |
| `DATA_GO_KR_API_KEY` | **권장** | [공공데이터포털](https://www.data.go.kr) 가입 후 아래 2개 API 활용신청(자동승인):<br>1) `문화체육관광부_정책브리핑_정책뉴스_API`<br>2) `행정안전부_대한민국 공공서비스(혜택) 정보` |
| `LAW_GO_KR_OC` | 선택 | [국가법령정보 공동활용](https://open.law.go.kr) 가입 시 사용한 이메일 아이디(`@` 앞부분) |

*(선택) 블로그 제목을 바꾸고 싶다면 같은 화면의 **[Variables]** 탭에서 `SITE_TITLE`, `SITE_SUBTITLE` 변수를 추가하면 코드 수정 없이 반영됩니다.*

### 4단계: 첫 테스트 실행 확인
1. 저장소 상단 **[Actions]** 탭 클릭 → 왼쪽 **`Daily Policy Briefing & GitHub Pages Deploy`** 선택
2. 오른쪽 **[Run workflow]** 버튼 클릭
   - API 키 승인 전이라도 **`API 키 없이 샘플 데이터로 테스트 실행 (--demo)`** 체크박스를 켜고 실행하면 즉시 웹사이트가 배포됩니다!
3. 완료 후 생성된 `https://<내아이디>.github.io/<저장소이름>/` 주소로 접속해 내 브리핑 사이트를 확인하세요. 이후부터는 매일 아침 07시 30분에 자동으로 새 글이 올라갑니다.

---

## 내 컴퓨터(Mac)에서 미리 실행·미리보기

```bash
# 1. 단위 테스트 실행
python3 -m unittest discover -s tests -v

# 2. 샘플 데이터로 첫 호 발행 및 정적 웹사이트(site/) 생성
python3 -m src.main --demo --force

# 3. 로컬 브라우저에서 생성된 웹 블로그 미리보기 (http://localhost:8000)
python3 -m http.server 8000 --directory site
```

---

## 디렉터리 구조

```text
├── .github/workflows/
│   └── daily_briefing.yml     # 매일 07:30 KST 자동 수집·요약·커밋·Pages 배포 워크플로
├── content/posts/             # 매일 자동 누적되는 일자별 브리핑 원본 (JSON + Markdown)
├── data/
│   ├── seen_ids.json          # 기발행 항목 ID 기록 (중복 포스팅 자동 방지)
│   └── seasonal_calendar.json # 1~12월 필수 세무·바우처·생활법령 캘린더
├── src/
│   ├── collectors.py          # 정책브리핑·보조금24·법제처 Open API 수집기
│   ├── summarizer.py          # Gemini 2단계(요약 + 숫자검증) 브리핑 생성기
│   ├── storage.py             # Git 기반 포스트·상태 저장 관리
│   ├── site_builder.py        # 반응형 웹 블로그 + RSS + Sitemap 생성기
│   └── main.py                # CLI 실행 엔트리포인트
└── tests/
    └── test_pipeline.py       # 파서·검증기·사이트 빌더 테스트
```
