# 2026-09-17 Backend 헬스체크 - DB 연결 트러블슈팅 기록

## 상태

해결

## 1. 개요

- **대상**: `app-v1-meety` 호스트의 `meety-backend-1` 컨테이너 (Spring Boot, 이미지 `devkyulim/meety-be:test`)
- **최초 증상**: `docker ps` 상 STATUS가 `Up (unhealthy)`
- 이 문서는 이 증상을 진단하고 조치한 과정을 시간 순으로 정리한 기록이다. 메모리 최적화, `meety-ai-server-1`의 별개 크래시 이슈는 이 문서 범위에서 제외한다 (4장 참고).

**핵심 결론 먼저 요약**: 원인은 **두 가지가 겹쳐 있었다.**

1. 헬스체크 명령(`curl`)이 이미지 안에 없어서 생기는 **오탐(false positive) unhealthy**
2. 앱 기동 시점에 DB가 아직 준비되지 않아 발생한 **실제 크래시 이력** (지금은 재시작으로 우연히 복구된 상태)

---

## 2. 타임라인

### 2-1. 증상 발견

```bash
docker ps
```

결과 (발췌):

```
1309744083a8   devkyulim/meety-be:test   ...   Up 3 hours (unhealthy)   ...   meety-backend-1
```

→ backend 컨테이너의 헬스체크가 계속 실패 중임을 확인.

### 2-2. 가설 확인 — 로컬에서는 정상 응답

로컬 환경에서 동일 앱의 `/actuator/health`를 호출했을 때:

```json
{"groups":["liveness","readiness"],"status":"UP"}
```

→ 로컬 기준으로는 앱 코드 자체 문제는 아닐 가능성이 큼을 시사 (단, 로컬이 프로덕션 DB를 보고 있었는지는 별도 확인 필요했던 부분).

### 2-3. unhealthy의 진짜 원인 진단

```bash
docker inspect --format='{{json .State.Health}}' meety-backend-1 | python3 -m json.tool
```

결과 (발췌):

```json
{
    "Status": "unhealthy",
    "FailingStreak": 2819,
    "Log": [
        {
            "Output": "OCI runtime exec failed: exec failed: unable to start container process: exec: \"curl\": executable file not found in $PATH"
        }
    ]
}
```

→ **원인 1 확정**: healthcheck가 `curl`로 `/actuator/health`를 호출하는데, `devkyulim/meety-be:test` 이미지 안에 curl이 설치돼 있지 않음. **앱이 죽은 게 아니라 헬스체크 명령 실행 자체가 실패**하는 것.

### 2-4. 실제 프로덕션 환경에서 DB 연결까지 정상인지 재확인

같은 도커 네트워크의 nginx 컨테이너를 경유해 backend 내부 통신으로 직접 확인:

```bash
docker exec meety-nginx-1 wget -qO- http://backend:8080/actuator/health
```

결과:

```json
{"groups":["liveness","readiness"],"status":"UP"}
```

→ 이 시점 기준으로는 backend가 DB 포함 실제로 정상 작동 중임을 확인.

### 2-5. 그런데 과거 크래시 로그 발견

backend 컨테이너 로그(2026-09-16T23:20:29Z)에서 다음 스택트레이스 확인:

```
org.hibernate.exception.JDBCConnectionException: Unable to obtain isolated JDBC connection
[Communications link failure ...]
Caused by: java.net.ConnectException: Connection refused (connect failed)
```

```
Unable to determine Dialect without JDBC metadata
(please set 'jakarta.persistence.jdbc.url' ... or 'hibernate.dialect' ...)
```

→ **원인 2 확정 (과거 발생 이력)**:

1. 앱 기동 시점에 DB(`meety-data` 호스트)가 아직 응답 불가 상태였음
2. Hibernate가 DB 버전(dialect) 자동판별을 위해 프로브 커넥션을 시도하다 `Connection refused`
3. dialect를 못 정하니 `EntityManagerFactory` 빈 생성 실패
4. 스프링 컨텍스트 초기화 실패 → **앱 자체가 종료됨**
5. `restart: unless-stopped` 덕분에 이후 재시작 시도 중 DB가 복구된 타이밍에 성공 → 지금 떠 있는 상태로 추정

이 리스크는 애초에 `docker-compose.yml`에 직접 남겨둔 주석에서 이미 예견했던 부분이다:

> `# db·redis가 별도 호스트라 depends_on + healthy 조건으로 순서 보장 불가 → BE 애플리케이션에 DB·Redis 연결 재시도(backoff) 로직 필요`
> 

### 2-6. 원인 2 대응 — 부팅 시 DB 미준비 상태에도 앱이 죽지 않도록 설정 추가

`docker-compose.yml`의 backend `environment`에 추가:

```yaml
environment:
  # 부팅 시 커넥션 풀이 DB 연결을 강제로 검증하지 않도록 함 (DB가 잠깐 죽어있어도 앱은 기동됨)
  SPRING_DATASOURCE_HIKARI_INITIALIZATION_FAIL_TIMEOUT: "-1"
  # dialect를 명시해서 부팅 시 DB 프로브 커넥션(원인 2의 발단) 자체를 생략
  SPRING_JPA_DATABASE_PLATFORM: "org.hibernate.dialect.MySQLDialect"
```

