#!/usr/bin/env python3
"""
generate_wiki_index.py

GitHub Wiki 저장소(로컬 클론본)를 스캔해서
- _Sidebar.md (카테고리별 고정 네비게이션)
- Home.md 내 인덱스 표 (마커 구간만 갱신)
를 자동 생성하는 스크립트.

전제:
  - GitHub Wiki는 <repo>.wiki.git 이라는 별도의 git 저장소입니다.
    먼저 로컬에 클론해두고, 그 경로를 이 스크립트의 인자로 넘겨주세요.
    예) git clone https://github.com/100-hours-a-week/KTB4-6th-Cloud.wiki.git

  - 이 스크립트는 파일을 "생성/수정"만 합니다. git add/commit/push는
    수행하지 않으니, 결과를 확인한 뒤 직접 커밋해주세요.

이 스크립트는 문서 본문을 생성하거나 다른 폴더에서 복사하지 않습니다.
본문은 해당 .md 파일에 저장해야 하며, 빈 문서는 인덱스에 '본문 없음'으로 표시합니다.

사용법 (개인 Wiki 폴더 안에서):
  python3 generate_wiki_index.py                 # 로컬 인덱스 생성
  python3 generate_wiki_index.py --check         # 생성 결과 일치 검사, 쓰기 없음
  python3 generate_wiki_index.py --verify-remote # 게시 원문 비교, 쓰기/게시 없음
  python3 generate_wiki_index.py .               # 기존 경로 인자도 지원
"""

import argparse
import re
import subprocess
import sys
from pathlib import Path
from dataclasses import dataclass
from urllib.parse import quote
from urllib.request import Request, urlopen
from urllib.error import URLError

# 개인 Wiki 전용 주소. 로컬 폴더는 분류에만 사용하고 페이지 URL에는 넣지 않는다.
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
    "인프라": "INFRA",
    "트러블슈팅": "TS",
}


@dataclass
class WikiPage:
    filename: str          # 실제 파일명 (확장자 제외) = 링크 타깃
    title: str             # 화면에 보여줄 제목 (파일 내 첫 '# ' 줄에서 추출)
    category: str          # "ADR" / "TS"(트러블슈팅) / "INFRA" / "ETC"
    order_key: str = ""    # 정렬용 키 (ADR 번호, 날짜 등)
    status: str = "-"      # 트러블슈팅 상태. 파일에 명시 안 되어 있으면 "-"
    source_path: str = ""  # 게시 원문 대조에는 폴더를 포함한 실제 경로가 필요하다.
    has_content: bool = True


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


def categorize(rel_path: Path) -> tuple[str, str]:
    """
    최상위 폴더명을 기준으로 (카테고리, 정렬키) 를 반환한다.
    - ADR/ 폴더 → "ADR", 파일명의 'ADR-001' 번호로 정렬
    - 트러블슈팅/ 폴더 → "TS", 파일명의 'YYYY-MM-DD' 날짜로 정렬
    - 인프라/ 폴더 → "INFRA", 파일명으로 정렬
    - 그 외(최상위에 있거나 다른 폴더) → "ETC"
    """
    parts = rel_path.parts
    top_folder = parts[0] if len(parts) > 1 else None
    stem = rel_path.stem

    category = FOLDER_CATEGORY.get(top_folder, "ETC")

    if category == "ADR":
        # ADR-001, ADR‐001 (유니코드 하이픈 포함) 모두 매칭
        adr_match = re.search(r"ADR[-\u2010](\d+)", stem)
        order_key = adr_match.group(1).zfill(4) if adr_match else stem
        return category, order_key

    if category == "TS":
        # 날짜 패턴: 2026-09-17 또는 2026‐09‐17 (유니코드 하이픈)
        date_match = re.search(r"(\d{4})[-\u2010](\d{2})[-\u2010](\d{2})", stem)
        order_key = "".join(date_match.groups()) if date_match else stem
        return category, order_key

    return category, stem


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
        # 전에 중단하며, 기존 Home/Sidebar는 main에서 아직 쓰기 전이다.
        rel_key = rel_path.stem.replace(" ", "-")
        collision_key = rel_key.casefold()
        if collision_key in page_sources:
            raise ValueError(f"중복 Wiki 페이지명: {page_sources[collision_key]} / {rel_path}")
        page_sources[collision_key] = rel_path

        category, order_key = categorize(rel_path)
        title = extract_title(md_path, fallback=rel_path.stem.replace("-", " "))
        if not has_content:
            title += " (본문 없음)"
        status = extract_status(md_path) if category == "TS" else "-"

        pages.append(
            WikiPage(
                filename=rel_key,
                title=title,
                category=category,
                order_key=order_key,
                status=status,
                source_path=rel_path.as_posix(),
                has_content=has_content,
            )
        )

    return pages


