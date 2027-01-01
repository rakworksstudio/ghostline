# GHOSTLINE — Cloud9 × JetBrains: Sky's The Limit 2026 출품 계획

작성: 2027-01-01 12:00 KST · 상태: 리서치·스캐폴드 완료, 빌드 착수 대기(JetBrains 로그인 1건)
마감: **2027-01-13 04:00 KST** (= 2027-01-12 11:00 PST, Devpost 표기 `Jan 12, 2027 @ 11:00am PST`)
출처: `https://cloud9.devpost.com/` · `/rules` · `/details/submission-specifics` (2027-01-01 조회)

---

## 0. 한 줄 요약

**GHOSTLINE** = 상대 팀의 수비 라운드를 "셋업 단위"로 복원해 주고, 그 셋업이 확률적으로 몇 %인지(근거 n·신뢰도 포함) 보여 준 뒤, **거기 때리는 카운터 한 장**을 뽑아 주는 VALORANT 코칭 도구. 카테고리 1 (VAL/GC) 출품 + Bonus(AI-Powered Workflow Story) 동시 노림.

- 빌드 도구: **Junie CLI** (JetBrains AI Coding Agent, Junie Lite 무료 티어) — 샌드박스 설치·기동 검증 완료.
- 데이터: 공식 **GRID starter repo**(공개 GitHub, 가입·키 불필요, clone만 하면 됨) 1.4GB, VAL 857 series / 2,081 games + ability position supplement 856개.
- 데모: 정적 웹앱(브라우저에서 동작), 집계 팩만 포함 → GRID 원본 데이터 재배포 없음.

---

## 1. 대회 팩트 (원문 확인 기준)

| 항목 | 내용 |
|---|---|
| 이름 | Cloud9 x JetBrains: Sky's The Limit Hackathon 2026 — "Scout smarter. Draft sharper. Build with JetBrains." |
| 상금 | 총 $25,000. 카테고리별 Best $6,000(+$100 C9 기프트카드, JetBrains All Products Pack 1년, GRID Premium Media Package 1년, GDC 티켓+왕복 항공·호텔) / Runner-up $2,000 / Bonus $1,000. 프로젝트당 카테고리 1개 + Bonus 1개만 수상 가능. |
| 등록·제출 | 2026-11-17 11:00 PT ~ **2027-01-12 11:00 PT = 2027-01-13 04:00 KST** |
| 심사 | 2027-01-27 15:00 PT ~ 2027-02-03 15:00 PT (= 1/28 08:00 ~ 2/4 08:00 KST), 발표 ~2027-02-08 12:00 PT |
| 참가 | 전 세계(미국 제재국 등 제외), 성인. 한국 거주 성인 OK. 1인/팀 모두 가능. 조회 시점 참가자 7,294명. |
| 카테고리 | 1) **VAL/GC: VALORANT Tactical Scouting, Utility Placement & Operator Profiler** — 블루프린트 2종(Utility Placement & Ability Analysis Engine / Operator Tendency & Sniper Profiler) 또는 자체 pro-tier 혁신. 2) LoL: Macro Scouting & Draft Management System — 자동 매크로 스카우팅 / Fearless Draft 지원 Modular Draft Organizer 또는 자체 혁신. 3) Event Mini Game — 부스용 미니게임(Rider 권장, Riot 콘텐츠 재현 금지·원작 이름/아트 사용). |
| Bonus | **Best AI-Powered Workflow Story** $1,000 — 본선 출품작과 함께 JetBrains IDE/Air/Junie로 만든 과정을 글로 쓰거나 짧은 영상으로. 본선 1개 + Bonus 1개 동시 수상 가능. 직접 URL 제출(공개 레포의 `AI_SHOWCASE.md`도 명시적으로 허용). |
| JetBrains 요건 | JetBrains IDE(IntelliJ IDEA, PyCharm, WebStorm, Rider, DataGrip 등), JetBrains Air, **AI Coding Agent Junie** 중 **최소 1개**로 빌드. 다른 에디터 병용 가능. `.idea`/`.junie`/`.air` 폴더 커밋 권장(증거). |
| 참가자 증정 코드 | All Products Pack 1개 + AI Ultimate 1개를 "재고 소진 시까지" 지급 — **2026-12-29자로 소진**(rules 4항 원문). 코드 기대 금지. |
| Junie 무료 티어 | **Junie Lite**: 모든 JetBrains 계정(무료 계정 포함)에 자동 포함, 카드 불필요, 만료 없음(문서 2026-12-29자). Junie CLI·Air-in-IDE에서 사용. **Junie API 키 인증에는 미포함 → JetBrains 계정 로그인 필수.** ⚠ 홈 FAQ에는 "Offer valid until 31 Dec 2026" 문구가 남아 있음 → 로그인 시점에 확인. 폴백: BYOK(사용자 OpenAI/Anthropic/Google 키) 또는 JetBrains AI Pro 30일 무료 트라이얼. |
| GRID 데이터 | 공개 레포 `github.com/cloud9esports/stl-hackathon-2026-grid-starter` (1.4GB, 파일당 ≤3MB). **GRID 가입·API 키·Cloud9 가입 불필요** — 공개 샘플이 곧 공식 데이터 전체. VAL 857 series/2,081 games + `val-ability-supplements` 856개(캐스트 위치·시선·속도 보강), LoL 745 series/1,741 games, `meta/` CSV 6종. 카테고리 1~3 모두 GRID는 선택 사항(있으면 유리). |
| 데이터 라이선스 | 해커톤 기간 내 프로젝트 빌드·심사 데모 용도만. **원본·파생 추출물 커밋 금지**(비공개 레포도 금지), 재배포/미러/상업·베팅 이용 금지, 해커톤 종료 후 사용 금지. **집계 결과·코드·차트·스크린샷은 커밋 가능**, 심사 데모용 소량 발췌 허용. 반드시 클론을 프로젝트 밖에 두고 `STL_DATA_DIR`로 참조. |
| 제출물 | ① 공개 GitHub 레포(소스·에셋·실행법 + 루트에 오픈소스 LICENSE, About에 감지) ② 동작 데모 URL(웹이면 URL 하나; 심사 기간 2/3까지 무료·제한 없음) ③ 영문 텍스트 설명(기능 + JetBrains 도구별 역할) ④ Methodology write-up ⑤ **공개 YouTube ≤3분 데모 영상**(제3자 상표·저작권 음악 금지) ⑥ 카테고리 1개 ⑦ (Bonus) 워크플로 스토리 URL. 모든 제출물 영문. |
| 심사 | Stage 1 pass/fail(테마 적합 + JetBrains 도구 사용) → Stage 2 **동일 가중 5기준**(아래) → 동점 시 기준 순서대로 tie-break. AI 기반 분석 병용 가능. 심사위원은 프로젝트를 직접 실행하지 않아도 되고 **텍스트·이미지·영상만으로 심사할 수 있음** → 영상·스크린샷·설명문이 자체로 완결돼야 함. |
| 심사 기준(가중치 동일) | 1. Technological Implementation 2. Design 3. Potential Impact 4. Quality of the Idea 5. Presentation |
| 심사위원 | Cloud9 8명: Jack Etienne(CEO·공동창업자), Christian Rivera(LoL 헤드코치), Johnny Pulatie(AGM), Halee Mason(VP BD & Tech), Julien Cheng(SWE Manager), Dhruv Bhanderi(AI Engineer), Topher Miller(Partnership), Andrew La(Events) / JetBrains 5명: Artem Savelev(ML Engineer), Egor Kharitonenko(SWE), Pedro Calção(Software Architect), Roman Prokashev, Aleksandra Krupskaya. |