재배포 후:

```bash
docker ps
```

결과:

```
b39056c1282f   devkyulim/meety-be:test   ...   Up 31 seconds (health: starting)   ...   meety-backend-1
```

→ 컨테이너 재생성 확인됨.

**⚠️ 미검증 상태**: 이 조치가 실제로 원인 2(dialect 크래시)를 막았는지는 아직 로그로 재확인하지 않음. `docker logs meety-backend-1 --since 5m | grep -i dialect` 같은 명령으로 재확인 필요 (4장 체크리스트 참고).

### 2-7. 원인 1(curl 부재) 해결 시도 — 1차: wget으로 대체 → 실패

컨테이너 **내부**에 wget이 있는지 확인:

```bash
$ docker exec meety-backend-1 which wget
(출력 없음 → 이미지 안에 wget 없음)
$ docker exec meety-backend-1 which bash
/usr/bin/bash
```

→ wget도 이미지 안에 없고, bash는 있음을 확인.

healthcheck를 wget 방식으로 바꿔 재배포했던 결과:

```bash
docker inspect --format='{{json .State.Health}}' meety-backend-1 | python3 -m json.tool
```

```json
"Output": "OCI runtime exec failed: exec failed: unable to start container process: exec: \"wget\": executable file not found in $PATH"
```

→ **1차 시도 실패.** curl 때와 동일한 종류의 문제가 wget에서도 재발.

> 참고: 이 과정에서 `which wget`을 호스트(EC2)에서 실행해 `/usr/bin/wget`이 나온 적이 있었는데, 이는 **호스트 파일시스템 결과**이지 컨테이너 내부 결과가 아니라 혼동이 있었음. `docker exec`로 컨테이너 안에서 다시 확인해 진짜 결과(없음)를 확정함.
> 

### 2-8. 원인 1 해결 시도 — 2차: bash 내장 기능으로 대체 (제안 완료, 실행/확인 전)

bash는 이미지 안에 있으므로, 별도 바이너리 설치 없이 **8080 포트가 열려있는지만** 확인하는 방식으로 전환 제안:

```yaml
healthcheck:
  # curl/wget 대신 bash 내장 /dev/tcp 소켓 기능 사용 — 별도 설치 불필요
  # 단, "포트가 열렸는가"만 확인하고 /actuator/health의 응답 내용(DB 상태 등)까지는 검증하지 않음
  test: ["CMD-SHELL", "bash -c '</dev/tcp/127.0.0.1/8080' || exit 1"]
  interval: 15s
  timeout: 5s
  retries: 3
  start_period: 40s
```

적용 예정 명령:

```bash
docker compose up -d --force-recreate backend
```

→ **이 문서 작성 시점 기준, 아직 실행 및 결과 확인 전.** 다음 단계.

---

## 3. 현재 상태 요약

| 항목 | 상태 |
| --- | --- |
| 원인 1 — curl 부재로 인한 unhealthy 오탐 | 원인 확정 / 1차 시도(wget) 실패 / 2차 방안(bash) 제안 완료·**적용 전** |
| 원인 2 — 부팅 시 DB 미준비로 인한 과거 실제 크래시 | 원인 확정 / 대응 설정 적용 완료 / 효과 **검증 전** |
| backend가 지금 실제로 정상 응답하는지 | 2-4 시점엔 정상이었으나, 이후 컨테이너가 여러 번 재생성돼 최신 상태 **재확인 필요** |

## 4. 다음에 할 일 (체크리스트)

- [ ]  `docker compose up -d --force-recreate backend` 실행 (bash 기반 healthcheck 적용)
- [ ]  40초 이상 대기 후 `docker ps`로 `(healthy)` 전환 확인
- [ ]  `docker logs meety-backend-1 --since 5m | grep -i "dialect\|Communications link failure"` 로 원인 2 대응 효과 재확인 (아무 출력 없어야 정상)
- [ ]  여유 될 때 Dockerfile에 curl 설치 후 재빌드·재푸시 → healthcheck를 실제 `/actuator/health` 응답까지 검증하는 curl 방식으로 원복 (현재 bash 방식은 포트 오픈 여부만 확인, DB 등 내부 상태 이상은 못 잡음)

---

## 5. 이 문서 범위 밖의 별개 이슈 (참고용)

- **`meety-ai-server-1`**: `Could not import module "main"` 에러로 계속 재시작 중. DB/healthcheck와 무관한 별개 문제이며 원인 미확인 (이미지 내부 파일 구조 확인 필요: `docker run --rm devkyulim/meety-ai:test sh -c "pwd && ls -la"`)
- **`meety-data` 호스트 메모리**: 스왑 1GB 추가로 안정화됨. mysql `innodb_buffer_pool_size` 등 파라미터 튜닝은 제안만 되었고 적용 여부 미확인
