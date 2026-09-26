#!/usr/bin/env python3
"""
generate_wiki_index.py

GitHub Wiki 저장소(로컬 클론본)를 스캔해서
- _Sidebar.md (카테고리별 고정 네비게이션)
- Home.md 내 인덱스 표 (마커 구간만 갱신)
를 자동 생성하는 스크립트.

전제:
  - GitHub Wiki는 <repo>.wiki.git 이라는 별도의 git 저장소입니다.
    먼저 로컬에 클론해두고, 이 스크립트를 클론 폴더 최상위에 두고 실행하세요.
    예) git clone https://github.com/100-hours-a-week/KTB4-6th-Cloud.wiki.git

  - 이 스크립트는 파일을 "생성/수정"만 합니다. git add/commit/push는
    수행하지 않으니, 결과를 확인한 뒤 직접 커밋해주세요.

이 스크립트는 문서 본문을 생성하거나 다른 폴더에서 복사하지 않습니다.
본문은 해당 .md 파일에 저장해야 하며, 빈 문서는 인덱스에 '본문 없음'으로 표시합니다.

카테고리:
  ADR, 개인 문서, 작업 내역, 트러블슈팅, 기타로 구분합니다.
  작업 내역은 최상위 작업 내역.md 또는 작업 내역/ 하위에 작성할 수 있습니다.

번호와 정렬 (파일명 기준):
  - ADR: 파일명의 ADR 번호를 그대로 표시합니다.   예) ADR-003:-...md → 3
  - 그 외: 파일명 맨 앞의 "숫자." 접두사를 표시합니다. 예) 2. SLI-SLO-설계-문서.md → 2
  - 모든 카테고리를 표시 번호 오름차순으로 정렬합니다.
  - 번호가 없는 파일은 번호 칸을 '-'로 두고 맨 뒤(파일명순)에 배치하며 경고합니다.
  - 같은 카테고리 안에서 번호가 겹치면 경고합니다.

사용법 (Wiki 클론 폴더 안에서):
  python3 generate_wiki_index.py                 # 로컬 인덱스 생성
  python3 generate_wiki_index.py --check         # 생성 결과 일치 검사, 쓰기 없음
  python3 generate_wiki_index.py --verify-remote # 게시 원문 비교, 쓰기/게시 없음
  python3 generate_wiki_index.py .               # 기존 경로 인자도 지원
"""

import argparse
import re
import subprocess
import sys
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Optional
from urllib.error import URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

# 로컬 폴더는 분류에만 사용하고 페이지 URL에는 넣지 않는다.
WIKI_BASE_URL = "https://github.com/100-hours-a-week/KTB4-6th-Cloud/wiki"
RAW_BASE_URL = "https://raw.githubusercontent.com/wiki/100-hours-a-week/KTB4-6th-Cloud"


def wiki_link(title: str, filename: str) -> str:
    """
    페이지 파일명으로 절대 URL을 만든다. 제목 헤딩은 표시 문구에만 사용한다.

    GitHub Wiki의 실제 페이지 목록은 하위 폴더 없이 파일명으로 연결된다.
    절대 URL과 percent-encoding으로 현재 페이지 위치 및 콜론·괄호 등의
    Markdown/URL 해석에 영향을 받지 않게 한다.
    """
    encoded_target = quote(Path(filename).name.replace(" ", "-"), safe="")
    label = title.replace("\\", "\\\\").replace("[", "\\[").replace("]", "\\]").replace("|", "&#124;")
    return f"[{label}]({WIKI_BASE_URL}/{encoded_target})"


# ── 자동 생성 표를 넣을 마커 (Home.md에 미리 이 두 줄을 넣어두어야 함) ──
MARKER_START = "<!-- AUTO:START -->"
MARKER_END = "<!-- AUTO:END -->"

# Home / 사이드바 자체는 스캔 대상에서 제외
EXCLUDE_FILENAMES = {"Home.md", "_Sidebar.md", "_Footer.md"}