### 카테고리 1 전용 심사 포인트 (submission-specifics 원문 요지)
- 라운드 단위 근거 필수: **sample size, 분석한 라운드/매치 수, 빈도**를 반드시 노출.
- 채팅봇 프롬프트 형식 말고 **시각적으로 바로 읽히는** 도구: 히트맵(명도/색 그라데이션 또는 "75/100 rounds" 같은 숫자), 필터(상대·맵·선수·에이전트·조합·패치·사이드·무기·어빌리티).
- Judges Look For 예시 그대로: *"Opponent A most often (60%) uses their Sentinel utility at Point (X, Y) on Map B."*
- Next level: **Anti-Strat Solutions for Cloud9**(자주 쓰는 셋업을 깨는 데이터 기반 대응 제안), **Self-Scouting**(Cloud9·Cloud9 GC 자신의 반복 성향).
- 데이터 한계 명시: GRID는 ability **cast 시점**의 선수 위치·시간만 주고 **landing 지점은 안 준다** → 투사체/설치 보강(inference)은 자유롭게 탐구 가능, 정확한 착탄 복원은 요구되지 않음.

---

## 2. 컨셉 — GHOSTLINE: "상대의 수비 셋업을, 그들이 쓰기 전에 재생한다"

### 2.1 왜 카테고리 1인가 (다른 카테고리 배제 이유)
- **Cat 1**: 우리에게만 있는 무기 = `val-ability-supplements`(캐스트마다 3D 위치+시선+속도, 약 5Hz). 경쟁자 대부분은 이걸 그냥 점 히트맵으로 뿌린다. 우리는 **라운드 단위 "셋업"으로 묶어** 해석하는 한 단계 위에서 차별화한다. 또한 VR/GC(게임 체인저스)라는 Cloud9이 직접 요청한 타깃이 있고, Cat 1 블루프린트(유틸 배치)와 정면으로 맞는다.
- **Cat 2 (LoL)**: 공간 보강 데이터가 없다(드래프트·매크로 이벤트만). Fearless Draft 정리 도구·드래프트 승률 예측은 참가자들이 가장 많이 찍을 영역(스프레드시트 대체). 차별화 근거(데이터 우위)가 약하다.
- **Cat 3 (부스 미니게임)**: 진입장벽이 가장 낮아 출품 수가 가장 많고, "Rider 권장"인데 우리 샌드박스는 GUI IDE를 못 돌린다(Junie CLI는 가능). 코칭 임팩트도 낮다.
→ **Cat 1 단일 출품 + Bonus**.

### 2.2 제품 정의 (한 문장)
> 코치가 "상대·맵"을 고르면, GHOSTLINE이 그 팀의 수비 라운드를 GRID 데이터에서 다시 조립해 **그들이 실제로 돌린 셋업(트립·봇·장벽·시야유틸 배치 조합)**을 빈도순 플레이북으로 보여 주고, **1번 셋업을 깨는 진입 경로·클리어 스팟·한 장 브리핑**을 인쇄 가능한 스카우트 카드로 뽑아 준다.

