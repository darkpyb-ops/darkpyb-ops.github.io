"""외국인·디지털노마드·강원(인제) 특화 한·영(EN/KR) 상시 허브 페이지 빌더."""

from __future__ import annotations

import html
from dataclasses import dataclass


@dataclass(frozen=True)
class BilingualGuideSection:
    code: str
    tag_filter: str
    scope_badge_en: str
    scope_badge_kr: str
    is_local_gangwon: bool
    title_en: str
    title_kr: str
    summary_en: str
    summary_kr: str
    bullets_en: tuple[str, ...]
    bullets_kr: tuple[str, ...]
    eligibility_en: str
    eligibility_kr: str
    action_en: str
    action_kr: str
    source_label: str
    source_url: str
    photos: tuple[tuple[str, str, str], ...] = ()
    audience: str = "resident"  # "resident" | "visitor" | "both"


FOREIGNER_GUIDE_SECTIONS: tuple[BilingualGuideSection, ...] = (
    BilingualGuideSection(
        code="01",
        tag_filter="benefits",
        scope_badge_en="NATIONWIDE · VISA MATRIX",
        scope_badge_kr="전국 공통 · 체류자격별",
        is_local_gangwon=False,
        title_en="Government Cash Grants, Health Insurance Cuts & Housing Support by Visa Type",
        title_kr="외국인 비자 유형별 정부 지원금·건강보험 감면·주거 혜택 총정리",
        summary_en=(
            "Most registered foreigners miss out on cash vouchers and insurance reductions simply because eligibility rules "
            "depend on your exact visa code (F-5, F-6, F-2, D-2, E-7, E-9)."
        ),
        summary_kr=(
            "국내 거주 외국인 대다수가 체류자격(비자)별로 받을 수 있는 현금성 지원금·바우처·건강보험료 경감 제도를 몰라 놓치고 있습니다."
        ),
        bullets_en=(
            "F-5 (Permanent Resident) & F-6 (Marriage Migrant): Eligible for supplementary livelihood stimulus grants, energy/fuel vouchers (vulnerable households), and housing benefits on par with Korean citizens.",
            "D-2 (Degree Student) & D-4 (Language Trainee): Automatically enrolled in NHIS from alien registration with a statutory 50% reduction on monthly regional health insurance premiums.",
            "F-2 / F-5 / F-6 Low-Income Regional Subscribers: Eligible for 10%–50% NHIS premium reductions when meeting income and property thresholds, plus rural/island discounts (including parts of Gangwon-do).",
            "E-7 / E-9 / H-2 Workplace Subscribers: Employer pays 50% of NHIS premiums; check local municipal offices for seasonal heating/fuel subsidies and foreigner emergency welfare.",
        ),
        bullets_kr=(
            "영주권자(F-5) 및 결혼이민자(F-6): 추경 민생지원금, 취약계층 에너지·유류비 바우처, 주거·생계급여 등에서 내국인에 준하는 수급 자격이 부여됩니다.",
            "유학생(D-2) 및 어학연수생(D-4): 외국인등록일로부터 국민건강보험 지역가입자로 적용되며 산정 보험료의 50%를 일괄 감면받습니다.",
            "거주(F-2)·영주(F-5)·결혼이민(F-6) 지역가입자: 소득·재산 기준 충족 시 10%~50% 저소득 경감 및 농어촌(강원 군 지역 포함) 경감이 적용됩니다.",
            "전문·비전문 취업(E-7, E-9 등) 직장가입자: 사업주가 건강보험료 50%를 부담하며, 위기 발생 시 지자체 긴급복지지원 대상 여부를 확인할 수 있습니다.",
        ),
        eligibility_en="Registered foreigners holding valid ARC / Residence Card (F-5, F-6, F-2, D-2, D-4, E-7, E-9, etc.)",
        eligibility_kr="유효한 외국인등록증(ARC) 또는 국내거소신고증을 보유한 합법 체류 외국인",
        action_en="Check Gov24 Foreigner Services (gov.kr) or call NHIS Foreign Language Helpline at 1577-1000 (+82-33-811-2000, English/Chinese/Vietnamese/Uzbek).",
        action_kr="정부24 외국인 서비스(gov.kr) 조회 또는 국민건강보험공단 다국어 상담센터(1577-1000 / 033-811-2000)에서 본인 비자별 경감 여부를 즉시 확인하세요.",
        source_label="Gov24 & NHIS Foreigner Portal",
        source_url="https://www.nhis.or.kr/english/index.do",
    ),
    BilingualGuideSection(
        code="02",
        tag_filter="gangwon",
        scope_badge_en="GANGWON · INJE SPECIAL",
        scope_badge_kr="강원 · 인제 특화 혜택",
        is_local_gangwon=True,
        title_en="2026 'Gangwon Benefit Easy' Digital Resident Card for Foreigners (Resorts, Cafes & Inje Perks)",
        title_kr="2026 '강원혜택이지' 외국인 강원생활도민증 온라인 즉시 발급 (인제·강원 리조트·맛집 할인)",
        summary_en=(
            "Starting February 2026, registered foreigners living outside Gangwon-do can issue a free mobile Gangwon Resident Card "
            "online in 1 minute—unlocking instant local discounts across Gangwon-do, including nature & workation hub Inje-gun."
        ),
        summary_kr=(
            "2026년 2월부터 강원 외 지역에 등록된 외국인도 서류 방문 없이 '강원혜택이지' 웹사이트에서 모바일 강원생활도민증을 즉시 발급받아 인제군을 포함한 강원 전역 할인을 누릴 수 있습니다."
        ),
        bullets_en=(
            "Zero Paperwork Online Issuance: Sign up at 'Gangwon Benefit Easy' (easy.gwd.go.kr) with foreigner identity verification—no offline office visit or paper certificate required.",
            "Instant QR Discounts Across Gangwon & Inje: Show your mobile card or scan partner QR codes at resorts, stays, restaurants, cafes, and adventure spots (Inje Seoraksan, Naerincheon rafting, Wondae-ri Birch Forest, workation stays).",
            "2026 Visit Gangwon Receipt Cashback: Upload qualifying accommodation (KRW 60,000+ -> KRW 30,000 mobile voucher) or tourism/dining receipts (KRW 50,000+ -> KRW 10,000 voucher) during active campaign periods.",
        ),
        bullets_kr=(
            "무서류 1분 모바일 발급: 기존 오프라인 증명서 제출 없이 '강원혜택이지(easy.gwd.go.kr)' 회원가입·본인인증만으로 모바일 강원생활도민증이 자동 발급됩니다.",
            "인제군 및 강원 전역 가맹점 우대: 인제(자작나무숲·내린천·설악권 숙소·카페·식당)를 포함한 강원도 내 제휴 리조트·관광지·음식점·카페에서 도민 할인을 받습니다.",
            "2026 강원 방문의 해 영수증 캐시백 이벤트: 도내 숙박(6만 원 이상 이용 시 3만 원권) 및 관광·음식점(5만 원 이상 이용 시 1만 원권) 영수증 인증 이벤트(예산 범위 내)에도 외국인 도민증 소지자가 동일하게 참여할 수 있습니다.",
        ),
        eligibility_en="Registered foreigners (ARC / F-4 residence report) whose registered address in Korea is outside Gangwon State.",
        eligibility_kr="강원특별자치도 외 타 시·도에 체류지(외국인등록·거소)를 둔 국내 거주 외국인 누구나",
        action_en="Visit easy.gwd.go.kr on mobile before traveling to Inje or anywhere in Gangwon-do, issue your QR pass, and browse partner venues by county.",
        action_kr="강원·인제 방문 전 모바일에서 easy.gwd.go.kr 접속 → 회원가입 후 모바일 도민증 QR 제시",
        source_label="Gangwon State · Gangwon Benefit Easy",
        source_url="https://easy.gwd.go.kr",
    ),
    BilingualGuideSection(
        code="03",
        tag_filter="nomad",
        audience="both",
        scope_badge_en="VISA · F-1-D WORKATION",
        scope_badge_kr="비자 · 디지털 노마드(F-1-D)",
        is_local_gangwon=True,
        title_en="Korea Digital Nomad Visa (F-1-D) Goes Permanent: Up to 3 Years & 50% Lower Income Rule Outside Seoul",
        title_kr="디지털 노마드 비자(F-1-D) 2026년 6월 30일 상설 전환 · 최대 3년 체류 & 비수도권(강원·인제) 소득기준 반값 완화",
        summary_en=(
            "Converted into a permanent visa program on June 30, 2026, the F-1-D Workation Visa now allows stays up to 3 years—"
            "and cuts the income requirement in half (1x GNI, approx. KRW 52.41M) for young remote workers settling outside Greater Seoul, such as Inje, Gangwon-do."
        ),
        summary_kr=(
            "2026년 6월 30일 정식 상설 제도로 전환되면서 최대 체류 기간이 3년으로 늘어났으며, 서울·수도권 밖 비수도권·인구감소지역(강원 인제 등) 거주 시 청년 소득 요건이 절반(1x GNI, 약 5,241만 원 수준)으로 대폭 완화되었습니다."
        ),
        bullets_en=(
            "Extended Stay (Up to 3 Years): Initial 1-year grant + extensions up to 3 years total (expanded from 2 years during pilot).",
            "1x GNI Regional Advantage (Inje & Non-Seoul): While Greater Seoul requires 2x GNI (1.5x for ages 18–34), living in non-capital / depopulation-concern regions like Inje, Gangwon-do lowers the bar to 1x GNI (~KRW 52.41M/yr) for ages 18–34 and 1.5x GNI for ages 35+.",
            "Core Requirements: Age 18+, 1+ year remote work experience in the same field for overseas employers/clients, and private medical/repatriation insurance with at least KRW 100M coverage.",
            "Proof for Regional Tier: Submit a 1+ month local lease agreement or long-stay workation facility confirmation in Gangwon / non-metro Korea.",
        ),
        bullets_kr=(
            "체류 기간 확대: 최초 1년 부여 후 연장을 통해 최대 3년까지 국내 장기 워케이션 체류가 가능합니다.",
            "비수도권·인구감소지역(강원 인제 등) 소득 문턱 대폭 완화: 수도권은 전년도 1인당 GNI 2배(청년 1.5배)가 필요하나, 서울·수도권 외 지역 및 인구감소지역에 1개월 이상 실거주(임대차·워케이션 숙소 증빙) 시 만 18~34세 청년은 1배 GNI(약 5,241만 원 수준), 35세 이상은 1.5배 GNI로 완화됩니다.",
            "필수 기본 요건: 해외 기업·해외 고객 대상 원격근무 동일 업종 1년 이상 경력 + 보장액 1억 원 이상 개인 의료·본국후송 보험 가입 필수 (국내 취업·영리활동 불가).",
        ),
        eligibility_en="Remote employees & overseas business owners aged 18+ earning foreign-sourced income.",
        eligibility_kr="해외 소속 원격근무자·프리랜서(만 18세 이상, 해외 발생 소득 증빙 가능자)",
        action_en="Apply at a Korean Embassy/Consulate abroad or switch status online/in-person via HiKorea (hikorea.go.kr) with income, employment, insurance, and regional stay proof.",
        action_kr="재외공관 사증 신청 또는 국내 체류 중 하이코리아(hikorea.go.kr)·관할 출입국외국인청에서 체류자격 변경 신청",
        source_label="Ministry of Justice · Korea Visa Portal",
        source_url="https://www.visa.go.kr",
    ),
    BilingualGuideSection(
        code="04",
        tag_filter="tax",
        scope_badge_en="TAX · 50% CUT & 19% FLAT",
        scope_badge_kr="세금 · 50% 감면 & 19% 단일세율",
        is_local_gangwon=False,
        title_en="Expat Tax Breaks: 50% Income Tax Reduction for Foreign Engineers & 19% Flat Tax Option",
        title_kr="외국인 세금 특례 2대 핵심: 외국인 기술자 소득세 50% 감면(10년) & 일반 외국인 근로자 19% 단일세율(20년)",
        summary_en=(
            "Starting employment in Korea on or before December 31, 2026 locks in two major statutory tax incentives under "
            "Korea's Restriction of Special Taxation Act—cutting income tax by 50% for engineers or capping tax at a flat 19%."
        ),
        summary_kr=(
            "조세특례제한법상 2026년 12월 31일 이전에 국내 근로를 시작하는 외국인 기술자와 외국인 근로자는 각각 10년간 소득세 50% 감면 또는 최장 20년간 19% 단일세율 선택 혜택을 적용받을 수 있습니다."
        ),
        bullets_en=(
            "Foreign Engineers & R&D Researchers (Art. 18): 50% reduction on earned income tax for 10 years from the first date of work in Korea (must commence work on or before Dec 31, 2026 under qualifying engineering technology transfer or corporate R&D center roles).",
            "19% Flat Income Tax Election (Art. 18-2): Foreign executives and employees can elect a 19% flat tax rate instead of progressive rates (6%–45%) for up to 20 years from first starting work in Korea (start deadline: Dec 31, 2026).",
            "Break-Even Tip: Choosing the 19% flat rate waives all tax exemptions, deductions, and credits—generally advantageous for high earners, while standard progressive rates + deductions often save more at moderate salaries.",
        ),
        bullets_kr=(
            "외국인 기술자 소득세 50% 감면(조특법 제18조): 엔지니어링 기술도입계약 또는 기업부설연구소 연구원 등 요건 충족 시, 국내 최초 근로 제공일(2026년 12월 31일 이전 시작 조건)부터 10년간 근로소득세의 50%를 감면합니다.",
            "외국인 근로자 19% 단일세율 선택(조특법 제18조의2): 국내 근무 일반 외국인 임직원은 최초 근로 제공일(2026년 12월 31일 이전 시작 기준)부터 20년간 종합소득 누진세율(6~45%) 대신 19% 단일세율을 선택 신청할 수 있습니다.",
            "유불리 비교 필수: 19% 단일세율 선택 시 비과세·소득공제·세액공제가 모두 배제되므로 연말정산 시 국세청 영문 모의계산기로 일반 누진세율과 비교 후 신청하세요.",
        ),
        eligibility_en="Foreign engineers/researchers (Art. 18) & foreign salaried employees in Korea (Art. 18-2) starting by Dec 31, 2026.",
        eligibility_kr="2026년 12월 31일 이전 국내 근로를 개시한 외국인 기술자·연구원 및 외국인 근로소득자",
        action_en="Submit the Tax Reduction Application (Art. 18) or Flat Tax Rate Application (Art. 18-2) through your employer's payroll team to the National Tax Service during monthly withholding or year-end tax settlement.",
        action_kr="회사 급여담당자(원천징수의무자)를 통해 매월 원천징수 또는 연말정산 시 관할 세무서에 감면·단일세율 신청서 제출 (국세청 외국인 전용 상담 1588-0560)",
        source_label="National Tax Service (English Guide)",
        source_url="https://www.nts.go.kr/english/main.do",
    ),
    BilingualGuideSection(
        code="05",
        tag_filter="travel",
        audience="visitor",
        scope_badge_en="SEOUL · HOTSPOTS & HERITAGE",
        scope_badge_kr="서울 · 대표 관광지 & 핫플레이스",
        is_local_gangwon=False,
        title_en="Seoul Must-Visit Route: Gyeongbokgung Hanbok Free Entry, Bukchon & Seongsu-dong",
        title_kr="서울 필수 여행 코스: 경복궁 한복 무료입장 · 북촌 한옥마을 · 성수동 핫플레이스",
        summary_en=(
            "Pair Seoul's 600-year royal heritage with its trendiest local neighborhood: wear a Hanbok for 100% free palace "
            "admission, stroll Bukchon Hanok Village, and hop across the river to Seongsu-dong ('Brooklyn of Seoul') for cafes and pop-ups."
        ),
        summary_kr=(
            "서울의 고궁 유산과 최신 로컬 문화를 하루~반나절 코스로 즐기는 실전 가이드입니다. 한복 착용 시 4대 궁궐 무료입장 혜택부터 "
            "북촌 한옥마을 도보 연계, '서울의 브루클린' 성수동 팝업·카페거리와 전통시장(광장·망원시장) 먹거리 팁까지 정리했습니다."
        ),
        bullets_en=(
            "Free Palace Admission in Hanbok: Wearing a complete traditional or fusion Hanbok set (top jeogori + bottom chima/baji) grants 100% free entry to Gyeongbokgung, Changdeokgung, Changgyeonggung, and Deoksugung Palaces (Note: Gyeongbokgung is closed on Tuesdays).",
            "Bukchon Hanok Village Etiquette: Located a 10–15 minute walk east of Gyeongbokgung. Because locals live here, keep voices low and follow designated visiting hours before heading to nearby Samcheong-dong cafes.",
            "Seongsu-dong & Traditional Markets: Ride Subway Line 2 to Seongsu Station for flagship concept stores, industrial-brick cafes, and weekend pop-ups; visit Gwangjang Market (bindaetteok) or Mangwon Market for authentic Korean street food.",
        ),
        bullets_kr=(
            "경복궁 등 4대 궁궐 한복 무료입장: 상의(저고리)와 하의(치마·바지)를 갖춘 한복 착용 시 경복궁·창덕궁·창경궁·덕수궁 입장료가 전액 무료입니다(단, 경복궁은 매주 화요일 휴궁).",
            "북촌 한옥마을 연계 도보 코스: 경복궁 동쪽 출구에서 도보 10~15분 거리입니다. 실제 주민 거주 구역이므로 정숙 에티켓과 지정 관람 시간을 지키며 삼청동 카페거리와 함께 둘러보세요.",
            "성수동 & 전통시장 미식: 지하철 2호선 성수역 일대 플래그십·팝업스토어와 서울숲 산책을 즐기고, 광장시장(빈대떡·육회)이나 망원시장에서 합리적인 가격의 로컬 길거리 음식을 경험해 보세요.",
        ),
        eligibility_en="All international travelers, expats, and domestic visitors exploring Seoul.",
        eligibility_kr="서울을 방문하는 외국인 여행자, 국내 체류 외국인 및 내국인 나들이객 누구나",
        action_en="Check seasonal night-opening schedules & English palace tour times on VisitKorea (english.visitkorea.or.kr) before your Tuesday-free itinerary.",
        action_kr="방문 전 한국관광공사 영문 포털(english.visitkorea.or.kr) 또는 경복궁 관리소에서 계절별 야간관람·영어 해설 시간을 확인하시기 바랍니다.",
        source_label="VisitKorea Official Travel Portal",
        source_url="https://english.visitkorea.or.kr",
        photos=(
            (
                "assets/travel-seoul.jpg",
                "Gyeongbokgung Palace & Bukchon Hanok Rooftops at Golden Hour, Seoul",
                "경복궁 고궁 처마와 북촌 한옥마을의 황금빛 노을 풍경",
            ),
        ),
    ),
    BilingualGuideSection(
        code="06",
        tag_filter="travel",
        audience="visitor",
        scope_badge_en="GANGWON · INJE & GANGHWA-DO",
        scope_badge_kr="강원 인제 · 서울 근교 강화도",
        is_local_gangwon=True,
        title_en="Nature & Sunset Escapes: Inje Birch Forest (Gangwon) & Ganghwa-do Day Trip",
        title_kr="한국의 사계절 자연·노을 핫스팟: 강원 인제 자작나무숲 & 서울 근교 강화도 드라이브",
        summary_en=(
            "Go beyond Seoul for two unforgettable local escapes: snowy-white birch groves and emerald valleys in Inje, Gangwon-do "
            "(unlocking Gangwon Benefit Easy discounts), or a 1-hour sunset trip west to Ganghwa-do Island for temples, luge, and American diner food."
        ),
        summary_kr=(
            "서울 밖 진짜 한국을 만나고 싶다면 동쪽 강원 인제와 서쪽 강화도가 최고의 선택입니다. 강원생활도민증 할인이 가능한 인제 자작나무숲·내린천부터, "
            "서울에서 1시간 거리의 서해 노을 명소 강화도(전등사·루지·로컬 다이너)까지 한눈에 안내합니다."
        ),
        bullets_en=(
            "Inje, Gangwon-do (Wondae-ri Birch Forest & Naerincheon): Walk through 700,000+ silver birch trees in every season, visit serene Baekdamsa Temple in Seoraksan, and pair with Sokcho/Gangneung East Sea beaches. Use your mobile Gangwon Resident Card (easy.gwd.go.kr) for local dining & stay perks.",
            "Ganghwa-do Island (1 Hour West of Seoul): Easy day trip from Hongdae/Seoul featuring Jeondeungsa Temple (Korea's oldest Buddhist temple), Ganghwa Seaside Resort Luge, Seokmodo Mineral Hot Springs, and golden West Sea sunsets.",
            "Editor's Sunset Dining Tip in Ganghwa-do: Stop by American-style diner 'Horses PIZZA & BURGER' (540 Jungang-ro, Bureun-myeon) for Ganghwa sweet-potato pizza, crispy chicken burgers, and sunset photo views.",
        ),
        bullets_kr=(
            "강원도 인제 (원대리 자작나무숲·백담사·내린천): 사계절 이국적인 순백의 자작나무 군락지 트레킹과 설악산 백담사, 속초·강릉 동해안 해변을 묶어 여행할 수 있습니다. 출발 전 '강원혜택이지' 모바일 도민증을 발급받으면 현지 제휴 할인도 챙길 수 있습니다.",
            "인천 강화도 (서울에서 차로 1시간): 천년 고찰 전등사, 강화 씨사이드 리조트 루지, 석모도 미네랄 온천과 붉은 서해 노을을 당일치기로 즐길 수 있는 서부권 대표 힐링 여행지입니다.",
            "강화도 드라이브 맛집 팁: 불은면 중앙로 노을 뷰 포인트에 자리한 아메리칸 다이너 'Horses PIZZA & BURGER'에서 강화 속노랑 고구마 피자와 수제버거를 즐기며 여행을 마무리해 보세요.",
        ),
        eligibility_en="Foreign residents, digital nomads, and short-term visitors planning weekend or regional trips outside Seoul.",
        eligibility_kr="주말 근교 나들이 또는 지방 워케이션·장기 여행을 계획 중인 내·외국인 여행객",
        action_en="Issue your free Gangwon Resident Card at easy.gwd.go.kr before heading east, or view Horses Ganghwa-do on Naver Map (naver.me/5nh6qTFM).",
        action_kr="강원권 이동 전 강원혜택이지(easy.gwd.go.kr)에서 모바일 도민증을 미리 발급받고, 강화도 일정 시 네이버 지도(naver.me/5nh6qTFM)로 영업시간·위치를 확인하세요.",
        source_label="VisitKorea & Gangwon Tourism",
        source_url="https://english.visitkorea.or.kr",
        photos=(
            (
                "assets/travel-gangwon.jpg",
                "Wondae-ri Silver Birch Forest Trail, Inje (Gangwon-do)",
                "강원도 인제 원대리 자작나무숲 산책로",
            ),
            (
                "assets/travel-ganghwa.jpg",
                "Ganghwa-do Sunset Glow & American Diner (Horses PIZZA & BURGER)",
                "강화도 서해 노을 아래 아메리칸 다이너 Horses PIZZA & BURGER",
            ),
        ),
    ),
    BilingualGuideSection(
        code="07",
        tag_filter="travel",
        audience="visitor",
        scope_badge_en="TRANSIT PASS · TRAVEL APPS",
        scope_badge_kr="교통패스 · 외국인 필수 앱",
        is_local_gangwon=False,
        title_en="Seoul Climate Card Tourist Pass (1–7 Days) & Essential Apps for Moving Around Korea",
        title_kr="서울 기후동행카드 단기권 (1~7일) & 한국 여행 필수 앱(네이버 지도·파파고·캐치테이블) 총정리",
        summary_en=(
            "Skip single-ticket lines with Seoul's unlimited Climate Card short-term tourist pass (KRW 5,000–20,000) and install the "
            "three local apps every foreigner needs because Google Maps walking/transit routing is restricted in South Korea."
        ),
        summary_kr=(
            "외국인 여행자가 한국에 도착하자마자 가장 먼저 챙겨야 할 교통 패스와 필수 앱 3종 안내입니다. 서울 시내 지하철·버스를 무제한 타는 "
            "기후동행카드 단기권 요금표와 한국에서 구글맵 대신 꼭 써야 하는 로컬 앱 활용법을 정리했습니다."
        ),
        bullets_en=(
            "Seoul Climate Card Tourist Pass (Official Fares): 1-Day KRW 5,000 / 2-Day KRW 8,000 / 3-Day KRW 10,000 / 5-Day KRW 15,000 / 7-Day KRW 20,000 (plus a one-time KRW 3,000 blank card purchase). Valid by calendar day until last train; works for alighting at Incheon Airport (T1/T2), but NOT for boarding out of Incheon Airport.",
            "3 Essential Apps to Install Before Landing: (1) Naver Map or KakaoMap (accurate English subway/bus exits & walking directions), (2) Papago (AI menu photo translation & voice), (3) CatchTable Global (reserve trendy Seongsu/Gangnam restaurants without a Korean phone number).",
            "Cashless & Transit Backup: Keep a T-money or WOWPASS card loaded for KTX trains, AREX Express from Incheon Airport, and regional buses outside Seoul (Gangwon / Ganghwa-do).",
        ),
        bullets_kr=(
            "기후동행카드 단기권 공식 요금(2026): 1일권 5,000원 · 2일권 8,000원 · 3일권 10,000원 · 5일권 15,000원 · 7일권 20,000원(최초 실물카드 3,000원 별도). 충전일 기준 달력 일수로 막차까지 무제한 탑승되며, 인천공항 하차는 가능하지만 인천공항역에서 탑승 시에는 사용할 수 없습니다.",
            "입국 전 필수 앱 3가지: ① 네이버 지도 또는 카카오맵(구글맵 도보·대중교통 제약 대체), ② 파파고(식당 메뉴판 카메라 실시간 번역), ③ 캐치테이블 글로벌(한국 번호 없이 성수·강남 인기 식당 원격 웨이팅·예약).",
            "서울 외 지역 이동 팁: 인천공항철도 직통열차(AREX) 출발이나 강원도·강화도·부산 등 시외·광역 이동에는 티머니(T-money) 또는 와우패스(WOWPASS) 선불교통카드를 함께 충전해 두시면 편리합니다.",
        ),
        eligibility_en="Short-term tourists, exchange students, and newly arrived foreign residents in Seoul & Korea.",
        eligibility_kr="한국 단기 여행객, 교환학생 및 입국 초기 외국인 체류자",
        action_en="Buy a physical Climate Card at Seoul subway station convenience stores or tourist centers and charge it at station kiosks (English UI supported).",
        action_kr="서울 지하철 역사 내 고객안전실·편의점(GS25·CU 등)에서 실물 카드를 구매한 뒤 역사 내 무인충전기(영문 지원)에서 단기권을 충전해 바로 이용하세요.",
        source_label="Seoul Metropolitan Government · VisitSeoul",
        source_url="https://english.visitseoul.net",
        photos=(
            (
                "assets/travel-transit.jpg",
                "Seoul Twilight Skyline & Urban Transit Network",
                "서울 도심 야경과 남산타워 · 대중교통 이동 동선",
            ),
        ),
    ),
    BilingualGuideSection(
        code="08",
        tag_filter="entry",
        audience="visitor",
        scope_badge_en="FROM ABROAD · K-ETA & TAX REFUND",
        scope_badge_kr="해외거주·방한 · 입국 & 부가세 환급",
        is_local_gangwon=False,
        title_en="Visiting Korea from Abroad: K-ETA Check, Digital Arrival & Instant VAT Tax Refund",
        title_kr="해외거주·방한 외국인 필수 가이드: K-ETA 사전 확인 · 전자입국신고 · 부가세(VAT) 즉시·공항 환급",
        summary_en=(
            "Unlike long-term ARC residents, short-term visitors arriving from abroad follow different entry rules (K-ETA / e-Arrival Card) "
            "and qualify for immediate or airport VAT Tax Refunds on shopping purchases of KRW 15,000 or more."
        ),
        summary_kr=(
            "국내 외국인등록증(ARC) 보유자와 달리 해외에서 단기 입국하는 외국인은 K-ETA(전자여행허가) 대상 여부 확인 및 전자입국신고서 작성, "
            "그리고 1회 15,000원 이상 구매 시 부가세(VAT) 즉시·공항 환급 혜택을 받을 수 있습니다."
        ),
        bullets_en=(
            "K-ETA Check Before Flight: Check whether your passport nationality requires a Korea Electronic Travel Authorization (k-eta.go.kr) at least 72 hours before departure; the official government fee is KRW 10,000 (avoid unofficial third-party fee sites).",
            "Arrival & Customs: Fill out the Korea e-Arrival Card online before arrival (or paper form on board) and keep your hotel address and return ticket handy.",
            "Tax-Free Shopping (VAT Refund): Short-term visitors staying under 6 months can get VAT refunded on single-receipt purchases of KRW 15,000+ at Tax-Free stores—bring your physical passport for instant in-store deduction or scan receipts at Incheon Airport.",
        ),
        bullets_kr=(
            "출국 전 K-ETA 확인: 입국 전 공식 사이트(k-eta.go.kr)에서 본인 국적의 K-ETA 면제·신청 대상 여부를 확인하세요(공식 수수료 10,000원, 대행 사설 사이트 주의).",
            "입국 신고 간편화: 온라인 전자입국신고(e-Arrival Card) 또는 기내 입국신고서 작성 시 체류지 주소와 연락처를 미리 준비하면 수속이 빠릅니다.",
            "부가세(VAT) 환급 혜택: 6개월 미만 단기 체류 방한 외국인이 사후면세점(Tax Free)에서 1회 15,000원 이상 구매 시 실물 여권을 제시하면 매장 즉시환급 또는 인천공항 키오스크 환급이 가능합니다.",
        ),
        eligibility_en="Foreign nationals visiting Korea from abroad for tourism, business, or short-term stay (under 6 months for Tax Refund).",
        eligibility_kr="해외에서 입국하는 단기 방한 외국인(관광·비즈니스 목적, 부가세 환급은 6개월 미만 체류자 대상)",
        action_en="Verify your nationality on the official K-ETA portal (k-eta.go.kr) before booking flights, and carry your physical passport when shopping at Tax-Free stores.",
        action_kr="항공권 예매 전 공식 K-ETA 포털(k-eta.go.kr)에서 대상 여부를 조회하고, 국내 면세·사후면세 쇼핑 시 실물 여권을 지참하세요.",
        source_label="Ministry of Justice · K-ETA Official Portal",
        source_url="https://www.k-eta.go.kr",
    ),
    BilingualGuideSection(
        code="09",
        tag_filter="travel",
        audience="visitor",
        scope_badge_en="SEOUL NIGHT & LOCAL · EULJIRO & HAN RIVER",
        scope_badge_kr="서울 로컬 2탄 · 을지로(힙지로) · 용리단길 · 한강",
        is_local_gangwon=False,
        title_en="Seoul Local Hotspots Vol. 2: Yongnidan-gil Cafes, Hangang Chimaek Picnic & 'Hipjiro' Retro Alleys",
        title_kr="서울 힙플 2탄: 용리단길 브런치 · 여의도/반포 한강 라면·치맥 피크닉 · 을지로(‘힙지로’) 레트로 골목",
        summary_en=(
            "Experience how young Seoulites actually spend a weekend afternoon and night: start with specialty coffee on Yongnidan-gil, "
            "cook convenience-store ramyeon by the Han River at sunset, and end in Euljiro's hidden industrial-alley bars."
        ),
        summary_kr=(
            "궁궐과 성수동을 둘러봤다면, 다음 코스는 요즘 서울 2030이 가장 많이 모이는 용리단길(신용산)~한강공원 노을 피크닉~을지로(‘힙지로’) 야간 골목 루트입니다."
        ),
        bullets_en=(
            "Afternoon · Yongnidan-gil (Sinyongsan Station): Tree-lined neighborhood packed with design-forward bakeries, brunch spots, and indie boutiques right next to Amorepacific HQ.",
            "Golden Hour · Yeouido or Banpo Hangang Park: Rent a picnic mat, buy instant Han River ramyeon cooked on outdoor induction machines, and order fried chicken & beer ('Chimaek') to the designated delivery zones.",
            "Night · Euljiro 3-ga ('Hipjiro'): Daytime printing & hardware workshops transform after 6 PM into atmospheric retro pubs, nogari street tables, and speakeasy vinyl bars.",
        ),
        bullets_kr=(
            "오후 · 용리단길(신용산역 1번 출구): 감각적인 베이커리·브런치 카페와 편집숍이 골목마다 이어져 외국인 방문객 만족도가 높은 산책 코스입니다.",
            "노을 · 여의도·반포 한강공원 피크닉: 강변 편의점에서 즉석 한강라면을 끓여 먹고, 배달존으로 치킨·맥주(치맥)를 받아 노을을 감상하는 서울 대표 로컬 체험입니다.",
            "밤 · 을지로3가(‘힙지로’): 낮에는 인쇄·철물 골목이지만 저녁이 되면 레트로 감성 호프·노가리 골목과 숨은 루프탑·바이닐 바가 열리는 독특한 야간 명소입니다.",
        ),
        eligibility_en="All travelers, expats & digital nomads looking for authentic local Seoul neighborhoods beyond standard tour buses.",
        eligibility_kr="단체 관광 코스를 넘어 서울 현지인 감성을 느끼고 싶은 외국인 여행객·국내 체류자 누구나",
        action_en="Take Subway Line 4 to Sinyongsan, Line 5 to Yeouinaru (Exit 2/3) for Hangang Park, and Line 2/3 to Euljiro 3-ga—all covered by the Seoul Climate Card.",
        action_kr="지하철 4호선 신용산역 → 5호선 여의나루역(2·3번 출구) → 2·3호선 을지로3가역 순으로 이동하면 서울 기후동행카드 한 장으로 편하게 둘러볼 수 있습니다.",
        source_label="VisitSeoul · Seoul Local Neighborhoods",
        source_url="https://english.visitseoul.net",
        photos=(
            (
                "assets/travel-hanriver-euljiro.jpg",
                "Hangang River Sunset Picnic & Seoul Twilight Skyline",
                "여의도·반포 한강공원 노을 피크닉과 서울 도심 야경",
            ),
        ),
    ),
    BilingualGuideSection(
        code="10",
        tag_filter="travel",
        audience="visitor",
        scope_badge_en="COASTAL ESCAPE · BUSAN & SOKCHO",
        scope_badge_kr="바다·미식 코스 · 부산 해운대 · 속초 중앙시장",
        is_local_gangwon=True,
        title_en="Ocean & Food Trips Beyond Seoul: Busan Blueline Sky Capsule, Gwangalli & Sokcho East Sea Market",
        title_kr="서울 밖 바다 여행 대표 코스: 부산 해운대 블루라인파크(해변열차)·광안리 & 강원 속초 중앙시장",
        summary_en=(
            "Pair Korea's #1 coastal city Busan (KTX 2h 40m from Seoul) with Gangwon's East Sea port Sokcho (2h 30m express bus) "
            "for ocean-view rail rides, night drone shows, and bustling traditional street food markets."
        ),
        summary_kr=(
            "서울에서 KTX로 2시간 40분 거리인 부산(해운대·광안리)과 고속버스로 2시간 반 거리인 강원 속초는 외국인 여행객이 가장 선호하는 바다·야경·시장 먹거리 대표 코스입니다."
        ),
        bullets_en=(
            "Busan Haeundae Blueline Park (Mipo–Cheongsapo): Ride the pastel Sky Capsule monorail or coastal Beach Train right above the East Sea cliffs (book Sky Capsule slots online in advance).",
            "Busan Gwangalli Beach & Gamcheon Culture Village: Catch the free weekend Gwangalli M Drone Light Show over Gwangan Bridge and explore Gamcheon's hillside pastel alleys.",
            "Sokcho Tourist & Fishery Market (Gangwon East Sea): Combine an Inje/Seoraksan trip with Sokcho Central Market—famous for crispy sweet-spicy chicken (Dakgangjeong), crab dishes, and Abai Village ferry.",
        ),
        bullets_kr=(
            "부산 해운대 블루라인파크(미포~청사포): 탁 트인 동해 바다 위를 달리는 스카이캡슐(사전 예약 권장)과 해변열차는 부산 최고 인기 포토 코스입니다.",
            "광안리 해수욕장 & 감천문화마을: 주말 밤 광안대교 위 드론 라이트쇼를 감상하고, 낮에는 감천문화마을 골목 투어를 즐기기 좋습니다.",
            "강원 속초 중앙시장(속초관광수산시장): 인제·설악산 일정과 묶기 좋은 동해안 대표 미식 코스로, 닭강정·대게·아바이마을 갯배 체험을 한 번에 즐길 수 있습니다.",
        ),
        eligibility_en="International visitors & expats planning a weekend or 2–3 day coastal trip outside Seoul.",
        eligibility_kr="서울 외 지역 1박 2일~2박 3일 바다·미식 여행을 계획하는 외국인 여행객 및 국내 거주자",
        action_en="Book KTX tickets to Busan on letskorail.com (English supported) or reserve Seoul–Sokcho express buses via KOBUS / T-money GO.",
        action_kr="부산행 KTX는 코레일 영문 예매(letskorail.com), 속초행 고속버스는 고속버스 티머니(KOBUS) 앱에서 간편하게 사전 예매할 수 있습니다.",
        source_label="Korea Tourism Organization · VisitKorea",
        source_url="https://english.visitkorea.or.kr",
        photos=(
            (
                "assets/travel-busan-coast.jpg",
                "Busan Haeundae Blueline Coastal Rail & East Sea View",
                "부산 해운대 해안 절벽과 블루라인파크 바다 전망",
            ),
        ),
    ),
    BilingualGuideSection(
        code="11",
        tag_filter="travel",
        audience="visitor",
        scope_badge_en="K-LIFESTYLE · OLIVE YOUNG & CONVENIENCE STORES",
        scope_badge_kr="K-컬처 체험 · 올리브영 면세 · 편의점 · 인생네컷",
        is_local_gangwon=False,
        title_en="K-Lifestyle Essentials: Olive Young Instant Tax-Free, Korean Convenience Store Combos & Photo Booths",
        title_kr="외국인이 가장 많이 찾는 K-라이프 체험: 올리브영 즉시환급 · 한국 편의점 꿀조합 · 셀프 포토부스(인생네컷)",
        summary_en=(
            "Some of Korea's most viral travel moments happen inside everyday neighborhood spots—from tax-free K-beauty hauls at Olive Young "
            "to 24-hour convenience store snack combos and neon 4-cut photo booths."
        ),
        summary_kr=(
            "한국 여행에서 외국인들이 가장 열광하는 일상 문화는 거창한 관광지가 아니라 올리브영 K-뷰티 쇼핑, 24시간 편의점 간식 조합, 그리고 길거리 셀프 포토부스(인생네컷)입니다."
        ),
        bullets_en=(
            "Olive Young Instant Tax Refund: At major Olive Young stores in Myeongdong, Seongsu, and Hongdae, spend KRW 15,000+ and show your physical passport at checkout for an immediate VAT deduction—no airport queue needed.",
            "Korean Convenience Store (CU / GS25 / 7-Eleven) Viral Combos: Mix an iced cup (KRW 800) + pouch coffee/ade, try triangle kimbap (Samgak-kimbap) + cup ramyeon, or check the dessert fridge for seasonal pastries.",
            "Korean 4-Cut Photo Booths (Life4Cuts / Photoism): Step into ubiquitous 24/7 booths in Hongdae, Seongsu, and Gangnam with free props; scan the printed QR code to download digital photos & timelapse videos straight to your phone.",
        ),
        bullets_kr=(
            "올리브영 매장 즉시환급(Tax Free): 명동·성수·홍대 등 주요 매장에서 1회 15,000원 이상 결제 시 계산대에 실물 여권을 제시하면 공항 줄 서기 없이 현장에서 바로 부가세가 차감됩니다.",
            "한국 편의점(CU·GS25·세븐일레븐) 필수 체험: 얼음컵+파우치 음료 조합, 삼각김밥+컵라면, 그리고 매달 새롭게 출시되는 냉장 디저트는 외국인 여행객 필수 코스입니다.",
            "길거리 셀프 포토부스(인생네컷·포토이즘 등): 홍대·성수·강남 곳곳의 24시간 무인 부스에서 소품을 착용하고 촬영한 뒤, 인화 사진 속 QR코드를 스캔하면 원본 사진과 타임랩스 영상을 폰으로 바로 저장할 수 있습니다.",
        ),
        eligibility_en="All visitors to Korea (carry your physical passport for Olive Young instant tax-free checkout).",
        eligibility_kr="한국을 방문한 모든 외국인 여행객(올리브영 즉시환급 시 실물 여권 필수 지참)",
        action_en="Keep your physical passport in your daypack while shopping in Seongsu, Myeongdong, or Hongdae, and check store doors for the 'Tax Free' sticker.",
        action_kr="성수·명동·홍대 쇼핑 시 실물 여권을 챙기시고 매장 출입문의 'Tax Free' 스티커를 확인한 뒤 결제 전 여권을 먼저 제시하세요.",
        source_label="VisitKorea · Shopping & K-Culture Guide",
        source_url="https://english.visitkorea.or.kr",
        photos=(
            (
                "assets/travel-klifestyle.jpg",
                "Trendy Seoul Street Cafes & Evening K-Lifestyle Vibe",
                "성수·홍대 저녁 감성 거리와 K-라이프스타일 카페·숍",
            ),
        ),
    ),
)