# 최상위 폴더명 → 카테고리. 카테고리는 파일명 패턴이 아니라 이 폴더 구조로 정한다.
FOLDER_CATEGORY = {
    "ADR": "ADR",
    "개인 문서": "PERSONAL",
    "인프라": "PERSONAL",  # 이전 폴더명도 같은 카테고리로 인식한다.
    "작업 내역": "WORK",
    "트러블슈팅": "TS",
}

# 최상위에 한 파일로 누적하는 작업 기록 파일명
WORK_LOG_STEMS = {"작업 내역", "작업-내역", "작업_내역"}

# 파일명 맨 앞의 표시 번호. "1. 제목"(로컬 생성) / "1.-제목"(웹 생성) 모두 인식한다.
# 점(.)을 필수로 요구해서 "2026-09-17-..." 같은 날짜 시작 파일명을 번호로 오인하지 않는다.
NUMBER_PREFIX_RE = re.compile(r"^(\d+)\.[\s\-]")

# ADR-001, ADR‐001 (유니코드 하이픈 포함) 모두 매칭
ADR_NUMBER_RE = re.compile(r"ADR[-‐](\d+)")

# 날짜 패턴: 2026-09-17 또는 2026‐09‐17 (유니코드 하이픈)
DATE_RE = re.compile(r"(\d{4})[-‐](\d{2})[-‐](\d{2})")


@dataclass
class WikiPage:
    filename: str               # 실제 파일명 (확장자 제외, 공백→하이픈) = 링크 타깃
    title: str                  # 화면에 보여줄 제목 (파일 내 첫 '# ' 줄에서 추출)
    category: str               # ADR / PERSONAL / WORK / TS / ETC
    number: Optional[int]       # 파일명에서 읽은 표시 번호. 없으면 None
    date: str = "-"             # 트러블슈팅 날짜 (파일명에서 추출, YYYY-MM-DD)
    status: str = "-"           # 트러블슈팅 상태. 파일에 명시 안 되어 있으면 "-"
    source_path: str = ""       # 게시 원문 대조에는 폴더를 포함한 실제 경로가 필요하다.
    has_content: bool = True

    @property
    def number_display(self) -> str:
        """표시용 번호. 번호가 없으면 임의로 매기지 않고 '-'로 둔다."""
        return str(self.number) if self.number is not None else "-"


def extract_title(md_path: Path, fallback: str) -> str:
    """
    파일 안의 첫 '# ' 헤딩을 제목으로 사용. 없으면 파일명을 fallback으로.

    코드펜스(``` ```) 안에 있는 '# 주석' 줄은 마크다운 헤딩이 아니므로
    건너뛴다. 이걸 빼먹으면 코드블록 속 파이썬/bash 주석이 헤딩으로
    오인식되어 제목이 엉뚱하게 뽑히는 사고가 난다.
    """
    try:
        text = md_path.read_text(encoding="utf-8")
    except Exception:
        return fallback

    in_code_fence = False
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("```"):
            in_code_fence = not in_code_fence
            continue
        if in_code_fence:
            continue
        if stripped.startswith("# "):
            return stripped[2:].strip()
    return fallback


def extract_status(md_path: Path) -> str:
    """
    파일 안의 '## 상태' 섹션 바로 다음에 나오는 첫 줄을 상태 값으로 사용한다.
    섹션이 없으면 "-"로 남겨서, 확인 안 된 상태를 임의로 지어내지 않는다.
    """
    try:
        text = md_path.read_text(encoding="utf-8")
    except Exception:
        return "-"

    lines = text.splitlines()
    for i, line in enumerate(lines):
        if line.strip() != "## 상태":
            continue
        for candidate in lines[i + 1:]:
            candidate = candidate.strip()
            if not candidate:
                continue
            if candidate.startswith("#"):
                break
            return candidate
        break
    return "-"