### 2.3 다섯 개 모듈
1. **Ghost Round (재구성)** — 각 수비 라운드의 프리즈타임 종료 후 첫 ~25초 안에 깔린 설치형 유틸을, 캐스트 시점 좌표·시선·(던지는 유틸은 추정 거리)로 맵 위에 재생. 라운드 하나를 고르면 "그 라운드 수비 셋업"이 맵 위에 유령처럼 그려진다. 플레이어별 누가 어디 서는지(스탠딩 스팟)까지.
2. **Playbook (셋업 클러스터링)** — (상대, 맵, 수비)별로 라운드들을 셋업 유사도(위치 허용오차 내 매칭, Jaccard)로 묶어 "셋업 A/B/C"로 이름 붙이고 빈도·근거 라운드 목록 표시. 예: `A-메인 더블 트립 + B-사이트 알람봇`, `12/19 수비 라운드 (63%) · 5시리즈`.
3. **Confidence Engine (근거·신뢰도)** — 모든 수치에 `n=라운드/시리즈`; Wilson 95% 구간; **split-half 안정성**(시리즈 전반/후반에서 같은 셋업이 반복되는가); **한 매치 몰림 경고**; 저정밀 시리즈(VCT Americas 2025는 1Hz) 가중치 분리; 패치·에이전트 변경에 따른 드리프트 표시. → "이 습관은 진짜인가 소음인가"에 답한다.
4. **Counter-Strat Compiler** — 상위 셋업 확률 가중으로:
   - 사이트별 노출도(어느 사이트가 얇은가) → 기본 추천 사이트
   - **Gap Map**: 셋업 유틸 커버리지 래스터 + 가장 안 덮인 진입 경로 강조
   - **Clear Spots**: 상위 셋업의 트립/봇 위치를 깰 수 있는 클리어 포인트 목록(에이전트·유틸·좌표·근거 라운드)
   - **Scout Card**: 위 내용을 원페이지(인쇄용 HTML/PDF)로 자동 생성. 주장마다 `[n=..]` 태그.
5. **Self-Scout Mirror** — 같은 엔진을 **Cloud9 / Cloud9 GC** 라운드에 돌려 "우리 수비의 들킬 포인트"를 보여 준다(브리프의 Next-level 항목 직격).

### 2.4 3분 데모의 뼈대 (와우 모먼트)
1. 0:00 — 문제: "코치는 상대 트립 위치를 찾느라 VOD를 몇 시간씩 돌린다. 히트맵은 점만 보여 줄 뿐, 그들이 **어떤 셋업으로** 서는지는 안 알려 준다."
2. 0:20 — 상대·맵 선택 → Playbook 카드 3장(빈도·n·안정성).
3. 0:45 — **Ghost Round**: 카드 클릭 → 맵에 셋업이 프리즈타임부터 차례로 그려지고, 라운드 타임라인 스크럽.
4. 1:20 — **Confidence**: "이 셋업 12/19, 95% CI ±19%p, split-half 안정, 3개 시리즈에서 재현" vs "이건 1매치 몰림 주의".
5. 1:45 — **Compile counter** → Gap Map·Clear Spots·Scout Card PDF.
6. 2:15 — **Self-Scout Mirror**: Cloud9 GC 자신의 수비 셋업 편중.
7. 2:35 — "built end-to-end with Junie CLI (JetBrains) on Junie Lite; `.junie/`와 커밋 로그로 전 과정 추적 가능" → 마무리.

### 2.5 왜 500개의 흔한 출품을 이기는가

| 흔한 출품(예상) | GHOSTLINE | 심사 기준에서의 차이 |
|---|---|---|
| ability 캐스트 점 히트맵 대시보드(블루프린트 그대로) | 라운드 **셋업 조합** 단위 클러스터링 → 코치가 실제로 쓰는 개념으로 번역 | Quality of the Idea / Potential Impact |
| "Ask the stats" LLM 챗봇 래퍼 | 챗봇 아님. 시각적 도구 + 근거 드로어 + 인쇄 카드 | Technological Implementation / Design |
| n=숫자만 툴팁에 | Wilson CI·split-half·몰림 경고·정밀도 가중 — 통계적으로 정직 | Tech Impl / Quality of the Idea |
| "인사이트"에서 멈춤 | **Counter-Strat Compiler**(사이트 노출도·Gap Map·Clear Spots·Scout Card) | Potential Impact (심사 Next-level 항목) |
| 자기 팀 분석 없음 | **Self-Scout Mirror**(Cloud9·Cloud9 GC) | Potential Impact |
| Junie를 README에 한 줄 언급 | 빌드 전 과정 Junie CLI(Junie Lite) 사용, `.junie/` 규칙·스킬·커맨드·세션 로그·커밋 흔적을 증거로 커밋 + Bonus 스토리 | Technological Implementation + Bonus |

---

## 3. 심사 기준 1:1 매핑 (동일 가중 5 + Bonus)

