# AGENTS.md — Harness Engineering Contract (System of Record)

이 문서는 **데일리 생활정책 브리핑(`darkpyb-ops.github.io`)** 저장소를 수정하거나 운영하는 모든 AI 에이전트(Antigravity, Grok Bot 등)가 반드시 준수해야 하는 **하네스 가이드라인 및 불변 계약(Invariants)**입니다.

---

## 1. 아키텍처 불변 규칙 (Hard Constraints / Guardrails)

1. **Zero Third-Party Dependency 원칙**
   - `requirements.txt`에 외부 pip 패키지를 추가하지 마세요.
   - GitHub Actions 장기 무인 운영 중 패키지 버전 충돌로 발송이 중단되는 것을 막기 위해 **Python 3.10+ 표준 라이브러리(`urllib`, `json`, `xml.etree`, `dataclasses`, `unittest` 등)**만 사용합니다.
2. **SEO 소유권 확인 메타태그 절대 보존 (`src/site_builder.py`)**
   - `_render_layout()` 내부 `<head>`의 아래 두 메타태그는 Google Search Console 및 네이버 서치어드바이저 소유권 유지에 필수이므로 **절대 삭제하거나 값을 변경하지 마세요**:
     - `<meta name="google-site-verification" content="WNeliHvJiYr8f5ap7gdINqKD2b3sm8LRc7n4EWnV0GM" />`
     - `<meta name="naver-site-verification" content="a11534c7d8f9561bf80e0cce91f68e696a94ace6" />`
   - `validate_site_integrity()` 센서가 빌드 시 이 두 태그의 존재 여부를 강제 검사합니다.
3. **공식 출처 URL 결정론적 주입 (`src/summarizer.py`)**
   - LLM이 `source_url`을 직접 생성하도록 허용하지 마세요. 반드시 `_enforce_exact_source_metadata()`를 통해 `RawPolicyItem.url`의 공식 `https://` 주소만 주입해야 합니다.
4. **숫자 환각 차단 센서 우회 금지 (`src/harness.py`)**
   - 세금·지원금·법규 특성상 원문에 없는 금액(`만 원`, `억 원`), 비율(`%`), 연령(`세`) 생성은 치명적입니다. `validate_briefing_contract()`를 약화하거나 비활성화하지 마세요.

---

## 2. 필수 검증 센서 명령어 (Verification Gates)

코드를 수정한 뒤 커밋·배포하기 전 반드시 아래 두 명령어가 **종료 코드 `0`**으로 통과하는지 확인해야 합니다:

```bash
# 1. 하네스 센서·파서·자가복구 단위 테스트 실행
python3 -m unittest discover -s tests -v

# 2. 데모 빌드 및 정적 사이트 무결성 게이트(Site Integrity Gate) 통과 확인
python3 -m src.main --demo --force
```

---

## 3. 관측성 엔드포인트 (Observability for Monitoring Bots)

주간·일간 모니터링 에이전트(예: Grok Bot)는 다음 공개 JSON 엔드포인트로 시스템 건전성을 점검합니다:

- `https://darkpyb-ops.github.io/status.json`: 최근 7회 하네스 실행 상태(`healthy` / `healed` / `fallback`), AI 시도 횟수, 센서 적발·자가치유 내역
- `https://darkpyb-ops.github.io/issues.json`: 최근 발행된 브리핑 원문 구조화 데이터