def categorize(rel_path: Path) -> str:
    """
    최상위 폴더명을 기준으로 카테고리를 반환한다.
    - ADR/ → "ADR", 트러블슈팅/ → "TS"
    - 개인 문서/(이전 인프라/) → "PERSONAL"
    - 작업 내역/ 또는 최상위 작업 내역.md → "WORK"
    - 그 외(최상위에 있거나 다른 폴더) → "ETC"
    """
    parts = rel_path.parts
    top_folder = parts[0] if len(parts) > 1 else None

    # 한 파일로 누적하는 작업 기록도 작업 내역 카테고리로 분리한다.
    if len(parts) == 1 and rel_path.stem in WORK_LOG_STEMS:
        return "WORK"
    return FOLDER_CATEGORY.get(top_folder, "ETC")


def extract_number(category: str, stem: str) -> Optional[int]:
    """
    파일명에서 표시 번호를 읽는다. 번호를 추측하거나 새로 매기지 않는다.
    - ADR은 'ADR-003'의 3을 사용한다. (ADR 식별자 = 표시 번호)
    - 나머지는 '3. 제목' 형태의 앞 숫자를 사용한다.
    """
    if category == "ADR":
        match = ADR_NUMBER_RE.search(stem)
    else:
        match = NUMBER_PREFIX_RE.match(stem)
    return int(match.group(1)) if match else None


def extract_date(stem: str) -> str:
    """파일명에 들어 있는 날짜를 YYYY-MM-DD로 표시한다. 문서 생성일과는 구분한다."""
    match = DATE_RE.search(stem)
    return "-".join(match.groups()) if match else "-"


def scan_wiki_dir(wiki_dir: Path) -> list[WikiPage]:
    pages: list[WikiPage] = []
    page_sources: dict[str, Path] = {}

    # glob("*.md") 대신 rglob("*.md")를 써서 트러블슈팅/, ADR/ 같은
    # 하위 폴더 안의 페이지까지 재귀적으로 찾는다.
    for md_path in sorted(wiki_dir.rglob("*.md")):
        rel_path = md_path.relative_to(wiki_dir)

        # 탐색용 페이지와 숨김 디렉터리는 일반 문서 인덱스에서 제외한다.
        if rel_path.name in EXCLUDE_FILENAMES or any(p.startswith('.') for p in rel_path.parts):
            continue

        # 파일명이 '_'로 시작하는 파일(예: 각 폴더의 _템플릿.md)은 깊이에 상관없이
        # 항상 제외한다. GitHub Wiki가 _Sidebar/_Footer를 다루는 것과 같은 관례.
        if rel_path.name.startswith("_"):
            continue

        # 빈 문서를 숨기지 않는다. 파일은 게시될 수 있지만 본문은 없다는 것을
        # 목록과 실행 결과에 모두 표시해 전송 실패와 구분한다.
        has_content = bool(md_path.read_text(encoding="utf-8").strip())

        # 폴더가 달라도 같은 페이지명은 같은 URL이 된다. 모호한 링크를 만들기
        # 전에 중단하며, 기존 Home/Sidebar는 아직 쓰기 전이다.
        rel_key = rel_path.stem.replace(" ", "-")
        collision_key = rel_key.casefold()
        if collision_key in page_sources:
            raise ValueError(f"중복 Wiki 페이지명: {page_sources[collision_key]} / {rel_path}")
        page_sources[collision_key] = rel_path

        category = categorize(rel_path)
        title = extract_title(md_path, fallback=rel_path.stem.replace("-", " "))
        if not has_content:
            title += " (본문 없음)"

        pages.append(
            WikiPage(
                filename=rel_key,
                title=title,
                category=category,
                number=extract_number(category, rel_path.stem),
                date=extract_date(rel_path.stem) if category == "TS" else "-",
                status=extract_status(md_path) if category == "TS" else "-",
                source_path=rel_path.as_posix(),
                has_content=has_content,
            )
        )

    return pages