| # | 심사 기준 (원문 질문) | GHOSTLINE가 보여 줄 증거 | 어디서 보나 | 검증 방법 |
|---|---|---|---|---|
| 1 | **Technological Implementation** — JetBrains 도구를 얼마나 철저히·숙련되게 썼나? 진짜 노력·비자명한 구현인가? | ① Junie CLI(Junie Lite)로 Day 1부터 빌드: `.junie/AGENTS.md`(프로젝트 규칙), `.junie/rules/`, `.junie/commands/`, `.junie/skills/grid-valorant/SKILL.md`, 세션/커밋 로그 ② 비자명 구현: zstd 스트리밍 이벤트 소싱으로 라운드 상태 재구성(full/partial state·롤백 `!` 이벤트·멀티세션 처리), 능력 cast 위치→셋업 벡터, 공간 클러스터링, Wilson/split-half 통계, 커버리지 래스터 ③ 테스트·재현 파이프라인 | 레포 `.junie/`, `pipeline/`, `docs/AI_WORKFLOW.md`, 영상 2:35 | `pytest` 통과 수, `make build` 재현 로그, Junie 세션 타임스탬프 |
| 2 | **Design** — 기술 POC가 아니라 완결·일관된 제품 경험인가? | 코치 워크플로 4단계 화면(상대 선택 → 플레이북 → 고스트 라운드 → 카운터/스카우트 카드), 브로드캐스트풍 다크 UI, 맵 위 애니메이션, 키보드·필터, 빈/오류 상태, 인쇄 CSS, 모바일 폭 대응 | 라이브 데모, 영상 0:20~2:15, 스크린샷 | 직접 검수 체크리스트(모든 화면 스크린샷 확인 후 제출), Lighthouse |
| 3 | **Potential Impact** — 진짜 문제를 진짜 사용자에게 푸는가? 시연이 실제로 그 문제를 푸는가? | 문제: 코치의 VOD 스크러빙(수 시간)→2분. 실데이터 예시 인사이트(근거 n 포함, Counter·Self-Scout), Cloud9 VAL·GC 실제 매치 데이터 사용, 대회 후 어떤 상대에게도 재현 가능(GRID 시리즈 단위), 스카우트 카드가 바로 선수 브리핑에 쓰임 | 영상 0:00, 1:45~2:30, `METHODOLOGY.md` | 실제 데이터로 뽑은 예시 주장 5개를 `meta/games.csv`와 대조 확인 |
| 4 | **Quality of the Idea** — 얼마나 독창·신선한가? 기존 개념과 다른가? | "히트맵"이 아니라 **라운드 셋업 플레이북 복원 + 통계적 정직성 + 카운터 컴파일러 + 셀프 미러**. 히트맵을 래스터가 아닌 "셋업 클러스터"로 바꾼 것, 신뢰도 엔진, 카운터 출력의 조합이 독창적 | 영상, 데모, README 첫 화면 | 경쟁작(공개 제출물·전년 수상작)과 기능 대조표 |
| 5 | **Presentation** — 영상이 끝까지 동작을 보여 주는가? 문제·대상·왜 중요한지가 명확하고 따라가기 쉬운가? | 3분 스토리보드(2.4), 실제 화면 녹화만 사용, 영어 내레이션+자막, "문제→데모→증거→영향→빌드" 구조, 1080p, 음악 없음(상표·저작권 이슈 0) | YouTube 공개 영상 | 최종 영상 프레임별 점검, 길이 ≤3:00 확인 |
| B | **Bonus: Best AI-Powered Workflow Story** — JetBrains IDE/Air/Junie로 만든 과정을 얼마나 명확·완결되게 보여 주나? | `AI_SHOWCASE.md`(공개 레포): 실제 Junie 세션 인용(타임스탬프·프롬프트·해결 부제), Junie가 잡아낸 실제 버그 사례(예: `games[-1]` 활성 게임 규칙, 라운드 번호 위치), `.junie/` 설정이 빌드를 어떻게 바꿨는지, 사람 vs Junie 역할 분담, 한계도 정직하게 | Bonus 링크 = 레포 `AI_SHOWCASE.md` URL | 실제 로그 파일에서만 발췌(지어내기 금지) |

**1차 관문(Stage 1 pass/fail)**: 테마(Cat 1 스카우팅·유틸 배치) 적합 ✓, JetBrains 도구(Junie CLI) 실사용 ✓ → 별도 리스크 없음.

---

## 4. 아키텍처 · 스택 · 데이터

### 4.1 데이터 소스 (모두 공개·무가입)
- `cloud9esports/stl-hackathon-2026-grid-starter` — 프로젝트 **밖** `work/stl-hackathon-2026-grid-starter/`에 클론. 코드는 `STL_DATA_DIR`로 참조(기본값 `../stl-hackathon-2026-grid-starter`).
- 규모: VAL 857 series / 2,081 games(2025-01-16~2026-09-02) + ability supplement 856개, LoL 745/1,741, `meta/` 6개 CSV(teams/players/tournaments/characters/games/rosters).
- **Cloud9 관련 커버리지**
  - VAL `Cloud9` (team_id 79): VCT Americas 2025 **19 series / 45 games** (Kickoff 22·Stage1 42·Stage2 42 series 중), 2025-01-18~2025-08-30.
  - VAL `Cloud9 GC` (team_id 3429): Game Changers NA – Split 2 2026 **9 series / 21 games** (2026-07-13~2026-09-02).
  - LoL `Cloud9 Kia`: 142 games (이번 출품 범위 밖).