def render_foreigner_hub_body() -> str:
    """한·영 전환 및 토픽 필터가 지원되는 외국인·강원(인제) 스튜디오 허브 본문 HTML을 반환합니다."""
    cards_html_parts: list[str] = []
    for sec in FOREIGNER_GUIDE_SECTIONS:
        badge_cls = "region-local" if sec.is_local_gangwon else "region-national"
        bullets_en_html = "".join(f"<li>{html.escape(b)}</li>" for b in sec.bullets_en)
        bullets_kr_html = "".join(f"<li>{html.escape(b)}</li>" for b in sec.bullets_kr)

        photos_html = ""
        if sec.photos:
            grid_cls = "hub-photo-grid is-single" if len(sec.photos) == 1 else "hub-photo-grid"
            figures = "".join(
                f"""
                  <figure class="hub-photo-card">
                    <img src="{html.escape(src)}" alt="{html.escape(cap_en)}" loading="lazy" />
                    <figcaption class="hub-photo-caption">
                      <span data-lang="en">{html.escape(cap_en)}</span>
                      <span data-lang="kr">{html.escape(cap_kr)}</span>
                    </figcaption>
                  </figure>
                """
                for src, cap_en, cap_kr in sec.photos
            )
            photos_html = f'<div class="{grid_cls}">{figures}</div>'

        audience_badge_en = (
            "IN KOREA & ABROAD"
            if sec.audience == "both"
            else ("FROM ABROAD · VISITOR" if sec.audience == "visitor" else "IN KOREA · RESIDENT")
        )
        audience_badge_kr = (
            "국내·해외 공통"
            if sec.audience == "both"
            else ("해외·방한 예정" if sec.audience == "visitor" else "국내거주 외국인")
        )
        cards_html_parts.append(
            f"""
        <article class="briefing-card is-open hub-guide-card" data-hub-card="1" data-hub-topic="{sec.tag_filter}" data-hub-audience="{sec.audience}">
          <button class="card-summary-trigger" type="button" aria-expanded="true">
            <span class="card-index-col">{sec.code}</span>
            <div class="card-summary-main">
              <div class="card-meta-row">
                <span class="region-badge {badge_cls}" data-lang="en">{html.escape(sec.scope_badge_en)}</span>
                <span class="region-badge {badge_cls}" data-lang="kr">{html.escape(sec.scope_badge_kr)}</span>
                <span class="cat-badge"><span class="cat-code" data-lang="en">{audience_badge_en}</span><span class="cat-code" data-lang="kr">{audience_badge_kr}</span>OFFICIAL GUIDE</span>
              </div>
              <h2 class="card-headline" data-lang="en">{html.escape(sec.title_en)}</h2>
              <h2 class="card-headline" data-lang="kr">{html.escape(sec.title_kr)}</h2>
              <p class="card-preview-line" data-lang="en">{html.escape(sec.summary_en)}</p>
              <p class="card-preview-line" data-lang="kr">{html.escape(sec.summary_kr)}</p>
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
                <div class="dossier-lead">
                  <span class="dossier-kicker">WHY IT MATTERS</span>
                  <p class="dossier-summary-text" data-lang="en">{html.escape(sec.summary_en)}</p>
                  <p class="dossier-summary-text" data-lang="kr">{html.escape(sec.summary_kr)}</p>
                </div>
                {photos_html}
                <div class="dossier-grid">
                  <div class="dossier-col">
                    <div class="dossier-title">01 / KEY PROVISIONS &amp; RULES</div>
                    <ul class="key-points-list" data-lang="en">{bullets_en_html}</ul>
                    <ul class="key-points-list" data-lang="kr">{bullets_kr_html}</ul>
                  </div>
                  <div class="dossier-meta-stack">
                    <div class="dossier-col">
                      <div class="dossier-title">02 / WHO QUALIFIES</div>
                      <p data-lang="en">{html.escape(sec.eligibility_en)}</p>
                      <p data-lang="kr">{html.escape(sec.eligibility_kr)}</p>
                    </div>
                    <div class="dossier-col">
                      <div class="dossier-title">03 / HOW TO CLAIM</div>
                      <p data-lang="en">{html.escape(sec.action_en)}</p>
                      <p data-lang="kr">{html.escape(sec.action_kr)}</p>
                    </div>
                  </div>
                </div>
                <div class="card-footer">
                  <span class="source-agency">OFFICIAL PORTAL &middot; {html.escape(sec.source_label)}</span>
                  <a class="source-btn" href="{html.escape(sec.source_url)}" target="_blank" rel="noopener noreferrer">
                    <span data-lang="en">Open Official Portal &#8599;</span>
                    <span data-lang="kr">공식 사이트 바로가기 &#8599;</span>
                  </a>
                </div>
              </div>
            </div>
          </div>
        </article>
            """
        )

    cards_joined = "\n".join(cards_html_parts)
    return f"""
    <div data-hub-root="en">
      <section class="hero-stage" id="hero-stage">
        <canvas class="hero-mist-canvas" id="hero-mist-canvas" aria-hidden="true"></canvas>
        <div class="hero-grain" aria-hidden="true"></div>
        <div class="hero-content">
          <div class="hero-hud-bar">
            <span class="hero-live-badge"><span class="pulse-dot"></span>ENGLISH EDITION &middot; 2026 KOREA GUIDE</span>
            <span class="hero-clock" id="live-kst-clock" aria-hidden="true">SEOUL 07:17:00 KST</span>
          </div>
          <div class="hero-grid">
            <div>
              <p class="hero-kicker">Foreigners in Korea &middot; Travel, Benefits &amp; Gangwon Edition</p>
              <h1 class="issue-main-title">Korea Benefits, Tax Cuts &amp; Travel Hotspots Guide</h1>
              <p class="issue-opening-note">
                Essential 2026 official guide for foreign residents, digital nomads &amp; travelers: Visa-specific subsidies,
                the new <strong>Gangwon Benefit Easy</strong> mobile resident pass (Inje &amp; Gangwon),
                the permanent <strong>F-1-D Digital Nomad Visa</strong>, <strong>50% / 19% Tax Cuts</strong>, plus
                <strong>Seoul, Gangwon &amp; Ganghwa-do Travel Hotspots</strong> and the <strong>Climate Card Tourist Pass</strong>.
              </p>
            </div>
            <aside class="hero-spec-card">
              <p class="spec-label">KEY 2026 BENCHMARKS</p>
              <div class="spec-rows">
                <div class="spec-row"><span class="spec-key">F-1-D Non-Seoul</span><span class="spec-val">1x GNI (~52.4M KRW)</span></div>
                <div class="spec-row"><span class="spec-key">Climate Card</span><span class="spec-val">5,000~20,000 KRW</span></div>
                <div class="spec-row"><span class="spec-key">Tax Incentives</span><span class="spec-val">50% OFF / 19% FLAT</span></div>
              </div>
              <button class="hero-cta-pill" id="hero-jump-btn" type="button">
                <span>Read Full Guide</span>
                <span aria-hidden="true">&darr;</span>
              </button>
            </aside>
          </div>
        </div>
      </section>

      <section class="command-console" id="briefing-console" aria-label="Language and Topic Controls">
        <div class="filter-top-row" style="justify-content:space-between;flex-wrap:wrap;gap:12px;">
          <div style="display:flex;align-items:center;gap:10px;flex-wrap:wrap;">
            <span style="font-size:0.84rem;font-weight:700;color:var(--ink);">Target &middot; 대상 구분</span>
            <div class="region-segmented" role="group" aria-label="Audience Filter">
              <button class="region-btn active" type="button" data-hub-audience-btn="all">All (11)</button>
              <button class="region-btn" type="button" data-hub-audience-btn="resident">국내거주 (In Korea)</button>
              <button class="region-btn" type="button" data-hub-audience-btn="visitor">해외·방한 (From Abroad)</button>
            </div>
          </div>
          <div style="display:flex;align-items:center;gap:10px;flex-wrap:wrap;">
            <span style="font-size:0.84rem;font-weight:700;color:var(--ink);">Language &middot; 언어</span>
            <div class="region-segmented" role="group" aria-label="Language Mode">
              <button class="region-btn active" type="button" data-lang-btn="en">English</button>
              <button class="region-btn" type="button" data-lang-btn="both">EN + KR</button>
              <button class="region-btn" type="button" data-lang-btn="kr">한국어</button>
            </div>
          </div>
        </div>
        <div class="chip-row">
          <button class="filter-chip active" type="button" data-hub-chip="ALL"><span class="chip-dot"></span>All 11 Guides</button>
          <button class="filter-chip" type="button" data-hub-chip="benefits"><span class="chip-dot"></span>01 · Visa Benefits &amp; NHIS</button>
          <button class="filter-chip" type="button" data-hub-chip="gangwon"><span class="chip-dot"></span>02 · Gangwon &amp; Inje Pass</button>
          <button class="filter-chip" type="button" data-hub-chip="nomad"><span class="chip-dot"></span>03 · Digital Nomad (F-1-D)</button>
          <button class="filter-chip" type="button" data-hub-chip="tax"><span class="chip-dot"></span>04 · 50% / 19% Tax Cuts</button>
          <button class="filter-chip" type="button" data-hub-chip="travel"><span class="chip-dot"></span>05–11 · Travel &amp; Hotspots</button>
          <button class="filter-chip" type="button" data-hub-chip="entry"><span class="chip-dot"></span>08 · Entry (K-ETA) &amp; Tax Refund</button>
        </div>
      </section>

      <div class="feed-header-row">
        <div class="feed-header-left">
          <span class="section-mono-title">OFFICIAL KOREA GUIDES</span>
          <span class="feed-hint">Click any row header to collapse or expand</span>
        </div>
        <div class="feed-header-right">
          <span class="count-readout" id="hub-count-readout">11 GUIDES</span>
          <button class="expand-all-btn" id="toggle-all-cards-btn" type="button">Collapse All −</button>
        </div>
      </div>

      <section class="ledger-feed" id="cards-feed">
        {cards_joined}
      </section>

      <div class="disclaimer-box">
        Official Sources: Ministry of Justice (visa.go.kr / hikorea.go.kr), Gangwon State (easy.gwd.go.kr),
        National Tax Service (nts.go.kr/english), and National Health Insurance Service (nhis.or.kr/english).
        Final eligibility depends on individual visa status, tax residency, and annual GNI announcements.
      </div>
    </div>
    """
