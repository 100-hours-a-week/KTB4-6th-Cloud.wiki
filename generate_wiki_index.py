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

사용법:
  python generate_wiki_index.py <위키_클론_경로>

예시:
  python generate_wiki_index.py ./KTB4-6th-Cloud.wiki
"""

import re
import sys
from pathlib import Path
from dataclasses import dataclass
from urllib.parse import quote

# 개인 Wiki 전용 주소. 로컬 폴더는 분류에만 사용하고 페이지 URL에는 넣지 않는다.
WIKI_BASE_URL = "https://github.com/100-hours-a-week/KTB4-6th-Cloud/wiki"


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

        # Home.md, _Sidebar.md, _Footer.md는 "최상위"에 있을 때만 제외한다.
        # (하위 폴더에 우연히 같은 이름의 파일이 있어도 그건 일반 페이지로 취급한다)
        if rel_path.parent == Path(".") and rel_path.name in EXCLUDE_FILENAMES:
            continue

        # 파일명이 '_'로 시작하는 파일(예: 각 폴더의 _템플릿.md)은 깊이에 상관없이
        # 항상 제외한다. GitHub Wiki가 _Sidebar/_Footer를 다루는 것과 같은 관례.
        if rel_path.name.startswith("_"):
            continue

        # 빈 작업 초안은 아직 페이지 내용이 없으므로 인덱스에 올리지 않는다.
        if not md_path.read_text(encoding="utf-8").strip():
            print(f"[안내] 빈 문서 제외: {rel_path}")
            continue

        # 폴더가 달라도 같은 페이지명은 같은 URL이 된다. 모호한 링크를 만들기
        # 전에 중단하며, 기존 Home/Sidebar는 main에서 아직 쓰기 전이다.
        rel_key = rel_path.stem.replace(" ", "-")
        collision_key = rel_key.casefold()
        if collision_key in page_sources:
            raise ValueError(f"중복 Wiki 페이지명: {page_sources[collision_key]} / {rel_path}")
        page_sources[collision_key] = rel_path

        category, order_key = categorize(rel_path)
        title = extract_title(md_path, fallback=rel_path.stem.replace("-", " "))
        status = extract_status(md_path) if category == "TS" else "-"

        pages.append(
            WikiPage(
                filename=rel_key,
                title=title,
                category=category,
                order_key=order_key,
                status=status,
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


def update_home_file(wiki_dir: Path, table_markdown: str) -> None:
    home_path = wiki_dir / "Home.md"

    if not home_path.exists():
        print(f"[경고] {home_path} 가 없습니다. 새로 만듭니다.")
        home_path.write_text(
            f"# Home\n\n{MARKER_START}\n{table_markdown}\n{MARKER_END}\n",
            encoding="utf-8",
        )
        return

    text = home_path.read_text(encoding="utf-8")

    if MARKER_START not in text or MARKER_END not in text:
        print(
            f"[경고] Home.md에 {MARKER_START} / {MARKER_END} 마커가 없어서 "
            "자동 교체를 건너뜁니다. 아래 표를 원하는 위치에 직접 붙여넣어 주세요.\n"
        )
        print(table_markdown)
        return

    pattern = re.compile(
        re.escape(MARKER_START) + r".*?" + re.escape(MARKER_END),
        re.DOTALL,
    )
    new_section = f"{MARKER_START}\n{table_markdown}\n{MARKER_END}"
    updated_text = pattern.sub(new_section, text)

    home_path.write_text(updated_text, encoding="utf-8")
    print(f"[완료] {home_path} 갱신됨")


def main() -> None:
    if len(sys.argv) != 2:
        print("사용법: python generate_wiki_index.py <위키_클론_경로>")
        sys.exit(1)

    wiki_dir = Path(sys.argv[1]).resolve()
    if not wiki_dir.is_dir():
        print(f"[오류] 디렉터리를 찾을 수 없습니다: {wiki_dir}")
        sys.exit(1)

    # 이 스크립트는 개인 Wiki 전용이다. 팀 Wiki 등 다른 경로의 공용
    # Home/Sidebar를 인자로 받아 덮어쓰는 사고를 막는다.
    if wiki_dir != Path(__file__).resolve().parent:
        print("[오류] 이 스크립트가 위치한 개인 Wiki 경로만 갱신할 수 있습니다.")
        sys.exit(1)

    try:
        pages = scan_wiki_dir(wiki_dir)
    except ValueError as exc:
        print(f"[오류] {exc}")
        sys.exit(1)
    if not pages:
        print("[경고] 스캔된 .md 페이지가 없습니다. 경로를 확인해주세요.")
        sys.exit(1)

    sidebar_md = build_sidebar(pages)
    (wiki_dir / "_Sidebar.md").write_text(sidebar_md, encoding="utf-8")
    print(f"[완료] {wiki_dir / '_Sidebar.md'} 생성/갱신됨")

    home_table_md = build_home_table(pages)
    update_home_file(wiki_dir, home_table_md)

    # 상태가 확인되지 않은 트러블슈팅 항목은 목록으로 알려줌
    unresolved = [p for p in pages if p.category == "TS" and p.status == "-"]
    if unresolved:
        print("\n[안내] 상태가 확인되지 않은 트러블슈팅 항목 (직접 채워주세요):")
        for p in unresolved:
            print(f"  - {p.title}  →  파일에 '## 상태' 섹션을 추가하고 그 아래 한 줄로 상태값을 적어주세요")

    print("\n변경 사항을 확인한 뒤 git add/commit/push는 직접 진행해주세요.")


if __name__ == "__main__":
    main()