def find_numbering_issues(pages: list[WikiPage]) -> list[str]:
    """
    번호 누락·중복을 찾는다. 파일명은 사람이 직접 관리하므로
    스크립트가 고치지 않고 경고만 한다. (--check 에서는 실패 처리)
    """
    issues = []
    by_number: dict[tuple[str, int], list[str]] = defaultdict(list)

    for p in pages:
        if p.number is None:
            issues.append(f"[번호 없음] {p.source_path} — 파일명 앞에 '숫자. '를 붙이면 해당 번호로 표시됩니다.")
        else:
            by_number[(p.category, p.number)].append(p.source_path)

    for (category, number), paths in sorted(by_number.items()):
        if len(paths) > 1:
            issues.append(f"[번호 중복] {CATEGORY_HEADINGS[category]} {number}번: {', '.join(paths)}")
    return issues


# Home과 Sidebar는 동일한 분류·정렬·번호를 사용한다.
CATEGORY_HEADINGS = {
    "ADR": "📝 ADR (Architecture Decision Record)",
    "PERSONAL": "📚 개인 문서",
    "WORK": "📋 작업 내역",
    "TS": "🔧 트러블슈팅 기록",
    "ETC": "📎 기타",
}


def sort_key(page: WikiPage):
    """파일명 번호 오름차순. 번호 없는 파일은 뒤로 보내고 파일명순으로 정렬한다."""
    return (page.number is None, page.number or 0, page.filename)


def grouped_pages(pages: list[WikiPage]):
    """카테고리별로 파일명 번호순 정렬한 결과를 돌려준다. 번호를 새로 매기지 않는다."""
    for category, heading in CATEGORY_HEADINGS.items():
        members = sorted((p for p in pages if p.category == category), key=sort_key)
        if members:
            yield category, heading, members


def build_sidebar(pages: list[WikiPage]) -> str:
    lines = ["### 📌 Home", f"- {wiki_link('Home', 'Home')}", ""]
    for _, heading, members in grouped_pages(pages):
        lines.append(f"### {heading}")
        for p in members:
            # Markdown 번호 목록("3. ")은 첫 번호 이후를 자동으로 1씩 증가시켜 렌더링한다.
            # 파일명 번호에 빈 번호가 있으면 화면 번호가 달라지므로,
            # 글머리 목록 + 이스케이프한 번호("3\.")로 파일명 번호를 그대로 표시한다.
            prefix = f"{p.number}\\. " if p.number is not None else ""
            lines.append(f"- {prefix}{wiki_link(p.title, p.filename)}")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def build_home_table(pages: list[WikiPage]) -> str:
    lines = []
    for category, heading, members in grouped_pages(pages):
        lines.append(f"## {heading}\n")
        if category == "TS":
            lines.extend(["| 번호 | 날짜 | 제목 | 상태 |", "|---|---|---|---|"])
        else:
            lines.extend(["| 번호 | 제목 |", "|---|---|"])
        for p in members:
            link = wiki_link(p.title, p.filename)
            if category == "TS":
                lines.append(f"| {p.number_display} | {p.date} | {link} | {p.status} |")
            else:
                lines.append(f"| {p.number_display} | {link} |")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def render_home(wiki_dir: Path, table_markdown: str) -> str:
    """쓰기 전에 마커를 검증한다. 오류 시 Sidebar만 바뀌는 부분 갱신을 막는다."""
    home_path = wiki_dir / "Home.md"

    if not home_path.exists():
        return f"# Home\n\n{MARKER_START}\n{table_markdown}\n{MARKER_END}\n"

    text = home_path.read_text(encoding="utf-8")

    if (text.count(MARKER_START) != 1 or text.count(MARKER_END) != 1
            or text.index(MARKER_START) > text.index(MARKER_END)):
        raise ValueError("Home.md에는 AUTO:START → AUTO:END 마커가 순서대로 한 쌍 있어야 합니다. 파일을 변경하지 않았습니다.")

    pattern = re.compile(
        re.escape(MARKER_START) + r".*?" + re.escape(MARKER_END),
        re.DOTALL,
    )
    new_section = f"{MARKER_START}\n{table_markdown}\n{MARKER_END}"
    # 치환 문자열의 역슬래시를 정규식 escape로 재해석하지 않는다.
    return pattern.sub(lambda _: new_section, text)


