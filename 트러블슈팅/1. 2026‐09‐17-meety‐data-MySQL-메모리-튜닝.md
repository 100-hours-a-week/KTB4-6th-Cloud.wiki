# 2026-09-17 meety-data MySQL 메모리 튜닝

## 상태

해결

## 🐞 배경

- `meety-data` 호스트는 물리 메모리 908Mi의 저사양 인스턴스로, `mysql:8.4`와 `redis:7-alpine`을 함께 운영 중
- mysql이 기본 설정 그대로 실행되며 메모리 사용량이 커서, 스왑(1GB)이 상시 사용되는 상태였음

## ✅ 적용한 설정

`docker-compose.yml`의 `db` 서비스에 실행 옵션 추가:

```yaml
db:
  image: mysql:8.4
  command:
    - --innodb-buffer-pool-size=48M     # 기본 128M → 축소
    - --performance-schema=OFF          # 진단용 내부 테이블 비활성화
    - --max-connections=20              # 기본 151 → 축소
  # ... 기존 environment, volumes, networks 그대로 ...
```

## 적용 방법

재초기화 없이 컨테이너만 재생성 (환경변수는 이미 볼륨에 반영돼 있어 다시 안 읽히고, 실행 옵션만 새로 적용됨):

```bash
docker compose up -d --force-recreate db
```

적용 확인:

```bash
docker exec -it mysql mysql -u root -p -e "SHOW VARIABLES LIKE 'innodb_buffer_pool_size';"
docker exec -it mysql mysql -u root -p -e "SHOW VARIABLES LIKE 'performance_schema';"
```

## 📊 전후 비교

| 항목 | 적용 전 | 적용 후 | 변화 |
| --- | --- | --- | --- |
| mysql 프로세스 메모리 사용량 | 360.5MiB | 202.7MiB | **-158MiB (-44%)** |
| Swap 사용량 | 244MB | 63MB | **-181MB** |
| 호스트 available 메모리 | 298MB (약 33%) | 357MB (약 39%) | **+59MB** |

```bash
# 적용 전
docker stats mysql --no-stream
mysql   360.5MiB / 908.7MiB   39.68%

# 적용 후
docker stats mysql --no-stream
mysql   202.7MiB / 908.7MiB   22.30%
```

```bash
# 적용 전
free -m
Swap:           1023          244         779

# 적용 후 (재시작 후 시간 경과 뒤 재확인)
free -m
Swap:           1023           63         960
```

## 결론

버퍼풀 축소와 performance_schema 비활성화만으로 mysql 메모리 사용량을 절반 가까이 줄였고, 그 결과 스왑 의존도도 크게 낮아짐. 908Mi급 저사양 인스턴스에서 mysql 기본 설정을 그대로 쓰는 것이 메모리 압박의 주된 원인이었음을 확인.

**트레이드오프**: `innodb_buffer_pool_size` 축소는 데이터/인덱스가 커지면 캐시 미스가 늘어날 수 있고, `performance_schema=OFF`는 이후 쿼리 성능 분석이 필요할 때 재활성화해야 함. 현재는 데이터 규모가 작은 개발 단계라 문제되지 않음.