- **상대 풀(빌드 1차 범위)**: VCT Americas 2025 106 series/265 games(12팀: Sentinels, G2, NRG, MIBR, 100 Thieves, KRÜ, Leviatán, FURIA, LOUD, EG, 2GAME, Cloud9) + Game Changers NA 2026 82 series/196 games. 필요 시 전 VAL 857 series로 확장(파싱 1시리즈 ≈1~2초 → 전체 30분 내).
- **맵 아트**: Riot 맵 좌표를 쓰는 공개 맵 API(valorant-api.com) 미니맵 또는 데이터에서 유도한 자체 스키매틱. GRID 좌표는 Riot 월드 좌표와 원점이 달라(검증: 제공 multiplier 적용 시 lotus/ascent에서 UV 범위 초과) **앵커 기반 아핀 보정** 필요 — Day 2 타임박스 과제, 폴백은 "선수 위치 밀도로 그린 자체 맵 외곽선"(데이터 유래 오리지널 아트라 IP 이슈도 0).
- **라이선스 준수 설계**: 원본 `.zst`·디컴프 `.jsonl`·파생 DB는 `.gitignore` + `scripts/check_no_data_leak.sh`로 커밋 전 차단. 레포·호스팅에는 **집계 팩**(클러스터 중심/빈도/신뢰구간/래스터)만. README에 재현 절차 명시(심사위원이 starter repo를 클론해 파이프라인 재실행 가능). 공개 데모에는 소량의 라운드 예시(≥ 몇 라운드)만.

### 4.2 데이터 파이프라인 (`pipeline/`, Python 3.12 + `zstandard`)
```
STL_DATA_DIR (실제 클론, argv/env)
  │
  ├─ ingest.py     series.csv/meta/rosters → 대상 series 목록 (team, event, date, patch)
  ├─ rounds.py     피드 1패스: 라운드 상태 재구성
  │                  · round-started-freezetime full state: 맵/라운드번호/팀 사이드/선수·에이전트/포지션/머니
  │                  · round-ended-freezetime: 액션 시작 시각, 바이 후 loadoutValue(경제 분류)
  │                  · team-won-round, plantBomb 위치, player-used-ability id→round
  ├─ casts.py      supplement join: grid_event_id→round, t=cast−action_start, pos/view/vel, quality
  │                  · setup window: 수비 · 설치형 유틸 · 0≤t≤25s (중앙값 1.7s, p90≈18~19s)
  ├─ setups.py     라운드 셋업 벡터(ability, 位置 버킷 250cm, 추정 착지/설치점)
  │                  → (팀, 맵)별 클러스터링(허용오차 2.5m, Jaccard≥θ) → 셋업 A/B/C, 빈도, 라운드 목록
  ├─ confidence.py Wilson 95% CI · split-half 재현율 · 몰림(단일 series 집중) 플래그 · 정밀도 가중 · 패치 드리프트
  ├─ counter.py    커버리지 래스터(가우시안 커널) · 사이트 노출도 · Gap 경로 · Clear Spots · Scout Card 데이터
  └─ build_pack.py → web/public/packs/{teams,maps,playbooks,evidence,counter,selfscout}.json  (집계만)
```
- 처리 속도(실측): 1 series(피드+supplement) ≈ **1~2초**, 메모리 스트리밍. 188 series ≈ 5~6분.
- 저장 매체: 분석 중간물은 `.derive/`(git-ignore, Parquet/SQLite), 웹은 JSON 팩.

### 4.3 웹 (`web/`, Vite + React + TypeScript, SVG/Canvas)
- 화면: `Home`(상대·맵 카드) → `Playbook`(셋업 카드·빈도·신뢰도) → `Ghost Round`(맵 애니메이션·타임라인 스크럽·선수 스팟) → `Counter`(노출도·Gap Map·Clear Spots·Scout Card 인쇄) → `Self-Scout`(Cloud9/Cloud9 GC).
- 정적 빌드(`dist/`)를 **GitHub Pages**(공개 레포, 추가 계정 0)에 배포. 대안: Vercel/Cloudflare Pages.
- 로컬 재현: `make data && make build && make dev` — 클론만 있으면 심사위원이 전체 파이프라인 재실행해 팩을 재생성.

### 4.4 빌드 도구 (JetBrains)
- **Junie CLI 26.12.2 (build 4327.12)** — 샌드박스 설치·기동 검증 완료(`junie --help`, TUI 첫 프레임 렌더 확인). 인증은 JetBrains 계정 로그인(Junie Lite 무료)만 하면 됨(아직 로그인 안 함, 비밀값 없음).
- 레포에 커밋할 JetBrains 증거: `.junie/AGENTS.md`(또는 `AGENTS.md`+`.junie/playbook.md`+`.junie/rules/*.md`), `.junie/commands/*.md`(예: `/verify-data`, `/build-pack`), `.junie/skills/grid-valorant/SKILL.md`(GRID 데이터 규칙 스킬), `.junie/` 세션 기록은 스크린샷/로그 발췌로 `docs/AI_WORKFLOW.md`.
- JetBrains Air는 GUI IDE가 필요해 이 리눅스 샌드박스에서는 사용 불가 → **Junie CLI 하나로 요건 충족**(규칙: "at least one JetBrains tool").