def git_read(wiki_dir: Path, *args: str) -> str:
    """상태 확인만 수행한다. add/commit/fetch/push는 호출하지 않는다."""
    result = subprocess.run(
        ["git", "-C", str(wiki_dir), *args], capture_output=True,
        text=True, timeout=30, check=True,
    )
    return result.stdout.strip()


def verify_remote(wiki_dir: Path, pages: list[WikiPage]) -> bool:
    """기본 브랜치와 게시된 Markdown 원문을 비교한다. HTTP 200만으로 성공 처리하지 않는다."""
    refs = git_read(wiki_dir, "ls-remote", "--symref", "origin", "HEAD")
    branch_match = re.search(r"^ref: refs/heads/(.+)\s+HEAD$", refs, re.M)
    commit_match = re.search(r"^([0-9a-f]{40,64})\s+HEAD$", refs, re.M)
    if not branch_match or not commit_match:
        raise ValueError("원격 Wiki 기본 브랜치를 확인할 수 없습니다.")
    branch, remote_commit = branch_match.group(1), commit_match.group(1)
    local_branch = git_read(wiki_dir, "branch", "--show-current") or "detached HEAD"
    local_commit = git_read(wiki_dir, "rev-parse", "HEAD")
    ok = True
    print(f"[게시 브랜치] 원격 {branch} ({remote_commit[:8]}) / 로컬 {local_branch} ({local_commit[:8]})")
    if local_branch != branch or local_commit != remote_commit:
        print("[주의] 로컬과 게시 기본 브랜치가 다릅니다. 다른 브랜치에 푸시해도 Wiki 화면에는 반영되지 않을 수 있습니다.")
        ok = False

    # 인덱스뿐 아니라 원본 본문도 바이트 단위로 대조한다.
    for rel_path in ["Home.md", "_Sidebar.md", *(p.source_path for p in pages)]:
        local_path = wiki_dir / rel_path
        if not local_path.exists():
            print(f"[로컬 없음] {rel_path}")
            ok = False
            continue
        request = Request(
            f"{RAW_BASE_URL}/{quote(rel_path, safe='/')}",
            headers={"Cache-Control": "no-cache", "User-Agent": "Meety-Wiki-Check"},
        )
        try:
            with urlopen(request, timeout=15) as response:
                remote = response.read()
            if remote != local_path.read_bytes():
                print(f"[게시본 다름] {rel_path} — 로컬 {local_path.stat().st_size}B / 게시본 {len(remote)}B")
                ok = False
            elif not remote.strip():
                print(f"[본문 없음] {rel_path} — 로컬·게시본 모두 비어 있음")
                ok = False
            else:
                print(f"[게시 원문 일치] {rel_path}")
        except (URLError, TimeoutError, OSError) as exc:
            print(f"[확인 실패] {rel_path}: {exc}")
            ok = False
    return ok


