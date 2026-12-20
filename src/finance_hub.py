"""맞춤 금융·절세 혜택(IRP·ISA·노란우산·청년도약·지자체 통장) 허브 페이지 빌더."""

from __future__ import annotations

import html
from dataclasses import dataclass


@dataclass(frozen=True)
class FinanceBenefitItem:
    code: str
    title: str
    category: str
    ages: tuple[str, ...]  # "청년" | "중장년" | "어르신"
    jobs: tuple[str, ...]  # "직장인" | "자영업자·소상공인" | "프리랜서·무직"
    regions: tuple[str, ...]  # "전국" | "서울" | "경기" | ...
    headline_perk: str
    one_line_summary: str
    key_benefits: tuple[str, ...]
    eligibility: str
    caution: str
    source_label: str
    source_url: str


FINANCE_BENEFIT_ITEMS: tuple[FinanceBenefitItem, ...] = (
    FinanceBenefitItem(
        code="01",
        title="IRP (개인형 퇴직연금) 세액공제 & 퇴직소득세 감면",
        category="절세·노후",
        ages=("청년", "중장년", "어르신"),
        jobs=("직장인", "자영업자·소상공인", "프리랜서·무직"),
        regions=("전국",),
        headline_perk="연 최대 900만 원 세액공제 (16.5% / 13.2%)",
        one_line_summary="연금저축과 합산해 연간 최대 900만 원까지 연말정산·종합소득세 세액공제를 받고, 55세 이후 연금 수령 시 저율 과세되는 대표 절세 계좌입니다.",
        key_benefits=(
            "세액공제율: 총급여 5,500만 원 이하(종합소득 4,500만 원 이하) 16.5% · 초과 시 13.2% 적용 (최대 148만 5천 원~118만 8천 원 환급 효과)",
            "퇴직급여 절세: 퇴직금을 IRP로 수령해 만 55세 이후 연금으로 받으면 퇴직소득세의 30%(11년차 이후 수령분 40%) 감면",
            "운용 수익 과세이연: 계좌 내 ETF·예금·채권 매매 차익과 배당을 인출 시점까지 과세하지 않고 재투자",
        ),
        eligibility="소득이 있는 직장인, 자영업자(개인사업자), 프리랜서 및 퇴직급여 수령 예정자 (연간 총 납입한도 전 금융기관 합산 1,800만 원)",
        caution="만 55세 이전 중도 해지 시 세액공제 받은 원금과 운용수익에 기타소득세 16.5%가 부과되므로, 당장 쓸 여윳돈이 아닌 장기 자금만 납입하세요.",
        source_label="국세청 홈택스 · 연금계좌 세액공제 안내",
        source_url="https://www.hometax.go.kr",
    ),
    FinanceBenefitItem(
        code="02",
        title="연금저축 (펀드·보험·신탁) 노후 대비 세액공제",
        category="절세·노후",
        ages=("청년", "중장년", "어르신"),
        jobs=("직장인", "자영업자·소상공인", "프리랜서·무직"),
        regions=("전국",),
        headline_perk="연 최대 600만 원 세액공제 (유연한 중도인출 구조)",
        one_line_summary="소득 유무와 관계없이 누구나 가입 가능하며, 연 600만 원 한도(IRP 합산 900만 원)로 세액공제와 과세이연 혜택을 누릴 수 있습니다.",
        key_benefits=(
            "납입 한도: 연금저축 단독 연 600만 원까지 세액공제(IRP 300만 원 추가 시 합산 900만 원)",
            "가입 유연성: 소득이 없는 프리랜서·주부·학생도 가입 가능하며(세액공제는 산출세액 있는 경우 적용), IRP와 달리 위험자산 70% 제한 없이 주식형 ETF 100% 투자 가능",
            "연금 수령 세율: 만 55세 이후 연금 수령 시 연령에 따라 3.3%~5.5% 저율 연금소득세 적용",
        ),
        eligibility="연령·직업 제한 없이 대한민국 거주자 누구나 가입 가능",
        caution="세액공제를 받지 않은 납입 원금은 중도 인출 시 비과세되지만, 공제받은 원금·수익을 55세 전에 인출하면 기타소득세 16.5%가 부과됩니다.",
        source_label="금융감독원 통합연금포털",
        source_url="https://100lifeplan.fss.or.kr",
    ),
    FinanceBenefitItem(
        code="03",
        title="ISA (개인종합자산관리계좌 · 중개형/신탁형/일임형)",
        category="비과세·투자",
        ages=("청년", "중장년", "어르신"),
        jobs=("직장인", "자영업자·소상공인", "프리랜서·무직"),
        regions=("전국",),
        headline_perk="순이익 200만~400만 원 비과세 + 9.9% 분리과세",
        one_line_summary="예·적금, 국내주식, ETF, 채권을 한 계좌에 담아 손익을 합산(손익통산)한 뒤 순이익 200만~400만 원까지 비과세 혜택을 받는 만능 절세 통장입니다.",
        key_benefits=(
            "비과세 한도: 일반형 200만 원 / 서민형(총급여 5,000만 원·종합소득 3,800만 원 이하) 및 농어민형 400만 원 비과세, 초과분은 9.9% 저율 분리과세(금융소득종합과세 제외)",
            "납입 한도: 연간 2,000만 원(미사용 한도 이월 가능, 총 누적 1억 원 한도)",
            "연금 전환 보너스: 3년 의무기간 경과 후 만기 자금을 60일 이내 IRP·연금저축으로 이체 시 전환금액의 10%(최대 300만 원) 추가 세액공제",
        ),
        eligibility="만 19세 이상 거주자 (직전 3개년 내 금융소득종합과세 대상자 제외, 만 15~18세는 근로소득자만 가능)",
        caution="의무가입기간 3년을 채우지 못하고 중도 해지하면 일반 과세(15.4%)로 추징됩니다.",
        source_label="금융투자협회 ISA 다모아",
        source_url="https://isa.kofia.or.kr",
    ),
    FinanceBenefitItem(
        code="04",
        title="노란우산공제 (소기업·소상공인 퇴직금 & 소득공제)",
        category="자영업·절세",
        ages=("청년", "중장년", "어르신"),
        jobs=("자영업자·소상공인",),
        regions=("전국",),
        headline_perk="사업소득별 연 최대 600만 원 소득공제 + 압류 금지",
        one_line_summary="자영업자·소상공인이 폐업·노령에 대비해 매월 부금을 적립하면 소득공제와 복리이자, 법적 압류 보호를 동시에 받는 공적 공제 제도입니다.",
        key_benefits=(
            "소득공제 상향(2025년 귀속~): 사업소득금액 4,000만 원 이하 연 600만 원 · 4,000만~6,000만 원 이하 연 500만 원 · 6,000만~1억 원 이하 연 400만 원 · 1억 원 초과 연 200만 원",
            "압류 금지 보호: 법령에 의해 공제금은 압류·양도·담보 제공이 금지되어 경영 위기 시에도 최소한의 재기 자금 확보 가능",
            "지자체 희망장려금: 서울·경기·강원·부산 등 주요 지자체 신규 가입 시 월 1만~3만 원(최대 1년간) 추가 장려금 지원(예산 소진 시 마감)",
        ),
        eligibility="소기업·소상공인 범위에 해당하는 개인사업자, 법인대표자(총급여 8,000만 원 이하), 무등록 소상공인(프리랜서 인적용역 사업자 포함)",
        caution="폐업·사망·퇴임·만 60세 이상(10년 이상 납입) 사유가 아닌 단순 임의 해지 시에는 받은 소득공제액을 기타소득세(16.5%)로 추징당합니다.",
        source_label="중소기업중앙회 노란우산 공식 포털",
        source_url="https://www.8899.or.kr",
    ),
    FinanceBenefitItem(
        code="05",
        title="청년도약계좌 (정부기여금 + 이자 비과세 5년 목돈 적금)",
        category="청년·자산형성",
        ages=("청년",),
        jobs=("직장인", "자영업자·소상공인", "프리랜서·무직"),
        regions=("전국",),
        headline_perk="월 최대 70만 원 납입 · 정부기여금 매칭 + 전액 비과세",
        one_line_summary="만 19~34세 청년이 5년간 매달 자유롭게 적립하면 개인소득에 따라 정부기여금이 매칭되고 만기 이자소득이 100% 비과세되는 정책 적금입니다.",
        key_benefits=(
            "정부기여금 + 비과세: 개인소득 구간에 따라 월 납입액에 정부기여금이 추가 적립되며, 만기 시 이자소득세(15.4%) 전액 면제",
            "유연한 납입: 월 1,000원~70만 원 범위에서 매달 여력에 맞게 자유적립 가능",
            "부분 인출·신용점수 가점: 2년 이상 유지 시 누적 납입액 일부 인출 및 개인신용평가 가점 부여",
        ),
        eligibility="만 19~34세(병역이행기간 최대 6년 차감) · 직전 과세기간 총급여 7,500만 원(종합소득 6,300만 원) 이하 · 가구 중위소득 250% 이하",
        caution="취급 은행 앱에서 매월 정해진 신청 기간에만 가입 가능하며, 3년 미만 중도 해지 시(특별중도해지 제외) 정부기여금과 비과세 혜택이 제한됩니다.",
        source_label="서민금융진흥원 청년도약계좌",
        source_url="https://www.kinfa.or.kr",
    ),
    FinanceBenefitItem(
        code="06",
        title="청년주택드림청약통장 (최고 연 4.5% + 청약·대출 연계)",
        category="청년·주거",
        ages=("청년",),
        jobs=("직장인", "자영업자·소상공인", "프리랜서·무직"),
        regions=("전국",),
        headline_perk="최고 연 4.5% 금리 + 이자 비과세 + 40% 소득공제",
        one_line_summary="무주택 청년을 위해 일반 청약통장보다 높은 우대금리(최고 연 4.5%)와 비과세·소득공제를 제공하며, 당첨 시 저금리 전용 대출까지 연계됩니다.",
        key_benefits=(
            "고금리 + 비과세: 무주택 기간 2년 이상 유지 시 원금 5,000만 원 한도 내 최고 연 4.5% 금리 및 이자소득 500만 원까지 비과세",
            "소득공제: 총급여 7,000만 원 이하 무주택 세대주 조건 충족 시 연 납입액 300만 원 한도 내 40% 소득공제",
            "청약 당첨 혜택: 1년 이상·1,000만 원 이상 납입 후 청약 당첨 시 분양가 80%까지 저리(최저 연 2%대) 청년주택드림대출 연계 가능",
        ),
        eligibility="만 19~34세 무주택자 · 직전 연도 신고소득 5,000만 원 이하 (기존 주택청약종합저축 가입자도 요건 충족 시 전환 가능)",
        caution="비과세 혜택은 별도 무주택 확인서 및 소득확인증명서 제출이 필요하므로 은행 앱/창구에서 비과세 신청 절차를 함께 챙기세요.",
        source_label="주택도시기금 공식 안내",
        source_url="https://nhuf.molit.go.kr",
    ),
    FinanceBenefitItem(
        code="07",
        title="주택청약종합저축 소득공제 (무주택 직장인 필수 연말정산)",
        category="직장인·절세",
        ages=("청년", "중장년", "어르신"),
        jobs=("직장인",),
        regions=("전국",),
        headline_perk="연 300만 원 한도 40% 소득공제 (최대 120만 원 공제)",
        one_line_summary="총급여 7,000만 원 이하 무주택 세대주 직장인이 청약통장에 월 25만 원(연 300만 원)을 납입하면 납입액의 40%를 소득공제 받습니다.",
        key_benefits=(
            "공제 한도 상향: 연 납입 한도 300만 원 × 40% = 최대 120만 원 소득공제",
            "배우자 확대: 무주택 세대주 본인뿐 아니라 배우자 명의 청약통장 납입분도 요건 충족 시 공제 대상 포함",
        ),
        eligibility="과세기간 종료일(12월 31일) 기준 무주택 세대의 세대주인 총급여 7,000만 원 이하 근로소득자",
        caution="다음 해 2월 말까지 은행에 '무주택 확인서'를 제출해야 연말정산 간소화 자료에 반영됩니다. 당첨 외 사유로 5년 내 해지 시 추징 대상이 됩니다.",
        source_label="국세청 홈택스 · 주택마련저축 공제",
        source_url="https://www.hometax.go.kr",
    ),
    FinanceBenefitItem(
        code="08",
        title="청년내일저축계좌 (일하는 저소득 청년 1:1~1:3 정부 매칭)",
        category="청년·복지",
        ages=("청년",),
        jobs=("직장인", "자영업자·소상공인", "프리랜서·무직"),
        regions=("전국",),
        headline_perk="본인 월 10만 원 저축 → 정부 월 10만~30만 원 매칭",
        one_line_summary="근로·사업소득이 있는 저소득 청년이 매월 10만 원을 저축하면 정부가 매달 10만 원(차상위 이하 30만 원)을 3년간 보태어 목돈을 만들어 줍니다.",
        key_benefits=(
            "정부 매칭 지원: 기준 중위소득 50% 초과~100% 이하 청년은 월 10만 원, 기초생활수급자·차상위(50% 이하) 청년은 월 30만 원 정부 지원금 적립",
            "3년 만기 수령: 근로 유지·자립역량교육 이수·자금사용계획서 제출 조건 충족 시 본인 저축 360만 원 + 정부지원금 360만~1,080만 원 + 이자 수령",
        ),
        eligibility="만 19~34세(수급자·차상위는 만 15~39세) · 근로/사업소득 월 50만 원 초과~250만 원 이하 · 가구 중위소득 100% 이하",
        caution="매년 상반기(보통 5월경) 복지로 또는 주민센터에서 집중 모집하며, 3년간 근로·사업활동을 계속 유지해야 전액 수령할 수 있습니다.",
        source_label="보건복지부 복지로 · 자산형성지원",
        source_url="https://www.bokjiro.go.kr",
    ),
    FinanceBenefitItem(
        code="09",
        title="비과세 종합저축 (만 65세 이상 어르신 5,000만 원 전액 비과세)",
        category="어르신·비과세",
        ages=("어르신",),
        jobs=("직장인", "자영업자·소상공인", "프리랜서·무직"),
        regions=("전국",),
        headline_perk="원금 5,000만 원 한도 내 이자·배당소득 15.4% 전액 면제",
        one_line_summary="만 65세 이상 어르신이나 장애인·기초수급자 등이 은행 예·적금 가입 시 비과세 종합저축으로 지정하면 원금 5,000만 원까지 세금을 한 푼도 떼지 않습니다.",
        key_benefits=(
            "세금 0원: 일반 예·적금 이자에 붙는 15.4%(소득세 14% + 지방소득세 1.4%) 원천징수 면제",
            "계좌 분산 가능: 전 금융기관(은행·저축은행·새마을금고·농협·증권사) 합산 원금 5,000만 원 한도 내에서 여러 계좌로 나누어 가입 가능",
        ),
        eligibility="만 65세 이상 거주자, 장애인, 독립유공자·유족, 기초생활보장 수급자, 고엽제후유의증환자 등 (직전 3개년 금융소득종합과세 대상자 제외)",
        caution="가입 시 반드시 금융회사에 '비과세 종합저축으로 가입'을 요청해야 하며, 한도는 이자가 아닌 '원금 합계 5,000만 원' 기준입니다.",
        source_label="금융감독원 파인(FINE)",
        source_url="https://fine.fss.or.kr",
    ),
    FinanceBenefitItem(
        code="10",
        title="주택연금 (집에 계속 살면서 매달 받는 국가보증 노후연금)",
        category="어르신·주거연금",
        ages=("중장년", "어르신"),
        jobs=("직장인", "자영업자·소상공인", "프리랜서·무직"),
        regions=("전국",),
        headline_perk="부부 1명 만 55세 이상 · 평생 거주 + 매월 연금 수령",
        one_line_summary="보유 주택을 담보로 평생 자기 집에 거주하면서 매달 국가가 보증하는 연금을 받고, 부부 모두 사망 후 주택 처분 정산 시 부족분은 상속인에게 청구하지 않습니다.",
        key_benefits=(
            "평생 거주·평생 지급: 부부 중 연소자 기준 종신까지 매달 안정적 현금흐름 확보",
            "세제 혜택: 재산세 25% 감면(공시가격 5억 원 상당분 한도) 등 지방세 감면 혜택 적용",
            "안심 정산: 연금 수령 총액이 나중에 집값보다 많아져도 상속인에게 차액을 청구하지 않음(반대로 남으면 상속인에게 지급)",
        ),
        eligibility="부부 중 1명 이상 만 55세 이상 · 부부 합산 공시가격 12억 원 이하 주택 소유자 (다주택자도 합산 12억 원 이하 시 가능)",
        caution="가입 초기 보증료 및 연 보증료가 연금 산정에 반영되므로 한국주택금융공사 홈페이지 예상연금 조회로 수령액을 먼저 확인해 보세요.",
        source_label="한국주택금융공사 주택연금",
        source_url="https://www.hf.go.kr",
    ),
    FinanceBenefitItem(
        code="11",
        title="서울 희망두배 청년통장 · 경기 청년 노동자 통장 (지자체 매칭)",
        category="지역특화·청년",
        ages=("청년",),
        jobs=("직장인", "자영업자·소상공인", "프리랜서·무직"),
        regions=("서울", "경기"),
        headline_perk="본인 저축액에 지자체가 최대 1:1 매칭 지원",
        one_line_summary="서울·경기 등 지자체에 거주하며 근로 중인 청년을 대상으로, 본인이 매달 일정 금액을 저축하면 지자체가 동일 금액(또는 정액)을 매칭 적립해 줍니다.",
        key_benefits=(
            "서울 희망두배 청년통장: 서울 거주 근로 청년(본인 월 10만/15만 원 저축 시 서울시 1:1 매칭, 2~3년 후 최대 2배+이자 수령)",
            "경기 청년 노동자 통장: 경기도 거주 청년 노동자 대상 매월 10만 원 저축 시 2년 뒤 지역화폐 포함 약 580만 원 규모 자산 형성 지원",
            "타 지역 유사 사업: 부산(부산청년 기쁨두배통장), 강원 등 지자체별 자체 청년통장 공고 수시 운영",
        ),
        eligibility="공고일 기준 해당 시·도 주민등록 거주자 + 근로·사업소득 및 가구 소득 기준 충족 청년 (매년 지자체 공고 기준 확인 필수)",
        caution="정부 청년내일저축계좌 등 타 자산형성지원사업과 중복 가입이 제한되는 경우가 많으므로 모집 공고문의 중복 제한 규정을 꼭 확인하세요.",
        source_label="서울시 복지포털 · 경기도 일자리재단",
        source_url="https://wis.seoul.go.kr",
    ),
)