### 4.5 실데이터로 확인한 사실 · 함정 (2027-01-01 검증)
- `player-used-ability`의 actor.state.game.position은 2D이고 지연이 있음 → supplement `interpolated.position/view` 사용.
- **full state의 `seriesState.games[]`는 시리즈 내 누적 게임 목록** → 현재 게임은 마지막 원소(`games[-1]`). 첫 원소를 쓰면 2·3세트가 전부 1세트 상태로 오염됨(초기 프로브에서 실제로 발생 → 수정).
- 라운드 번호는 게임의 `sequenceNumber`가 아니라 **round actor의 `state.sequenceNumber`**.
- `rosters.csv`의 `side`는 게임당 1개 값 → **하프 사이드 스위치** 반영 안 됨. 라운드별 사이드는 `round-started-freezetime` full state의 팀 side를 써야 정확.
- VCT Americas 2025(Cloud9 2025 시리즈 포함)는 이동 샘플 **1Hz(저정밀)**, Game Changers NA 2026은 5Hz. supplement `quality`(ok/gap_exceeded/missing_*)와 함께 가중 분리 필요.
- `session_valid=false` 시리즈 58개(40 VAL), 2세션 파일 3개(VAL 2855006, 2890336; LoL 2885343), 2855902는 무효(보강 파일 없음).
- 셋업 유틸은 프리즈타임 종료 후 **중앙값 1.5~1.7초**에 깔림(p90 18~19초) → "셋업 윈도우 25초, 수비, 설치형 유틸" 정의 타당.
- 프로브 실측(2시리즈): 2972936(Cloud9 GC vs HIMMERS, GC NA S2 2026 플레이오프) — 3맵(abyss 21·lotus 20·ascent 21라운드) 62라운드, in-grid 캐스트 1,976, 수비 캐스트 959, 셋업 캐스트(≤25s) 137. 2819690(Sentinels vs Cloud9, VCT Americas S2 2025) — 3게임 40라운드, 캐스트 1,385, 수비 687, 셋업 104.
- 맵 좌표: GRID cm 좌표 ↔ Riot 미니맵 UV 정렬은 아직 미해결(단순 multiplier 불일치 확인) → Day 2.

---

## 5. 10일 타임라인 (KST, 오늘 2027-01-01 기준 · 마감 01-13 04:00)

| Day | 날짜 | 작업 | 완료 기준(DoD) | 사용자 의존 |
|---|---|---|---|---|
| 0 | 1/1(오늘) | 리서치·규칙·데이터·Junie 설치·스캐폴드·프로브 | 이 문서, `pipeline/probe_rounds.py` 실행 성공 | — |
| 1 | 1/2(토) | **Junie 로그인 후** 수집 파이프라인 정식화: ingest→rounds→casts→Parquet, VCT Americas 2025+GC NA 2026 188 series 처리, meta 대조 테스트 | 188 series 처리, 라운드 수·승패가 `meta/games.csv`와 일치, pytest 녹색 | **A. JetBrains 로그인** |
| 2 | 1/3(일) | 맵 캘리브레이션(앵커: plant 클러스터=사이트, 프리즈타임 스폰) + Ghost Round 렌더 프로토타입 | 3개 맵에서 plant·스폰이 맵 위 정위치, 스크린샷 검수 | — |
| 3 | 1/4(월) | 셋업 벡터·클러스터링·플레이북·라벨 | 상대·맵별 셋업 카드 산출, 수동 검수 2개 팀 | — |
| 4 | 1/5(화) | Confidence 엔진 + Evidence 드로어 데이터 | 모든 카드에 n·CI·안정성·플래그 표시 | — |
| 5 | 1/6(수) | Counter-Strat Compiler + Scout Card 인쇄 | 상위 셋업→Gap Map·Clear Spots·PDF 1장 생성 | — |
| 6 | 1/7(목) | 웹앱 조립(5화면, 디자인 시스템) | 영상에 쓸 전체 플로우 클릭 가능 | — |
| 7 | 1/8(금) | Self-Scout Mirror(Cloud9·Cloud9 GC) + 디자인 폴리시·성능 | 전 화면 스크린샷 검수(내가 먼저 지적할 것 다 고침) | — |
| 8 | 1/9(토) | 전 데이터 실행·QA·**공개 데모 배포** | 데모 URL 심사위원 접근 가능, 데이터 누수 검사 0건 | **E. 배포 승인** |
| 9 | 1/10(일) | README·METHODOLOGY·AI_SHOWCASE·데모 영상 녹화·**YouTube 공개 업로드** | 영상 ≤3:00, 공개 URL, 상표/음악 없음 | **D. YouTube 승인** |
| 10 | 1/11(월) | **GitHub 공개 푸시**·Devpost 폼 작성·루브릭 자체 감사 | 공개 레포 LICENSE 감지, 제출 폼 6항목 완비 | **C. GitHub 승인**, **B. Devpost Join** |
| Buf | 1/12(화) | 최종 수정 → **18:00 KST 동결** → **22:00 KST 제출** (마감 6시간 전) | Devpost 제출 완료 스크린샷 | **F. Submit 승인** |

> 제출 마감은 1/13 04:00 KST. 1/12 22:00 제출로 6시간 버퍼. 심사 기간(2/4 08:00 KST까지) 데모·레포는 그대로 유지.

---

## 6. 사용자에게 필요한 정확한 단계

