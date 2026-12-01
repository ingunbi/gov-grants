# 지원사업 레이더 (MVP)

기업마당 지원사업 공고를 매일 자동으로 모아 **마감일 순으로 정리**하고, 공고마다 **30초 요약**을 붙여 정적 사이트로 배포하는 파이프라인입니다.

```
[매일 06:00 KST, GitHub Actions]
  fetch     기업마당 API → data/live/notices.json (신규·변경 감지, 오래된 공고 정리)
  summarize Claude 구독(Claude Code)으로 새 공고만 구조화 요약 → data/live/enrich.json
            (run.py queue → claude -p prompts/summarize.md → run.py import, 하루 최대 50건)
  build     Jinja 템플릿 → dist/ 로 한 번 빌드해 보고(확인용) data/live를 커밋·push
[push를 받으면 Cloudflare Pages]
  build     pip install -r requirements.txt && python run.py build → dist/ 배포
```

사이트 주소: <https://gov-grants.pages.dev>

AI 처리는 전부 Claude 구독으로 합니다. API 키는 쓰지 않습니다.

## 바로 돌려보기 (키 없이)

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python run.py all --sample
.venv/bin/python run.py serve      # http://localhost:8000
```

샘플 모드는 `data/sample/`에 따로 저장되고, 페이지에 경고 배너와 `noindex`가 붙습니다. 실데이터와 섞이지 않습니다.

## 실데이터로 돌리기

1. **기업마당 API 키**: <https://www.bizinfo.go.kr/apiDetail.do?id=bizinfoApi> → 'API 사용 신청' (무료, 신청서에 시스템 IP를 적게 되어 있음)
2. `.env.example`을 `.env`로 복사해서 키를 채운 뒤:

```bash
.venv/bin/python run.py all      # 수집 → 빌드
```

요약은 아래 'Claude 구독으로 요약하기'를 보세요. 요약이 없어도 사이트는 원문 정보로 빌드됩니다.

## 배포 (Cloudflare Pages — GitHub 연동)

- Cloudflare Pages 프로젝트 `gov-grants`가 GitHub `ingunbi/gov-grants`의 `main`에 연결돼 있습니다. push가 들어오면 Cloudflare가 직접 빌드해서(`pip install -r requirements.txt && python run.py build`, `PYTHON_VERSION=3.12`) `dist/`를 배포합니다. **배포용 토큰은 필요 없습니다.**
- 빌드 설정과 환경변수는 Cloudflare 대시보드 › Workers & Pages › gov-grants › Settings에서 관리합니다.
- 주소(canonical, sitemap)는 `site.config.json`의 `base_url`입니다. 도메인을 사면 Pages 프로젝트 › Custom domains에 연결하고 `base_url`만 바꿔 push하세요.
- 예전 임시 주소 `gov-grants.ingunbi.workers.dev`는 `deploy/workers-dev-redirect/`의 Worker가 같은 경로의 pages.dev 주소로 301 이동시킵니다.

GitHub Actions(`daily-update`)는 매일 06:00에 수집 → 요약 → 빌드 확인 → `data/live` 커밋·push까지만 합니다. 수집 시각이 매번 바뀌므로 실행할 때마다 커밋이 생기고, 그때마다 Cloudflare가 다시 빌드해 D-day·마감 상태가 갱신됩니다.

1. Secrets: `.github/required-secrets.txt`에 적힌 키(`BIZINFO_API_KEY`, `CLAUDE_CODE_OAUTH_TOKEN`). `~/dev/services/grant-sites/scripts/set-secrets.sh`를 실행하면 한 번에 들어갑니다.
2. Actions 탭에서 `daily-update`를 한 번 수동 실행(Run workflow). 이후 매일 06:00에 자동으로 돕니다.

> **IP 제한 주의**: 기업마당 키가 신청서에 적은 IP에서만 동작하면, IP가 매번 바뀌는 GitHub Actions에서는 호출이 막힐 수 있습니다. 첫 실행 로그에서 `[fetch]` 오류가 나면 고정 IP 서버(작은 VPS, 집 Mac의 cron 등)에서 `run.py fetch`를 돌리고 `data/live`만 커밋하는 방식으로 바꾸세요.

## Claude 구독으로 요약하기

요약 대기열을 만들 때 기업마당 공식 PDF·HWPX 첨부를 내려받아 본문 발췌를 함께 넣습니다. PDF의 첫 16쪽에서 텍스트를 읽으며, 로컬 PDF 추출에는 Poppler의 `pdftotext`가 필요합니다(macOS에서는 `brew install poppler`). 이미지 스캔 PDF와 구형 HWP는 추출 대상에서 제외합니다. 읽을 수 없는 첨부는 건너뛰고 기존 공고 본문으로 요약합니다.


요약은 Claude Code(구독)가 합니다. 매일 워크플로가 아래 순서로 돌고, 로컬에서도 같은 명령으로 돌릴 수 있습니다.

```bash
.venv/bin/python run.py queue --limit 50     # → data/live/queue.json (요약할 공고, 마감 임박 먼저)
claude -p "$(cat prompts/summarize.md)" --permission-mode acceptEdits --allowedTools "Read,Write,Edit"
                                             # → data/live/inbox.json