def build_sidebar(pages: list[WikiPage]) -> str:
    adr_pages = sorted([p for p in pages if p.category == "ADR"], key=lambda p: p.order_key)
    infra_pages = sorted([p for p in pages if p.category == "INFRA"], key=lambda p: p.order_key)
    ts_pages = sorted([p for p in pages if p.category == "TS"], key=lambda p: p.order_key, reverse=True)
    etc_pages = sorted([p for p in pages if p.category == "ETC"], key=lambda p: p.order_key)

    lines = ["### 📌 Home", f"- {wiki_link('Home', 'Home')}", ""]

    if adr_pages:
        lines.append("### 📝 ADR 모음")
        lines += [f"- {wiki_link(p.title, p.filename)}" for p in adr_pages]
        lines.append("")

    if infra_pages:
        lines.append("### 🏗️ 인프라")
        lines += [f"- {wiki_link(p.title, p.filename)}" for p in infra_pages]
        lines.append("")

    if ts_pages:
        lines.append("### 🔧 트러블슈팅 기록")
        lines += [f"- {wiki_link(p.title, p.filename)}" for p in ts_pages]
        lines.append("")

    if etc_pages:
        lines.append("### 📎 기타")
        lines += [f"- {wiki_link(p.title, p.filename)}" for p in etc_pages]
        lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def _date_display(order_key: str) -> str:
    """order_key가 'YYYYMMDD' 8자리 숫자면 'YYYY-MM-DD'로, 아니면 그대로 보여준다."""
    if re.fullmatch(r"\d{8}", order_key):
        return f"{order_key[:4]}-{order_key[4:6]}-{order_key[6:]}"
    return order_key


def build_home_table(pages: list[WikiPage]) -> str:
    adr_pages = sorted([p for p in pages if p.category == "ADR"], key=lambda p: p.order_key)
    infra_pages = sorted([p for p in pages if p.category == "INFRA"], key=lambda p: p.order_key)
    ts_pages = sorted([p for p in pages if p.category == "TS"], key=lambda p: p.order_key, reverse=True)
    etc_pages = sorted([p for p in pages if p.category == "ETC"], key=lambda p: p.order_key)

    lines = []

    if adr_pages:
        lines.append("## 📝 ADR (Architecture Decision Record)\n")
        lines.append("| 번호 | 제목 |")
        lines.append("|---|---|")
        for p in adr_pages:
            # 번호 없는 ADR도 인덱스 전체 생성을 실패시키지 않는다.
            number = str(int(p.order_key)) if p.order_key.isdigit() else "-"
            lines.append(f"| {number} | {wiki_link(p.title, p.filename)} |")
        lines.append("")

    if infra_pages:
        lines.append("## 🏗️ 인프라\n")
        lines.append("| 번호 | 제목 |")
        lines.append("|---|---|")
        for i, p in enumerate(infra_pages, start=1):
            lines.append(f"| {i} | {wiki_link(p.title, p.filename)} |")
        lines.append("")

    if ts_pages:
        lines.append("## 🔧 트러블슈팅 기록\n")
        lines.append("| 번호 | 날짜 | 제목 | 상태 |")
        lines.append("|---|---|---|---|")
        for i, p in enumerate(ts_pages, start=1):
            lines.append(f"| {i} | {_date_display(p.order_key)} | {wiki_link(p.title, p.filename)} | {p.status} |")
        lines.append("")

    if etc_pages:
        lines.append("## 📎 기타\n")
        lines.append("| 번호 | 제목 |")
        lines.append("|---|---|")
        for i, p in enumerate(etc_pages, start=1):
            lines.append(f"| {i} | {wiki_link(p.title, p.filename)} |")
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
    parser = argparse.ArgumentParser(description="개인 Wiki 인덱스 생성 및 게시 상태 확인 (Git 쓰기 작업 없음)")
    parser.add_argument("wiki_dir", nargs="?", type=Path, default=Path(__file__).resolve().parent)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="인덱스 최신 여부 확인, 파일 수정 없음")
    mode.add_argument("--verify-remote", action="store_true", help="기본 브랜치·게시 Markdown 원문 비교, 파일 수정 없음")
    args = parser.parse_args()
    wiki_dir = args.wiki_dir.resolve()
    if not wiki_dir.is_dir():
        print(f"[오류] 디렉터리를 찾을 수 없습니다: {wiki_dir}")
        sys.exit(1)

    # 이 스크립트는 개인 Wiki 전용이다. 팀 Wiki 등 다른 경로의 공용
    # Home/Sidebar를 인자로 받아 덮어쓰는 사고를 막는다.
    if wiki_dir != Path(__file__).resolve().parent:
        print("[오류] 이 스크립트가 위치한 개인 Wiki 경로만 갱신할 수 있습니다.")
        sys.exit(1)

    try:
        # 복사된 스크립트가 다른 저장소에서 실행되어도 팀 Wiki를 보호한다.
        remote = git_read(wiki_dir, "remote", "get-url", "origin")
        if remote not in (
            "https://github.com/100-hours-a-week/KTB4-6th-Cloud.wiki.git",
            "git@github.com:100-hours-a-week/KTB4-6th-Cloud.wiki.git",
        ):
            raise ValueError("origin이 지정된 개인 Wiki 저장소가 아닙니다. 변경하지 않습니다.")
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
    if args.check and (stale or empty):
        sys.exit(1)


if __name__ == "__main__":
    main()