### A. (빌드 착수 전, 단 1회) **JetBrains 무료 계정 로그인** ← 유일한 로그인
- 왜: Junie Lite(무료)는 **JetBrains 계정 로그인에만** 붙는다(API 키 인증엔 미포함). Cat 1 요건 "JetBrains 도구 사용"과 Bonus 스토리의 근거가 전부 이 로그인에서 나온다. 대회 지급 코드는 소진(2026-12-29).
- 어떻게: 내가 Junie CLI 로그인 화면을 띄우면 브라우저에 뜨는 JetBrains 로그인 페이지에서 **사용자가 직접** 로그인(계정 없으면 무료 가입, 카드 불필요). 나는 비밀번호를 보지도 저장하지도 않는다.
- 비용: 0원. 되돌리기: 로그아웃하면 끝.
- 폴백: Junie Lite가 막히면 BYOK(사용자 OpenAI/Anthropic/Google API 키) 또는 JetBrains AI Pro 30일 무료 트라이얼. 그래도 안 되면 PyCharm Community(무료 IDE) 사용 기록으로 요건 충족.

### B. Devpost "Join Hackathon" (제출 전, 1/11까지)
- cloud9.devpost.com에서 **Join Hackathon** → Devpost 로그인(제공된 Google `the entrant Google account`으로 가능) 또는 신규 무료 계정. 참가자 목록에 이름이 공개됨(되돌리기 어려움) → 사용자 승인 후 진행.

### C. GitHub 공개 레포 생성·푸시 승인 (1/11)
- `@rakworksstudio` 아래 공개 레포(예: `ghostline`) 생성 + MIT LICENSE + 코드/문서 푸시. 공개적으로 남는 행위 → 승인 필요.

### D. YouTube 공개 업로드 승인 (1/10)
- ≤3분 데모를 사용자 Google 계정의 YouTube 채널에 **공개** 업로드(채널 없으면 생성 필요). 영상은 내가 녹화·편집·영문 자막까지 끝낸 상태로 올린다.

### E. 공개 데모 배포 승인 (1/9)
- 1순위: 새 GitHub 레포의 **GitHub Pages**(추가 계정 불필요). 대안: Vercel/Cloudflare Pages. 집계 팩만 배포(원본 데이터 없음).

### F. Devpost 최종 Submit 승인 (1/12)
- 폼 항목: 레포 URL·데모 URL·영문 설명·Methodology·Tooling·영상 URL·카테고리 1·Bonus URL. 전부 채운 뒤 사용자 확인 받고 제출.

---

## 7. 리스크 & 폴백

| 리스크 | 영향 | 대응/폴백 |
|---|---|---|
| Junie Lite 문구 충돌("valid until 31 Dec 2026") | 빌드 도구 | 로그인 시점 확인. 막히면 BYOK/30일 트라이얼, 최후 PyCharm Community 사용 증거 |
| 맵 좌표 정렬 실패 | 시각 품질 | Day 2 타임박스. 폴백: 선수 위치 밀도로 그린 자체 스키매틱 맵(오리지널 아트) |
| 셋업당 표본 n 작음 | 인사이트 신뢰 | Confidence 엔진이 정면 해결(구간·몰림 플래그). 맵·사이트 단위 집계로 보완 |
| cast 위치 ≠ 실제 설치/착지 위치 | 정확도 | 설치형은 cast 지점=설치 지점 근사(오차 거리 표기), 투사체는 시선 방향+학습 거리 추정+불확실성 링 표시. 과장 주장 금지 |
| 2026 시즌 Cloud9 VAL 데이터 없음(2025까지만) | 최신성 | 도구를 "임의 GRID 시리즈"에 일반화, 데모는 GC 2026(5Hz) + VCT Americas 2025 상대 풀. 데이터 기간 명시 |
| 심사위원 심사 기간 접근 | 실격 위험 | GitHub Pages 공개 유지, 2/4 08:00 KST까지 변경 없이 유지 |
| 데이터 라이선스 위반 | 실격 위험 | `.gitignore` 4종 + 커밋 전 검사 스크립트, 집계 팩만 커밋, README에 재현 안내 |
| 마감(04:00 KST) 착각 | 실격 | 1/12 18:00 동결, 22:00 제출. Devpost 마감 시각 재확인 |
| 제출물 영문·상표 | 감점/실격 | 모든 제출물 영문, 영상에 음악·제3자 로고 금지(Cloud9/JetBrains 이름은 사실 언급만) |

---

## 8. 이번 실행에서 실제로 검증한 것 (증거 로그)

| 항목 | 결과 | 증거 |
|---|---|---|
| Junie CLI 설치(로그인 없이) | ✅ 설치 성공, `Junie 26.12.2 (4327.12) linux-amd64`, `junie --help` 정상, TUI 첫 프레임 렌더 | `~/.local/bin/junie`, `~/.local/share/junie/versions/4327.12`, `tmp/junie-install.log` |
| 설치 전제조건(샌드박스 특이사항) | 기본 이미지에 `unzip` 없음 → 파이썬 shim(`~/.local/bin/unzip`, symlink/권한 보존) 투입 후 통과. `/tmp`가 128MB tmpfs라 135MB zip 실패 → `TMPDIR=~/tmp/junie-tmpdir`로 해결. 체크섬 검증 통과 | `scripts/`·본 문서 §4.4 |
| GRID 데이터 접근 | ✅ 공개 clone으로 `meta/`·`series.csv`·샘플 2시리즈(피드+supplement) 확보. 가입·키·로그인 0건 | `work/stl-hackathon-2026-grid-starter/` |
| 데이터 규모·Cloud9 커버리지 | VAL 857/2,081, supplement 856; VCT Americas 2025 106/265(Cloud9 19시리즈/45게임); GC NA 2026 82/196(Cloud9 GC 9시리즈/21게임); LoL 745/1,741(Cloud9 Kia 142게임) | `meta/games.csv`, `val/series.csv` 집계 |
| 라운드 문맥 재구성 프로브 | ✅ `pipeline/probe_rounds.py` — 1시리즈 1~2초. 2972936: 62라운드·수비 캐스트 959·셋업(≤25s) 137. 2819690: 40라운드·687·104 | `.derive/probe_*.json` (git-ignore) |
| 함정 3종 발견 | `games[-1]` 활성 게임, round actor의 라운드 번호, 하프 사이드 스위치 → 코드에 수정 반영 | `pipeline/probe_rounds.py` 주석 |
| 맵 정렬 | ❌ 미해결: Riot API multiplier로 GRID 좌표→UV 변환 시 lotus/ascent 범위 초과 | Day 2 앵커 보정 |
| 메인 에이전트/사용자 로그인 | ⏳ 미실시(설계상 사용자 몫) | — |

