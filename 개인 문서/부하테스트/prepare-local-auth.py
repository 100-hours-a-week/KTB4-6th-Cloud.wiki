"""테스트 계정으로 로그인해 k6가 읽을 인증 fixture를 만든다.

이 준비 작업은 k6의 측정 구간 밖에서 실행한다. 입력에는 계정 비밀번호가 있고,
출력에는 access token이 있으므로 두 파일 모두 공유하거나 커밋하지 않는다.
"""

import argparse
import json
import os
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen


def request_auth(base_url: str, path: str, login_id: str, password: str) -> tuple[int, dict]:
    # 로컬 인증 API에 JSON으로 계정을 보내고 (HTTP 상태, 응답 JSON)을 돌려준다.
    # BFF를 거치지 않고 BE 응답 Body에서 Meety access token을 읽는다.
    body = json.dumps({"loginId": login_id, "password": password}).encode("utf-8")
    request = Request(
        f"{base_url}{path}",
        data=body,
        headers={"Content-Type": "application/json", "Accept": "application/json"},
        method="POST",
    )
    try:
        with urlopen(request, timeout=15) as response:
            return response.status, json.load(response)
    except HTTPError as error:
        # urllib는 4xx/5xx를 예외로 던진다. 401은 선택적 회원가입의 판단 근거라
        # 일반 응답처럼 상태와 본문을 반환하고, 네트워크 실패만 별도로 중단한다.
        try:
            return error.code, json.load(error)
        except (ValueError, OSError):
            return error.code, {}
    except URLError as error:
        raise RuntimeError(f"인증 API에 연결할 수 없습니다: {error.reason}") from error


def token_from_response(status: int, body: dict, expected_status: int) -> tuple[str, int]:
    # 로그인(200)과 가입(201)은 모두 data.accessToken과 만료 초를 반환해야 한다.
    # HTTP 상태만 맞고 토큰이 빠진 응답을 정상 fixture로 저장하지 않는다.
    data = body.get("data") if isinstance(body, dict) else None
    if status != expected_status or not isinstance(data, dict):
        raise RuntimeError(f"인증 응답이 예상과 다릅니다: HTTP {status}")
    token = data.get("accessToken")
    expires_in = data.get("accessTokenExpiresIn")
    if (not isinstance(token, str) or not token or not isinstance(expires_in, int)
            or isinstance(expires_in, bool) or expires_in <= 0):
        raise RuntimeError("인증 응답에 accessToken 또는 accessTokenExpiresIn이 없습니다")
    return token, expires_in


def has_placeholder(value: object) -> bool:
    # 예시값이 남은 입력으로 실제 서버에 계정을 생성하지 않도록 사전에 검사한다.
    if isinstance(value, str):
        return "REPLACE_" in value
    if isinstance(value, dict):
        return any(has_placeholder(item) for item in value.values())
    if isinstance(value, list):
        return any(has_placeholder(item) for item in value)
    return False