def render_finance_hub_body() -> str:
    """연령대·직업군·지역 3중 맞춤 필터가 적용된 금융·절세 혜택 페이지(/finance/) 본문을 반환합니다."""
    cards_parts: list[str] = []
    for item in FINANCE_BENEFIT_ITEMS:
        ages_attr = "|".join(item.ages)
        jobs_attr = "|".join(item.jobs)
        regions_attr = "|".join(item.regions)
        bullets_html = "".join(f"<li>{html.escape(b)}</li>" for b in item.key_benefits)
        tags_html = "".join(
            f'<span class="tag-pill">#{html.escape(t)}</span>'
            for t in (item.regions[:2] + item.ages[:2] + item.jobs[:2])
        )
        cards_parts.append(
            f"""
        <article class="briefing-card" data-fin-card="1"
          data-fin-ages="{html.escape(ages_attr)}"
          data-fin-jobs="{html.escape(jobs_attr)}"
          data-fin-regions="{html.escape(regions_attr)}">
          <button class="card-summary-trigger" type="button" aria-expanded="false">
            <span class="card-index-col">{item.code}</span>
            <div class="card-summary-main">
              <div class="card-meta-row">
                <span class="region-badge region-local">{html.escape(item.headline_perk)}</span>
                <span class="cat-badge"><span class="cat-code">{html.escape(item.category)}</span>{html.escape(' · '.join(item.regions))}</span>
              </div>
              <h2 class="card-headline">{html.escape(item.title)}</h2>
              <p class="card-preview-line">{html.escape(item.one_line_summary)}</p>
              <div class="card-tags-row" style="margin-top:8px;">{tags_html}</div>
            </div>
            <span class="card-plus-btn" aria-hidden="true">
              <svg class="plus-svg" width="14" height="14" viewBox="0 0 14 14" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round">
                <path d="M7 1.5v11M1.5 7h11" />
              </svg>
            </span>
          </button>
          <div class="card-detail-panel">
            <div class="card-detail-inner">
              <div class="card-detail-body">
                <div class="dossier-grid">
                  <div class="dossier-col">
                    <div class="dossier-title">01 / 핵심 혜택·한도</div>
                    <ul class="key-points-list">{bullets_html}</ul>
                  </div>
                  <div class="dossier-meta-stack">
                    <div class="dossier-col">
                      <div class="dossier-title">02 / 가입 대상·조건</div>
                      <p>{html.escape(item.eligibility)}</p>
                    </div>
                    <div class="dossier-col">
                      <div class="dossier-title">03 / 유의사항·주의점</div>
                      <p>{html.escape(item.caution)}</p>
                    </div>
                  </div>
                </div>
                <div class="card-footer">
                  <span class="source-agency">공식 안내 &middot; {html.escape(item.source_label)}</span>
                  <a class="source-btn" href="{html.escape(item.source_url)}" target="_blank" rel="noopener noreferrer">공식 사이트 확인 &#8599;</a>
                </div>
              </div>
            </div>
          </div>
        </article>
            """
        )
    cards_joined = "\n".join(cards_parts)
    total_cnt = len(FINANCE_BENEFIT_ITEMS)

    return f"""
      <section class="hero-stage" id="hero-stage">
        <canvas class="hero-mist-canvas" id="hero-mist-canvas" aria-hidden="true"></canvas>
        <div class="hero-grain" aria-hidden="true"></div>
        <div class="hero-content">
          <div class="hero-hud-bar">
            <span class="hero-live-badge"><span class="pulse-dot"></span>FINANCE &amp; TAX SAVINGS &middot; 2026</span>
            <span class="hero-clock" id="live-kst-clock" aria-hidden="true">SEOUL 07:17:00 KST</span>
          </div>
          <div class="hero-grid">
            <div>
              <p class="hero-kicker">IRP &middot; ISA &middot; 노란우산 &middot; 청년도약계좌 맞춤 비교</p>
              <h1 class="issue-main-title">내 상황에 맞는 금융·절세 혜택 찾기</h1>
              <p class="issue-opening-note">
                <strong>연령대·직업군·지역</strong>을 선택하면 내가 지금 받을 수 있는 세액공제(IRP·연금저축·청약),
                비과세(ISA·비과세 종합저축), 정책 매칭 통장(청년도약·노란우산·지자체 통장)만 깔끔하게 추려 보여드립니다.
              </p>
            </div>
            <aside class="hero-spec-card">
              <p class="spec-label">KEY TAX &amp; SAVING CAPS</p>
              <div class="spec-rows">
                <div class="spec-row"><span class="spec-key">IRP + 연금저축</span><span class="spec-val">연 900만 원 세액공제</span></div>
                <div class="spec-row"><span class="spec-key">ISA 비과세 한도</span><span class="spec-val">200만~400만 원</span></div>
                <div class="spec-row"><span class="spec-key">노란우산 소득공제</span><span class="spec-val">연 최대 600만 원</span></div>
              </div>
              <a class="hero-cta-pill" href="../toolkit.html">
                <span>미환급금 6대 조회 보기</span>
                <span aria-hidden="true">&rarr;</span>
              </a>
            </aside>
          </div>
        </div>
      </section>

      <section class="command-console" id="finance-console" aria-label="맞춤 금융 혜택 필터">
        <div class="filter-top-row" style="display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:10px;width:100%;">
          <label style="display:flex;flex-direction:column;gap:4px;font-size:0.8rem;font-weight:700;color:var(--ink);">
            연령대
            <select id="fin-filter-age" style="padding:9px 10px;border-radius:10px;border:1px solid var(--border);background:var(--surface);color:var(--ink);">
              <option value="ALL">전체 연령</option>
              <option value="청년">청년 (만 19~34세)</option>
              <option value="중장년">중장년 (만 35~59세)</option>
              <option value="어르신">어르신 (만 60세 이상)</option>
            </select>
          </label>
          <label style="display:flex;flex-direction:column;gap:4px;font-size:0.8rem;font-weight:700;color:var(--ink);">
            직업군
            <select id="fin-filter-job" style="padding:9px 10px;border-radius:10px;border:1px solid var(--border);background:var(--surface);color:var(--ink);">
              <option value="ALL">전체 직업</option>
              <option value="직장인">직장인 (근로소득자)</option>
              <option value="자영업자·소상공인">자영업자·소상공인</option>
              <option value="프리랜서·무직">프리랜서·학생·무직</option>
            </select>
          </label>
          <label style="display:flex;flex-direction:column;gap:4px;font-size:0.8rem;font-weight:700;color:var(--ink);">
            지역
            <select id="fin-filter-region" style="padding:9px 10px;border-radius:10px;border:1px solid var(--border);background:var(--surface);color:var(--ink);">
              <option value="ALL">전체 지역 (전국+지자체)</option>
              <option value="전국">전국 공통만</option>
              <option value="서울">서울</option>
              <option value="경기">경기</option>
            </select>
          </label>
          <div style="display:flex;align-items:flex-end;">
            <button id="fin-filter-reset" class="pill-action" type="button" style="width:100%;justify-content:center;padding:9px 12px;">필터 초기화</button>
          </div>
        </div>
      </section>

      <div class="feed-header-row">
        <div class="feed-header-left">
          <span class="section-mono-title">CURATED FINANCE &amp; TAX</span>
          <span class="feed-hint">카드를 누르면 상세 한도·가입조건·주의사항이 펼쳐집니다</span>
        </div>
        <div class="feed-header-right">
          <span class="count-readout" id="fin-count-readout">{total_cnt:02d} ITEMS</span>
          <button class="expand-all-btn" id="toggle-all-cards-btn" type="button">전체 펼치기 +</button>
        </div>
      </div>

      <section id="cards-feed" class="ledger-feed">
        {cards_joined}
      </section>

      <div id="fin-empty-state" class="disclaimer-box hidden">
        선택하신 조건에 해당하는 상품이 없습니다. 필터를 초기화해 보세요.
      </div>

      <div class="disclaimer-box" style="margin-top:24px;">
        안내: 본 페이지의 세액공제율·소득공제 한도·비과세 요건은 국세청, 금융감독원, 서민금융진흥원, 중소기업중앙회, 한국주택금융공사 공식 기준을 바탕으로 정리했습니다. 실제 가입 전 금융회사별 우대금리 및 개인별 소득·세액 요건을 확인하시기 바랍니다.
      </div>

      <script>
      (function () {{
        var selAge = document.getElementById('fin-filter-age');
        var selJob = document.getElementById('fin-filter-job');
        var selRegion = document.getElementById('fin-filter-region');
        var resetBtn = document.getElementById('fin-filter-reset');
        var cards = Array.prototype.slice.call(document.querySelectorAll('[data-fin-card]'));
        var countEl = document.getElementById('fin-count-readout');
        var emptyEl = document.getElementById('fin-empty-state');
        if (!selAge || !selJob || !selRegion) return;

        var STORAGE_KEY = 'daily_briefing_finance_filters_v1';

        function loadPrefs() {{
          try {{
            var saved = JSON.parse(localStorage.getItem(STORAGE_KEY) || '{{}}');
            if (saved.age) selAge.value = saved.age;
            if (saved.job) selJob.value = saved.job;
            if (saved.region) selRegion.value = saved.region;
          }} catch (e) {{}}
        }}

        function savePrefs() {{
          try {{
            localStorage.setItem(STORAGE_KEY, JSON.stringify({{
              age: selAge.value,
              job: selJob.value,
              region: selRegion.value
            }}));
          }} catch (e) {{}}
        }}

        function applyFinanceFilter() {{
          savePrefs();
          var age = selAge.value;
          var job = selJob.value;
          var reg = selRegion.value;
          var shown = 0;

          cards.forEach(function (card) {{
            var ages = (card.getAttribute('data-fin-ages') || '').split('|');
            var jobs = (card.getAttribute('data-fin-jobs') || '').split('|');
            var regs = (card.getAttribute('data-fin-regions') || '').split('|');

            var ageOk = age === 'ALL' || ages.indexOf(age) !== -1;
            var jobOk = job === 'ALL' || jobs.indexOf(job) !== -1;
            var regOk =
              reg === 'ALL' ||
              (reg === '전국' && regs.indexOf('전국') !== -1) ||
              (reg !== '전국' && (regs.indexOf(reg) !== -1 || regs.indexOf('전국') !== -1));

            var show = ageOk && jobOk && regOk;
            card.classList.toggle('hidden', !show);
            if (show) shown += 1;
          }});

          if (countEl) countEl.textContent = String(shown).padStart(2, '0') + ' ITEMS';
          if (emptyEl) emptyEl.classList.toggle('hidden', shown > 0);
        }}

        loadPrefs();
        applyFinanceFilter();
        selAge.addEventListener('change', applyFinanceFilter);
        selJob.addEventListener('change', applyFinanceFilter);
        selRegion.addEventListener('change', applyFinanceFilter);
        if (resetBtn) {{
          resetBtn.addEventListener('click', function () {{
            selAge.value = 'ALL';
            selJob.value = 'ALL';
            selRegion.value = 'ALL';
            applyFinanceFilter();
          }});
        }}
      }})();
      </script>
    """