---

## 9. 파일 지도

```
work/cloud9-jetbrains-2027/
├── PLAN.md                      ← 이 문서 (마스터 플랜)
├── Makefile                     (probe / test / leak-check / data / web — 샌드박스엔 make 미설치, 명령은 직접 실행)
├── README.md                    (영문 공개 레포 README 초안)
├── LICENSE                      (MIT)
├── .gitignore                   (GRID 데이터 차단)
├── AGENTS.md                    (에이전트/Junie 공통 규칙)
├── .junie/
│   ├── playbook.md              (Junie가 읽는 프로젝트 플레이북)
│   ├── rules/data-license.md    (데이터 금지 규칙)
│   ├── commands/verify-data.md  (커스텀 슬래시 커맨드)
│   └── skills/grid-valorant/SKILL.md (GRID VAL 데이터 스킬)
├── pipeline/
│   ├── probe_rounds.py          (작동 검증된 Day-0 프로브)
│   ├── tests/test_probe.py      (pytest 3건 통과 — 데이터 없으면 통합테스트 skip)
│   ├── requirements.txt
│   └── README.md                (파이프라인 단계·스키마)
├── web/README.md                (프론트 화면·상태 설계)
├── docs/
│   ├── RUBRIC_MAP.md            (영문 루브릭 매핑)
│   ├── SUBMISSION_CHECKLIST.md  (제출 체크리스트)
│   ├── DATA_NOTES.md            (데이터 사실·함정·라이선스)
│   └── AI_WORKFLOW.md           (Junie 증거 모음; 주간에 루트 AI_SHOWCASE.md로 승격)
├── drafts/
│   ├── devpost-submission.md    (영문 제출문 초안)
│   ├── demo-video-script.md     (3분 스토리보드·대본)
│   └── AI_SHOWCASE.md           (Bonus 스토리 초안, 실로그로 채움)
└── scripts/
    ├── fetch_data.sh            (데이터 클론 명령)
    └── check_no_data_leak.sh    (커밋 전 검사)
```


---

## 10. 진행 로그

### 2027-01-01 — Day 6–8 로컬 빌드·시각 검수 완료 (공개 배포·영상·제출은 미실시)

- `web/`: Vite 5.4 + React 18 + TypeScript 앱 완성(해시 라우팅, `base:'./'`). 5개 필수 화면 + 인쇄용 Scout Card(`#/card/:team/:map`, A4 1페이지) 구현: `#/` Team & Map Selector, `#/playbook/:team/:map`, `#/ghost/:team/:map/:setup`, `#/counter/:team/:map`, `#/selfscout`. `npm run build`(tsc --noEmit + vite build) 무경고 성공.
- 데이터 확장(집계 유지 + 라이선스 §4(b) 소량 발췌): `pipeline/schematic.py` → `maps_geometry.json`(13맵, 41KB, 전 cast·plant·라운드시작 위치에서 유도한 자체 스키매틱 윤곽 — Riot 미니맵 아트 미사용), `pipeline/ghost_samples.py` → `ghost/<slug>/<map>.json`(232파일 · 1,591 라운드 · 1.54MB, 상위 셋업 595개 × 최대 3라운드: medoid + 유사도 상위 2; `emit.validate_ghost_excerpt`로 3×3·standing 10·casts 24 상한 강제). 팩 합계 8.8MB/481파일. `pytest 69 passed`, `scripts/check_no_data_leak.sh` 통과.
- Playwright 실제 스크린샷 검수(1440×900 · 390×844, 5화면 + 인쇄 매체): 실 라우트 콘솔 에러 0 · 404 0(존재하지 않는 라우트의 설계된 에러 상태 1건만 의도적 404) · 문서 가로 넘침 0 · Scout Card PDF 1페이지(A4) 확인. 지적·수정: 스키매틱 경계 열림(보더 패딩으로 contour 닫음), 짧은 뷰포트에서 Ghost 타임라인 접힘(스테이지 높이 49vh + 범례 오버레이), 라벨 잘림(anchor), eyebrow 구분자/복수형, 인쇄 카드 표 오버플로·타입 크기.
- 다음(Day 8 후반~10): 공개 배포 승인(E) → 데모 URL, 3분 영상(D), GitHub 공개 푸시(C), Devpost 제출(F).