def main() -> None:
    # 보통 입력은 계정 정보가 있는 fixtures.credentials.local.json,
    # 출력은 k6가 읽는 fixtures.local.json으로 지정한다. 두 경로는 필수 인자다.
    parser = argparse.ArgumentParser(description="Meety 로컬 계정으로 k6 인증 fixture 준비")
    parser.add_argument("--base-url", required=True)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--signup-missing", action="store_true", help="로그인 401 계정을 실제 서버에 생성")
    parser.add_argument("--delay-ms", type=int, default=100)
    args = parser.parse_args()

    # 비밀번호를 전송하므로 원격 HTTP 주소는 허용하지 않는다.
    base_url = args.base_url.rstrip("/")
    parsed_url = urlparse(base_url)
    if not parsed_url.hostname:
        parser.error("base-url에 호스트가 필요합니다")
    if parsed_url.scheme != "https" and not (
        parsed_url.scheme == "http" and parsed_url.hostname in {"localhost", "127.0.0.1"}
    ):
        parser.error("원격 서버에는 HTTPS URL만 사용할 수 있습니다")
    if parsed_url.path or parsed_url.query or parsed_url.fragment or parsed_url.username:
        parser.error("base-url에는 호스트와 포트만 넣어야 합니다")
    if args.delay_ms < 0:
        parser.error("delay-ms는 0 이상이어야 합니다")
    if args.input.resolve() == args.output.resolve():
        parser.error("입력과 출력 파일은 달라야 합니다")

    # 예시값이 남아 있으면 서버에 요청하기 전에 중단한다.
    source = json.loads(args.input.read_text(encoding="utf-8"))
    if not isinstance(source, dict):
        parser.error("fixture 최상위 값은 시나리오별 배열을 가진 JSON 객체여야 합니다")
    if has_placeholder(source):
        parser.error("입력 fixture에 REPLACE_ 예시값이 남아 있습니다")

    # 입력 JSON은 create/join/ws/sse 등 시나리오별 배열이다.
    # 같은 loginId가 여러 배열에 등장해도 한 번만 인증하고 토큰을 재사용한다.
    issued: dict[str, tuple[str, str, int]] = {}
    result: dict[str, list[dict]] = {}
    earliest_expiry = None
    for scenario, rows in source.items():
        if not isinstance(rows, list):
            parser.error(f"{scenario} 값은 배열이어야 합니다")
        result[scenario] = []
        for index, row in enumerate(rows, start=1):
            if not isinstance(row, dict):
                parser.error(f"{scenario}의 {index}번 항목은 객체여야 합니다")
            login_id, password = row.get("loginId"), row.get("password")
            if not isinstance(login_id, str) or not login_id or not isinstance(password, str) or not password:
                parser.error(f"{scenario}의 {index}번 항목에 loginId와 password가 필요합니다")
            if login_id.startswith("REPLACE_") or password.startswith("REPLACE_"):
                parser.error(f"{scenario}의 {index}번 항목에 예시 계정값이 남아 있습니다")
            if login_id in issued and issued[login_id][0] != password:
                parser.error(f"같은 loginId에 다른 비밀번호가 지정됐습니다: {scenario} {index}번")
            if login_id not in issued:
                # 기본 동작은 로그인만 한다. 401 뒤 회원가입은 명시적 옵션이 있을 때만 한다.
                status, body = request_auth(base_url, "/api/v1/auth/local/login", login_id, password)
                if status == 401 and args.signup_missing:
                    status, body = request_auth(base_url, "/api/v1/auth/local/signup", login_id, password)
                    token, expires_in = token_from_response(status, body, 201)
                else:
                    token, expires_in = token_from_response(status, body, 200)
                issued[login_id] = (password, token, time.time() + expires_in)
                if args.delay_ms:
                    # 인증 준비 요청이 한꺼번에 몰려 측정 대상의 부하로 섞이지 않게 한다.
                    time.sleep(args.delay_ms / 1000)

            _, token, expires_at = issued[login_id]
            earliest_expiry = min(earliest_expiry, expires_at) if earliest_expiry else expires_at
            # 시나리오의 팀·회의·세션 정보는 보존하되 비밀번호와 기존 토큰은 제거한다.
            # 그 자리에 방금 발급받은 access token을 넣어 k6가 바로 사용할 수 있게 한다.
            result[scenario].append({
                **{key: value for key, value in row.items() if key not in {"loginId", "password", "accessToken"}},
                "accessToken": token,
            })

    # 임시 파일에 완전한 JSON을 쓴 뒤 원자적으로 교체해 중간에 잘린 출력을 막는다.
    # 0600은 현재 사용자에게만 읽기·쓰기 권한을 주는 POSIX 파일 권한이다.
    args.output.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=args.output.parent,
            prefix=f".{args.output.name}.", suffix=".tmp", delete=False,
        ) as temporary:
            temporary_path = Path(temporary.name)
            json.dump(result, temporary, ensure_ascii=False, indent=2)
            temporary.write("\n")
        os.chmod(temporary_path, 0o600)
        os.replace(temporary_path, args.output)
    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink()

    # 가장 먼저 만료되는 토큰을 알려 시험 시작 전에 갱신 필요 여부를 판단하게 한다.
    expires_at_text = datetime.fromtimestamp(earliest_expiry, timezone.utc).isoformat() if earliest_expiry else "없음"
    print(f"인증 fixture {sum(map(len, result.values()))}건 저장. 가장 이른 토큰 만료(UTC): {expires_at_text}")


if __name__ == "__main__":
    # import할 때는 실행하지 않고 CLI에서 직접 호출했을 때만 인증 요청을 보낸다.
    main()