def main() -> None:
    parser = argparse.ArgumentParser(description="Wiki 인덱스 생성 및 게시 상태 확인 (Git 쓰기 작업 없음)")
    parser.add_argument("wiki_dir", nargs="?", type=Path, default=Path(__file__).resolve().parent)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="인덱스 최신 여부 확인, 파일 수정 없음")
    mode.add_argument("--verify-remote", action="store_true", help="기본 브랜치·게시 Markdown 원문 비교, 파일 수정 없음")
    args = parser.parse_args()
    wiki_dir = args.wiki_dir.resolve()
    if not wiki_dir.is_dir():
        print(f"[오류] 디렉터리를 찾을 수 없습니다: {wiki_dir}")
        sys.exit(1)

    # 스크립트가 위치한 Wiki 경로만 갱신한다.
    # 다른 경로의 Home/Sidebar를 인자로 받아 덮어쓰는 사고를 막는다.
    if wiki_dir != Path(__file__).resolve().parent:
        print("[오류] 이 스크립트가 위치한 Wiki 경로만 갱신할 수 있습니다.")
        sys.exit(1)

    try:
        # 복사된 스크립트가 다른 저장소에서 실행되어도 다른 Wiki를 보호한다.
        remote = git_read(wiki_dir, "remote", "get-url", "origin")
        if remote not in (
            "https://github.com/100-hours-a-week/KTB4-6th-Cloud.wiki.git",
            "git@github.com:100-hours-a-week/KTB4-6th-Cloud.wiki.git",
        ):
            raise ValueError("origin이 지정된 Wiki 저장소가 아닙니다. 변경하지 않습니다.")
        pages = scan_wiki_dir(wiki_dir)
        # 모든 검증·렌더링을 마친 후에만 파일을 쓴다.
        outputs = {
            "Home.md": render_home(wiki_dir, build_home_table(pages)),
            "_Sidebar.md": build_sidebar(pages),
        }
        branch = git_read(wiki_dir, "branch", "--show-current") or "detached HEAD"
        print(f"[로컬 브랜치] {branch} — 원격 기본 브랜치는 --verify-remote로 확인")
        if args.verify_remote:
            current = all((wiki_dir / name).exists() and (wiki_dir / name).read_text(encoding='utf-8') == body for name, body in outputs.items())
            if not current:
                print("[인덱스 오래됨] 먼저 옵션 없이 실행해 Home/Sidebar를 갱신하세요.")
            verified = verify_remote(wiki_dir, pages)
            print("[검사 완료] Git 쓰기·게시 작업은 수행하지 않았습니다.")
            sys.exit(0 if current and verified else 1)
    except (ValueError, OSError, subprocess.SubprocessError) as exc:
        print(f"[오류] {exc}")
        sys.exit(1)
    if not pages:
        print("[경고] 스캔된 .md 페이지가 없습니다. 경로를 확인해주세요.")
        sys.exit(1)

    stale = False
    for name, body in outputs.items():
        path = wiki_dir / name
        same = path.exists() and path.read_text(encoding="utf-8") == body
        if args.check:
            print(f"[{'최신' if same else '갱신 필요'}] {name}")
            stale |= not same
        elif not same:
            path.write_text(body, encoding="utf-8")
            print(f"[로컬 갱신] {name}")
        else:
            print(f"[변경 없음] {name}")

    # 번호 누락·중복은 파일명을 직접 고쳐야 하므로 목록으로 알려준다.
    numbering_issues = find_numbering_issues(pages)
    if numbering_issues:
        print("\n[안내] 파일명 번호를 확인해주세요:")
        for issue in numbering_issues:
            print(f"  - {issue}")

    empty = [p for p in pages if not p.has_content]
    for page in empty:
        print(f"[본문 없음] {page.source_path} — 파일에 내용을 저장해야 합니다. 스크립트는 본문을 작성하지 않습니다.")

    # 상태가 확인되지 않은 트러블슈팅 항목은 목록으로 알려줌
    unresolved = [p for p in pages if p.category == "TS" and p.status == "-"]
    if unresolved:
        print("\n[안내] 상태가 확인되지 않은 트러블슈팅 항목 (직접 채워주세요):")
        for p in unresolved:
            print(f"  - {p.title}  →  파일에 '## 상태' 섹션을 추가하고 그 아래 한 줄로 상태값을 적어주세요")

    print(f"\n[로컬 인덱스] {len(pages)}개 문서, 본문 없음 {len(empty)}개. 원격 게시 완료를 의미하지 않습니다.")
    print("문서 본문과 Home.md/_Sidebar.md를 함께 검토하고 커밋·푸시는 직접 진행하세요.")
    print("푸시 후 python3 generate_wiki_index.py --verify-remote로 실제 게시 상태를 확인하세요.")
    if args.check and (stale or empty or numbering_issues):
        sys.exit(1)


if __name__ == "__main__":
    main()