.venv/bin/python run.py import               # 형식 검사 후 data/live/enrich.json에 반영
```

- 요약 규칙과 출력 형식은 `prompts/summarize.md`, 형식 검사는 `pipeline/enrich.py`의 `SCHEMA`입니다. 필드를 바꾸면 둘 다 고치세요.
- GitHub Actions는 `CLAUDE_CODE_OAUTH_TOKEN`(내 컴퓨터에서 `claude setup-token`으로 발급, 1년 유효)으로 로그인합니다.
- 하루 처리 건수는 저장소 변수 `SUMMARY_LIMIT`(기본 50)로 조절합니다.
- 구독 사용량을 다른 사이트들과 같이 쓰므로, 한도에 걸린 날은 요약만 건너뛰고 사이트는 그대로 배포됩니다. 내용이 바뀌지 않은 공고는 다시 요약하지 않습니다.

## 설정 (`site.config.json`)

| 키 | 설명 |
|---|---|
| `site_name`, `tagline` | 사이트 이름·설명 |
| `base_url` | 정식 주소 (canonical, sitemap에 사용). Cloudflare 빌드도 이 값을 씀. 환경변수 `SITE_BASE_URL`이 우선 |
| `adsense_client`, `adsense_slot` | 애드센스 승인 후 입력하면 광고 스크립트, 광고 자리, `ads.txt`가 자동으로 들어감 |
| `review_contact` | `/review/`의 사이트 운영자 문의 경로. 기본값 `null`에서는 자가 점검을 이용할 수 있음 |
| `closing_soon_days` | 며칠 남으면 '마감 임박'으로 볼지 (기본 7) |
| `retain_closed_days` | 마감 후 며칠까지 페이지를 유지할지 (기본 180) |
| `summary_limit` | `run.py queue`가 한 번에 요약 대기열에 넣는 건수 (기본 50, 환경변수 `SUMMARY_LIMIT`이 우선) |

## 운영자 문의 활성화

실제로 응답하는 운영자 문의 이메일 또는 접수 페이지를 준비하고, 그 경로를 안내하는 운영자 공개 페이지에서 확인하세요. 유료 적합성 검토를 운영한다면 검토 범위와 비용 안내 방식도 해당 페이지에 명시하세요. 확인한 다음 `review_contact`에 다음 값을 넣어 빌드합니다.

- `kind`는 유료 적합성 검토 문의에 `paid_review`, 일반 운영자 문의에 `operator_contact`를 입력합니다.
- `url`은 실제 HTTPS 접수 페이지 또는 `mailto:` 이메일 경로입니다.
- `verification_url`은 같은 문의 경로를 안내하는 운영자 공개 HTTPS 페이지입니다.
- `verified_on`에는 그 경로를 확인한 날짜를 `YYYY-MM-DD`로 적습니다.

모든 값이 유효한 실제 데이터 빌드에서 `/review/`에 문의 버튼과 확인 출처가 표시됩니다. 문의 접수는 설정한 외부 경로에서 이루어집니다.

## 검색 색인

기술·창업·수출·금융 분야 탐색 페이지와 원문을 제공하는 공고 상세, 공개 해설은 검색 색인 대상으로 운영합니다. 지역·마감 임박·새 공고 등 보조 목록과 자가 점검에는 `noindex`를 설정하고 사이트맵에서 제외합니다.

기업마당 원문에 조기 마감과 재공고가 확인되면 `content/superseded-notices.json`에 기존 공고 ID, 재공고 ID(`replacement_id`), 원문 확인일(`verified_on`)을 기록할 수 있습니다. 기존 공고 상세에 재공고를 안내하고 접수 목록과 사이트맵에서 제외합니다.

## 해설 글 쓰기

`content/posts/YYYY-MM-DD-slug.md` 파일을 추가하면 `/posts/slug/`로 발행됩니다. 맨 위에 `title`, `description`, `date`를 적고, `draft: true`면 배포에서 빠집니다(샘플 모드나 `--drafts`에서만 보임).

## 테스트

```bash
.venv/bin/python -m unittest discover -s tests -t .
```

`tests/test_summary.py`는 요약 대기열 순서와 결과 형식 검사(`run.py import`)를 확인합니다.

## 다음 단계 후보

- **K-Startup 공고 추가**: 공공데이터포털 `창업진흥원_K-Startup 조회서비스`(데이터셋 15125364, `getAnnouncementInformation01`). `pipeline/sources/`에 수집기를 하나 더 만들고 같은 스키마로 `normalize`하면 됩니다.
- **마감 알림 뉴스레터**: `feed.xml`(RSS)을 스티비·메일침프의 RSS 자동 발송에 연결
- **Search Console / 네이버 서치어드바이저**에 사이트 등록 후 `sitemap.xml` 제출
- **애드센스 신청**: 해설 글이 어느 정도 쌓인 뒤 신청하는 편이 승인에 유리
