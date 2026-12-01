"""분야별 탐색에 쓰는 기업마당 원문 발췌와 안내."""
from __future__ import annotations

import re
from urllib.parse import parse_qs, urlsplit


# 2026-12-02 기준, 마감일이 정해져 있고 접수 중인 공고 수가 많은 순서.
CATEGORY_GUIDES = {
    "기술": (
        "연구개발, 시험·인증, 장비 활용, 공정 개선에 필요한 공고를 비교하세요.",
        ("업종·소재지와 기술개발 단계가 요건에 맞는지 확인하세요.",
         "지원 항목, 기업 부담금, 과제 수행기간을 함께 확인하세요."),
    ),
    "창업": (
        "예비창업, 초기 사업화, 입주와 보육 공고를 비교하세요.",
        ("예비·기창업 구분과 업력 산정 기준일을 확인하세요.",
         "기존 사업자 보유나 같은 사업 수혜 이력이 제한 요건인지 확인하세요."),
    ),
    "수출": (
        "해외 전시, 물류비, 규격인증, 바이어 발굴 공고를 비교하세요.",
        ("수출 실적을 산정하는 기간과 대상 시장·품목을 확인하세요.",
         "이미 지출한 비용을 인정하는지, 자부담과 정산 증빙은 무엇인지 확인하세요."),
    ),
    "금융": (
        "정책자금 융자, 보증, 이자 지원 공고를 비교하세요.",
        ("융자 한도, 보증 한도, 실제 지원받는 이자 비용을 구분해 확인하세요.",
         "예산 소진 시 마감될 수 있으니 원문과 담당기관에서 접수 여부를 확인하세요."),
    ),
}

AMOUNT = re.compile(r"\d[\d,.]*\s*(?:%|(?:[억만천백]\s*){0,3}원|달러|USD|유로|EUR)", re.I)
EXPLICIT_HEADING = re.compile(r"^[□○]\s*(지원대상|신청자격|지원내용|지원규모)\s*[:：]\s*")
CONTACT = re.compile(
    r"(?P<email>[A-Z0-9._%+\-]+@[A-Z0-9.\-]+\.[A-Z]{2,})"
    r"|(?P<phone>(?<!\d)(?:\(?0\d{1,2}\)?[\s.-]*\d{3,4}[\s.-]+\d{4}|1[568]\d{2}[\s.-]+\d{4})(?!\d))",
    re.I,
)


def official_url(notice: dict) -> str:
    """공고 ID를 가리키는 기업마당 상세 URL만 원문으로 표시한다."""
    url = notice.get("url") or ""
    try:
        parts = urlsplit(url)
    except ValueError:
        return ""
    if (
        parts.scheme == "https"
        and parts.netloc in {"bizinfo.go.kr", "www.bizinfo.go.kr"}
        and parts.path.endswith(".do")
        and parse_qs(parts.query).get("pblancId") == [notice["id"]]
    ):
        return url
    return ""


def _excerpt(lines: list[str], max_length: int) -> str:
    text = " · ".join(lines)
    return text if len(text) <= max_length else text[: max_length - 1].rstrip() + "…"


def official_excerpts(notice: dict) -> tuple[str, str]:
    """기업마당 사업개요에서 자격과 지원 내용을 발췌한다."""
    marked = []
    explicit: dict[str, list[str]] = {}
    current: list[str] | None = None
    for raw in (notice.get("summary_text") or "").splitlines():
        line = raw.strip().lstrip("\u200b").strip()
        heading = EXPLICIT_HEADING.match(line)
        if line.startswith("☞"):
            current = [line[1:].strip()]
            marked.append(current)
        elif heading:
            current = [line[heading.end():]]
            explicit[heading[1]] = current
        elif line.startswith(("□", "○")):
            current = None
        elif line and current is not None:
            current.append(re.sub(r"^[-•]\s+", "", line))

    if len(marked) == 2:
        target, benefits = marked
    else:
        target = explicit.get("지원대상") or explicit.get("신청자격") or []
        benefits = (explicit.get("지원내용") or []) + (explicit.get("지원규모") or [])
    target_excerpt = _excerpt(target, 260) or notice.get("target") or ""
    if not any(AMOUNT.search(line) for line in benefits):
        return target_excerpt, ""
    # 지원 방식의 문맥을 포함하고 한도와 비율이 적힌 줄은 원문 순서로 보여준다.
    amount_lines = [line for i, line in enumerate(benefits) if i == 0 or AMOUNT.search(line)]
    amount_excerpt = _excerpt(amount_lines, 310)
    return target_excerpt, amount_excerpt if AMOUNT.search(amount_excerpt) else ""


def contact_segments(text: str) -> list[tuple[str, str]]:
    """공고에 공개된 전화번호와 이메일만 링크로 연결한다."""
    segments = []
    end = 0
    for match in CONTACT.finditer(text):
        if match.start() > end:
            segments.append((text[end:match.start()], ""))
        value = match.group()
        href = f"mailto:{value}" if match["email"] else "tel:" + re.sub(r"\D", "", value)
        segments.append((value, href))
        end = match.end()
    if end < len(text):
        segments.append((text[end:], ""))
    return segments
