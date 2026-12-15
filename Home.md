# Home

KTB4-6th-Cloud 프로젝트의 설계 결정(ADR), 인프라, 트러블슈팅 기록을 관리하는 위키입니다.

<!-- AUTO:START -->
## 📝 ADR (Architecture Decision Record)

| 번호 | 제목 |
|---|---|
| 1 | [ADR-001: CSP 선정](https://github.com/100-hours-a-week/KTB4-6th-Cloud/wiki/ADR-001%3A-CSP-%EC%84%A0%EC%A0%95) |
| 2 | [ADR-002: 이미지 빌드·저장·Tag 전략](https://github.com/100-hours-a-week/KTB4-6th-Cloud/wiki/ADR%E2%80%90002%3A-%EC%9D%B4%EB%AF%B8%EC%A7%80-%EB%B9%8C%EB%93%9C%C2%B7%EC%A0%80%EC%9E%A5%C2%B7Tag-%EC%A0%84%EB%9E%B5) |
| 3 | [ADR-003: BE-AI 서버 통신 방식에 따른 서버 구성](https://github.com/100-hours-a-week/KTB4-6th-Cloud/wiki/ADR%E2%80%90003%3A-BE%E2%80%90AI-%EC%84%9C%EB%B2%84-%ED%86%B5%EC%8B%A0-%EB%B0%A9%EC%8B%9D%EC%97%90-%EB%94%B0%EB%A5%B8-%EC%84%9C%EB%B2%84-%EA%B5%AC%EC%84%B1) |
| 4 | [ADR-004: DB 관리 방법](https://github.com/100-hours-a-week/KTB4-6th-Cloud/wiki/ADR%E2%80%90004%3A-DB-%EA%B4%80%EB%A6%AC-%EB%B0%A9%EB%B2%95) |
| 5 | [ADR-005: Nginx 배포 방식](https://github.com/100-hours-a-week/KTB4-6th-Cloud/wiki/ADR%E2%80%90005%3A-Nginx-%EB%B0%B0%ED%8F%AC-%EB%B0%A9%EC%8B%9D) |
| 6 | [ADR-006: Redis 도입 여부](https://github.com/100-hours-a-week/KTB4-6th-Cloud/wiki/ADR%E2%80%90006%3A-Redis-%EB%8F%84%EC%9E%85-%EC%97%AC%EB%B6%80) |
| 7 | [ADR-007: CI 도구 선정](https://github.com/100-hours-a-week/KTB4-6th-Cloud/wiki/ADR%E2%80%90007%3A-CI-%EB%8F%84%EA%B5%AC-%EC%84%A0%EC%A0%95) |
| 8 | [ADR-008: Nginx 배포 방식 (이미지 관리 전략)](https://github.com/100-hours-a-week/KTB4-6th-Cloud/wiki/ADR%E2%80%90008%3A-Nginx-%EB%B0%B0%ED%8F%AC-%EB%B0%A9%EC%8B%9D-%28%EC%9D%B4%EB%AF%B8%EC%A7%80-%EA%B4%80%EB%A6%AC-%EC%A0%84%EB%9E%B5%29) |
| 9 | [ADR-009: IaC 도구 선정](https://github.com/100-hours-a-week/KTB4-6th-Cloud/wiki/ADR%E2%80%90009%3A-IaC-%EB%8F%84%EA%B5%AC-%EC%84%A0%EC%A0%95) |
| 10 | [ADR-010: V2 리전 선정](https://github.com/100-hours-a-week/KTB4-6th-Cloud/wiki/ADR%E2%80%90010%3A-V2-%EB%A6%AC%EC%A0%84-%EC%84%A0%EC%A0%95) |
| 11 | [ADR-011: 실시간 회의를 유지하는 DB 이전 방식 선정](https://github.com/100-hours-a-week/KTB4-6th-Cloud/wiki/ADR-011%3A-db-migration-routing-and-replication) |
| 12 | [ADR-012: 5단계 운영 플랫폼 선정](https://github.com/100-hours-a-week/KTB4-6th-Cloud/wiki/ADR%E2%80%90012%3A-5%EB%8B%A8%EA%B3%84-%EC%9A%B4%EC%98%81-%ED%94%8C%EB%9E%AB%ED%8F%BC-%EC%84%A0%EC%A0%95) |
| 13 | [ADR-013: 5단계 EKS 노드의 외부 통신 경로](https://github.com/100-hours-a-week/KTB4-6th-Cloud/wiki/ADR%E2%80%90013%3A-5%EB%8B%A8%EA%B3%84-EKS-%EB%85%B8%EB%93%9C%EC%9D%98-%EC%99%B8%EB%B6%80-%ED%86%B5%EC%8B%A0-%EA%B2%BD%EB%A1%9C) |
| 14 | [ADR-014: 5단계 EKS 클러스터 API 엔드포인트 접근 방식](https://github.com/100-hours-a-week/KTB4-6th-Cloud/wiki/ADR%E2%80%90014%3A-5%EB%8B%A8%EA%B3%84-EKS-%ED%81%B4%EB%9F%AC%EC%8A%A4%ED%84%B0-API-%EC%97%94%EB%93%9C%ED%8F%AC%EC%9D%B8%ED%8A%B8-%EC%A0%91%EA%B7%BC-%EB%B0%A9%EC%8B%9D) |
| 15 | [ADR-015: 5단계 외부 요청의 L7 처리 계층 선정](https://github.com/100-hours-a-week/KTB4-6th-Cloud/wiki/ADR%E2%80%90015%3A-5%EB%8B%A8%EA%B3%84-%EC%99%B8%EB%B6%80-%EC%9A%94%EC%B2%AD%EC%9D%98-L7-%EC%B2%98%EB%A6%AC-%EA%B3%84%EC%B8%B5-%EC%84%A0%EC%A0%95) |
| 16 | [ADR-016: 5단계 외부 요청 진입 방식](https://github.com/100-hours-a-week/KTB4-6th-Cloud/wiki/ADR%E2%80%90016%3A-5%EB%8B%A8%EA%B3%84-%EC%99%B8%EB%B6%80-%EC%9A%94%EC%B2%AD-%EC%A7%84%EC%9E%85-%EB%B0%A9%EC%8B%9D) |
| 17 | [ADR-017: 5단계 배포 경로와 GitOps 도구 선정](https://github.com/100-hours-a-week/KTB4-6th-Cloud/wiki/ADR%E2%80%90017%3A-5%EB%8B%A8%EA%B3%84-%EB%B0%B0%ED%8F%AC-%EA%B2%BD%EB%A1%9C%EC%99%80-GitOps-%EB%8F%84%EA%B5%AC-%EC%84%A0%EC%A0%95) |
| 18 | [ADR-018: 5단계 매니페스트 형식과 배포 전 검사](https://github.com/100-hours-a-week/KTB4-6th-Cloud/wiki/ADR%E2%80%90018%3A-5%EB%8B%A8%EA%B3%84-%EB%A7%A4%EB%8B%88%ED%8E%98%EC%8A%A4%ED%8A%B8-%ED%98%95%EC%8B%9D%EA%B3%BC-%EB%B0%B0%ED%8F%AC-%EC%A0%84-%EA%B2%80%EC%82%AC) |
| 19 | [ADR-019: 5단계 컨테이너 이미지 저장소 선정](https://github.com/100-hours-a-week/KTB4-6th-Cloud/wiki/ADR%E2%80%90019%3A-5%EB%8B%A8%EA%B3%84-%EC%BB%A8%ED%85%8C%EC%9D%B4%EB%84%88-%EC%9D%B4%EB%AF%B8%EC%A7%80-%EC%A0%80%EC%9E%A5%EC%86%8C-%EC%84%A0%EC%A0%95) |

## 📚 개인 문서

| 번호 | 제목 |
|---|---|
| 1 | [서버 사이징 재검토 — 로컬 메모리 실측 기록](https://github.com/100-hours-a-week/KTB4-6th-Cloud/wiki/1.-%EC%84%9C%EB%B2%84-%EC%82%AC%EC%9D%B4%EC%A7%95-%EC%9E%AC%EA%B2%80%ED%86%A0-%E2%80%94-%EB%A1%9C%EC%BB%AC-%EB%A9%94%EB%AA%A8%EB%A6%AC-%EC%8B%A4%EC%B8%A1-%EA%B8%B0%EB%A1%9D) |
| 2 | [Meety V1 SLI/SLO 설계 근거](https://github.com/100-hours-a-week/KTB4-6th-Cloud/wiki/2.-SLI-SLO-%EC%84%A4%EA%B3%84-%EA%B7%BC%EA%B1%B0) |
| 3 | [클라우드 레포 이슈와 PR 관리 규칙 정리](https://github.com/100-hours-a-week/KTB4-6th-Cloud/wiki/3.-%ED%81%B4%EB%9D%BC%EC%9A%B0%EB%93%9C-%EB%A0%88%ED%8F%AC-%EA%B4%80%EB%A6%AC-%EA%B7%9C%EC%B9%99) |
| 4 | [Meety V1 SLI/SLO](https://github.com/100-hours-a-week/KTB4-6th-Cloud/wiki/4.-SLI-SLO-%EC%B5%9C%EC%A2%85-%EB%AC%B8%EC%84%9C) |
| 5 | [Meety V1 요청별 부하테스트 시나리오 초안](https://github.com/100-hours-a-week/KTB4-6th-Cloud/wiki/5.-%EB%B6%80%ED%95%98%ED%85%8C%EC%8A%A4%ED%8A%B8-%EC%8B%9C%EB%82%98%EB%A6%AC%EC%98%A4-%EC%84%A4%EA%B3%84) |
| 6 | [Meety V1 k6 요청별 부하테스트](https://github.com/100-hours-a-week/KTB4-6th-Cloud/wiki/6.-%EB%B6%80%ED%95%98%ED%85%8C%EC%8A%A4%ED%8A%B8-%EC%BD%94%EB%93%9C-%EC%B4%88%EC%95%88) |
| 7 | [Meety 회의 E2E 테스트 시나리오](https://github.com/100-hours-a-week/KTB4-6th-Cloud/wiki/7.-E2E-%ED%85%8C%EC%8A%A4%ED%8A%B8-%EC%8B%9C%EB%82%98%EB%A6%AC%EC%98%A4) |
| 8 | [V2 작업 계획](https://github.com/100-hours-a-week/KTB4-6th-Cloud/wiki/8.-V2-%EC%9E%91%EC%97%85-%EA%B3%84%ED%9A%8D) |
| 9 | [DB 무중단 이전 리허설 테스트](https://github.com/100-hours-a-week/KTB4-6th-Cloud/wiki/9.-DB-%EB%AC%B4%EC%A4%91%EB%8B%A8-%EC%9D%B4%EC%A0%84-%EB%A6%AC%ED%97%88%EC%84%A4-%ED%85%8C%EC%8A%A4%ED%8A%B8) |
| 10 | [실시간 회의를 유지하는 DB 이전 방식 비교](https://github.com/100-hours-a-week/KTB4-6th-Cloud/wiki/10.-%EC%8B%A4%EC%8B%9C%EA%B0%84-%ED%9A%8C%EC%9D%98%EB%A5%BC-%EC%9C%A0%EC%A7%80%ED%95%98%EB%8A%94-DB-%EC%9D%B4%EC%A0%84-%EB%B0%A9%EC%8B%9D-%EB%B9%84%EA%B5%90) |
| 11 | [DB 이전 롤백과 정합성 검증 계획](https://github.com/100-hours-a-week/KTB4-6th-Cloud/wiki/11.-DB-%EC%9D%B4%EC%A0%84-%EB%A1%A4%EB%B0%B1%EA%B3%BC-%EC%A0%95%ED%95%A9%EC%84%B1-%EA%B2%80%EC%A6%9D-%EA%B3%84%ED%9A%8D) |
| 12 | [오하이오 DB 마이그레이션 테스트 (REST)](https://github.com/100-hours-a-week/KTB4-6th-Cloud/wiki/12.-%EC%98%A4%ED%95%98%EC%9D%B4%EC%98%A4-DB-%EB%A7%88%EC%9D%B4%EA%B7%B8%EB%A0%88%EC%9D%B4%EC%85%98-%ED%85%8C%EC%8A%A4%ED%8A%B8-%28REST%29) |
| 13 | [오하이오 DB 마이그레이션 테스트 (실시간 전사 포함)](https://github.com/100-hours-a-week/KTB4-6th-Cloud/wiki/13.-%EC%98%A4%ED%95%98%EC%9D%B4%EC%98%A4-DB-%EB%A7%88%EC%9D%B4%EA%B7%B8%EB%A0%88%EC%9D%B4%EC%85%98-%ED%85%8C%EC%8A%A4%ED%8A%B8-%28%EC%8B%A4%EC%8B%9C%EA%B0%84-%EC%A0%84%EC%82%AC-%ED%8F%AC%ED%95%A8%29) |
| 14 | [서울 DB 마이그레이션 고부하 테스트: Hikari 풀 포화](https://github.com/100-hours-a-week/KTB4-6th-Cloud/wiki/14.-%EC%84%9C%EC%9A%B8-DB-%EB%A7%88%EC%9D%B4%EA%B7%B8%EB%A0%88%EC%9D%B4%EC%85%98-%EA%B3%A0%EB%B6%80%ED%95%98-Hikari-%ED%92%80-%ED%8F%AC%ED%99%94-%EB%B6%84%EC%84%9D) |
| 15 | [데이터베이스 마이그레이션 설계와 리전별 리허설](https://github.com/100-hours-a-week/KTB4-6th-Cloud/wiki/15.-DB-%EB%A7%88%EC%9D%B4%EA%B7%B8%EB%A0%88%EC%9D%B4%EC%85%98-%EC%84%A4%EA%B3%84%EC%99%80-%EB%A6%AC%EC%A0%84%EB%B3%84-%EB%A6%AC%ED%97%88%EC%84%A4) |
| 16 | [서울 DB 마이그레이션: Hikari 풀 확장 검증과 BE 이미지별 비교](https://github.com/100-hours-a-week/KTB4-6th-Cloud/wiki/16.-%EC%84%9C%EC%9A%B8-DB-%EB%A7%88%EC%9D%B4%EA%B7%B8%EB%A0%88%EC%9D%B4%EC%85%98-Hikari-%ED%92%80-%ED%99%95%EC%9E%A5-%EA%B2%80%EC%A6%9D) |
| 17 | [\[블로그 초안\] 느린 건 쿼리가 아니라 거리였다: 오하이오에서 서울로 DB를 옮기며 만난 38초](https://github.com/100-hours-a-week/KTB4-6th-Cloud/wiki/17.-%EB%B8%94%EB%A1%9C%EA%B7%B8-%EC%B4%88%EC%95%88-%EB%8A%90%EB%A6%B0-%EA%B1%B4-%EC%BF%BC%EB%A6%AC%EA%B0%80-%EC%95%84%EB%8B%88%EB%9D%BC-%EA%B1%B0%EB%A6%AC%EC%98%80%EB%8B%A4) |
| 18 | [2026-11-03 5단계 Pod 처리량 측정 (staging, 목업 AI)](https://github.com/100-hours-a-week/KTB4-6th-Cloud/wiki/18.-5%EB%8B%A8%EA%B3%84-Pod-%EC%B2%98%EB%A6%AC%EB%9F%89-%EC%B8%A1%EC%A0%95-%28staging%2C-%EB%AA%A9%EC%97%85-AI%29) |
| 19 | [2026-11-03~04 5단계 Pod 크기 비교 측정 (staging, 목업 AI)](https://github.com/100-hours-a-week/KTB4-6th-Cloud/wiki/19.-5%EB%8B%A8%EA%B3%84-Pod-%ED%81%AC%EA%B8%B0-%EB%B9%84%EA%B5%90-%EC%B8%A1%EC%A0%95-%28staging%2C-%EB%AA%A9%EC%97%85-AI%29) |

## 📋 작업 내역

| 번호 | 제목 |
|---|---|
| 1 | [2026-10-02 ~ 10-05 AI 의존성 없는 부하테스트 50팀, 100팀](https://github.com/100-hours-a-week/KTB4-6th-Cloud/wiki/1.-10.02-AI-%EC%9D%98%EC%A1%B4%EC%84%B1-%EC%97%86%EB%8A%94-%EB%B6%80%ED%95%98%ED%85%8C%EC%8A%A4%ED%8A%B8-50%ED%8C%80-100%ED%8C%80) |
| 2 | [2026-10-03 환경변수 파라미터 스토어로 저장 테스트](https://github.com/100-hours-a-week/KTB4-6th-Cloud/wiki/2.-10.03-%ED%99%98%EA%B2%BD%EB%B3%80%EC%88%98-Parameter-Store-%ED%85%8C%EC%8A%A4%ED%8A%B8) |
| 3 | [2026-10-04 dev-MySQL 조회 권한 추가](https://github.com/100-hours-a-week/KTB4-6th-Cloud/wiki/3.-10.04-dev-MySQL-%EC%A1%B0%ED%9A%8C-%EA%B6%8C%ED%95%9C-%EC%B6%94%EA%B0%80) |
| 4 | [2026-10-06 AI 목업 적용 및 한 팀 회의 테스트](https://github.com/100-hours-a-week/KTB4-6th-Cloud/wiki/4.-10.06-AI-%EB%AA%A9%EC%97%85-%ED%9A%8C%EC%9D%98-%EB%B6%80%ED%95%98%ED%85%8C%EC%8A%A4%ED%8A%B8) |
| 5 | [2026-10-06 AI 목업 회의 부하테스트 15팀, 20팀, 50팀](https://github.com/100-hours-a-week/KTB4-6th-Cloud/wiki/5.-10.06-AI-%EB%AA%A9%EC%97%85-%ED%9A%8C%EC%9D%98-%EB%B6%80%ED%95%98%ED%85%8C%EC%8A%A4%ED%8A%B8-15%ED%8C%80-20%ED%8C%80-50%ED%8C%80) |
| 6 | [2026-10-06 AI 목업 회의 부하테스트 50팀 (녹음 연결 상한 변경 후)](https://github.com/100-hours-a-week/KTB4-6th-Cloud/wiki/6.-10.06-AI-%EB%AA%A9%EC%97%85-%ED%9A%8C%EC%9D%98-%EB%B6%80%ED%95%98%ED%85%8C%EC%8A%A4%ED%8A%B8-50%ED%8C%80-%EC%97%B0%EA%B2%B0-%EC%83%81%ED%95%9C-%EB%B3%80%EA%B2%BD-%ED%9B%84) |
| 7 | [2026-10-08 V2 서울 네트워크, ALB, ECS 구성](https://github.com/100-hours-a-week/KTB4-6th-Cloud/wiki/7.-10.08-V2-%EC%84%9C%EC%9A%B8-%EB%84%A4%ED%8A%B8%EC%9B%8C%ED%81%AC-ALB-ECS-%EA%B5%AC%EC%84%B1) |
| 8 | [2026-10-09 V2 staging private 네트워크, FE/NAT, DB/Redis 구성](https://github.com/100-hours-a-week/KTB4-6th-Cloud/wiki/8.-10.09-V2-staging-private-%EB%84%A4%ED%8A%B8%EC%9B%8C%ED%81%AC-FE-NAT-DB-Redis-%EA%B5%AC%EC%84%B1) |
| 9 | [2026-10-10 V2 staging BE ECS, FE, AI 구성](https://github.com/100-hours-a-week/KTB4-6th-Cloud/wiki/9.-10.10-V2-staging-BE-ECS-FE-AI-%EA%B5%AC%EC%84%B1) |
| 10 | [2026-10-11 V2 staging CI/CD 무중단 배포와 BE 서비스 분리](https://github.com/100-hours-a-week/KTB4-6th-Cloud/wiki/10.-10.11-V2-staging-CICD-%EB%AC%B4%EC%A4%91%EB%8B%A8-%EB%B0%B0%ED%8F%AC%EC%99%80-BE-%EC%84%9C%EB%B9%84%EC%8A%A4-%EB%B6%84%EB%A6%AC) |
| 11 | [2026-10-25 BE CI/CD 중복 빌드 제거와 staging 배포 병렬화](https://github.com/100-hours-a-week/KTB4-6th-Cloud/wiki/11.-10.25-BE-CICD-%EC%A4%91%EB%B3%B5-%EB%B9%8C%EB%93%9C-%EC%A0%9C%EA%B1%B0%EC%99%80-staging-%EB%B0%B0%ED%8F%AC-%EB%B3%91%EB%A0%AC%ED%99%94) |
| 12 | [2026-10-25 점검 화면과 허용 IP 기반 운영 전환](https://github.com/100-hours-a-week/KTB4-6th-Cloud/wiki/12.-10.25-%EC%A0%90%EA%B2%80-%ED%99%94%EB%A9%B4%EA%B3%BC-%ED%97%88%EC%9A%A9-IP-%EA%B8%B0%EB%B0%98-%EC%9A%B4%EC%98%81-%EC%A0%84%ED%99%98) |
| 13 | [5단계 Pod 처리량 측정: staging에서 BE REST, BE 실시간 연결, AI 실시간 중계](https://github.com/100-hours-a-week/KTB4-6th-Cloud/wiki/13.-11.03-5%EB%8B%A8%EA%B3%84-Pod-%EC%B2%98%EB%A6%AC%EB%9F%89-%EC%B8%A1%EC%A0%95-%28staging%2C-%EB%AA%A9%EC%97%85-AI%29) |
| 14 | [2026-12-13~12-15 V3 3단계 RabbitMQ 구축과 마무리](https://github.com/100-hours-a-week/KTB4-6th-Cloud/wiki/14.-12.15-V3-3%EB%8B%A8%EA%B3%84-RabbitMQ-%EA%B5%AC%EC%B6%95%EA%B3%BC-%EB%A7%88%EB%AC%B4%EB%A6%AC) |

## 🔧 트러블슈팅 기록

| 번호 | 날짜 | 제목 | 상태 |
|---|---|---|---|
| 1 | 2026-09-17 | [2026-09-17 meety-data MySQL 메모리 튜닝](https://github.com/100-hours-a-week/KTB4-6th-Cloud/wiki/1.-2026%E2%80%9009%E2%80%9017-meety%E2%80%90data-MySQL-%EB%A9%94%EB%AA%A8%EB%A6%AC-%ED%8A%9C%EB%8B%9D) | 해결 |
| 2 | 2026-09-17 | [2026-09-17 Backend 헬스체크 - DB 연결 트러블슈팅 기록](https://github.com/100-hours-a-week/KTB4-6th-Cloud/wiki/2.-2026%E2%80%9009%E2%80%9017-Backend-%ED%97%AC%EC%8A%A4%EC%B2%B4%ED%81%AC---DB-%EC%97%B0%EA%B2%B0-%ED%8A%B8%EB%9F%AC%EB%B8%94%EC%8A%88%ED%8C%85-%EA%B8%B0%EB%A1%9D) | 해결 |
| 3 | 2026-09-17 | [2026-09-17 도커 FE 헬스체크 트러블슈팅](https://github.com/100-hours-a-week/KTB4-6th-Cloud/wiki/3.-2026%E2%80%9009%E2%80%9017-%EB%8F%84%EC%BB%A4-FE-%ED%97%AC%EC%8A%A4%EC%B2%B4%ED%81%AC-%ED%8A%B8%EB%9F%AC%EB%B8%94%EC%8A%88%ED%8C%85) | 해결 |
| 4 | 2026-09-17 | [2026-09-17 도커 AI 서버 크래시 트러블슈팅](https://github.com/100-hours-a-week/KTB4-6th-Cloud/wiki/4.-2026%E2%80%9009%E2%80%9017-%EB%8F%84%EC%BB%A4-AI-%EC%84%9C%EB%B2%84-%ED%81%AC%EB%9E%98%EC%8B%9C-%ED%8A%B8%EB%9F%AC%EB%B8%94%EC%8A%88%ED%8C%85) | 해결 |
| 5 | 2026-09-30 | [2026-09-30 \[스테이징 도메인 DNS 조회 시 NXDOMAIN 발생\]](https://github.com/100-hours-a-week/KTB4-6th-Cloud/wiki/5.-2026-09-30-%5B%EC%8A%A4%ED%85%8C%EC%9D%B4%EC%A7%95-%EB%8F%84%EB%A9%94%EC%9D%B8-DNS-%EC%A1%B0%ED%9A%8C-%EC%8B%9C-NXDOMAIN-%EB%B0%9C%EC%83%9D%5D) | 해결 |
| 6 | 2026-10-01 | [2026-10-01 BE Sentry 기동 실패와 환경변수 불일치](https://github.com/100-hours-a-week/KTB4-6th-Cloud/wiki/6.-2026-10-01-BE-Sentry-%EA%B8%B0%EB%8F%99-%EC%8B%A4%ED%8C%A8%EC%99%80-%ED%99%98%EA%B2%BD%EB%B3%80%EC%88%98-%EB%B6%88%EC%9D%BC%EC%B9%98) | 해결 |
| 7 | 2026-10-02 | [2026-10-02 서버 메모리 부족으로 BE 컨테이너 반복 재시작](https://github.com/100-hours-a-week/KTB4-6th-Cloud/wiki/7.-2026-10-02-%EC%84%9C%EB%B2%84-%EB%A9%94%EB%AA%A8%EB%A6%AC-%EB%B6%80%EC%A1%B1%EC%9C%BC%EB%A1%9C-BE-%EC%BB%A8%ED%85%8C%EC%9D%B4%EB%84%88-%EB%B0%98%EB%B3%B5-%EC%9E%AC%EC%8B%9C%EC%9E%91) | 해결 |
| 8 | 2026-10-04 | [2026-10-04 SSM 포트 포워딩으로 dev MySQL 접속 실패](https://github.com/100-hours-a-week/KTB4-6th-Cloud/wiki/8.-2026-10-04-SSM-%ED%8F%AC%ED%8A%B8-%ED%8F%AC%EC%9B%8C%EB%94%A9%EC%9C%BC%EB%A1%9C-dev-MySQL-%EC%A0%91%EC%86%8D-%EC%8B%A4%ED%8C%A8) | 해결 |
| 9 | 2026-10-07 | [2026-10-07 GitHub Actions 배포 경로 IAM 권한 과다](https://github.com/100-hours-a-week/KTB4-6th-Cloud/wiki/9.-2026-10-07-GitHub-Actions-%EB%B0%B0%ED%8F%AC-%EA%B2%BD%EB%A1%9C-IAM-%EA%B6%8C%ED%95%9C-%EA%B3%BC%EB%8B%A4) | 해결 |
| 10 | 2026-10-11 | [2026-10-11 오하이오에서 서울로 DB 무중단 이전 방식 검토](https://github.com/100-hours-a-week/KTB4-6th-Cloud/wiki/10.-2026-10-11-%EC%98%A4%ED%95%98%EC%9D%B4%EC%98%A4%EC%97%90%EC%84%9C-%EC%84%9C%EC%9A%B8%EB%A1%9C-DB-%EB%AC%B4%EC%A4%91%EB%8B%A8-%EC%9D%B4%EC%A0%84-%EB%B0%A9%EC%8B%9D-%EA%B2%80%ED%86%A0) | 해결 |
| 11 | 2026-10-14 | [2026-10-14 DB 이전 리허설에서 실시간 회의를 제외한 문제](https://github.com/100-hours-a-week/KTB4-6th-Cloud/wiki/11.-2026-10-14-DB-%EC%9D%B4%EC%A0%84-%EB%A6%AC%ED%97%88%EC%84%A4%EC%97%90%EC%84%9C-%EC%8B%A4%EC%8B%9C%EA%B0%84-%ED%9A%8C%EC%9D%98%EB%A5%BC-%EC%A0%9C%EC%99%B8%ED%95%9C-%EB%AC%B8%EC%A0%9C) | 진행중 — 이전 방향 변경, 실시간 회의를 포함한 리허설 필요 |
| 12 | 2026-10-18 | [2026-10-18 DB 마이그레이션 테스트에서 전환과 겹친 회의의 전사 누락](https://github.com/100-hours-a-week/KTB4-6th-Cloud/wiki/12.-2026-10-18-DB-%EB%A7%88%EC%9D%B4%EA%B7%B8%EB%A0%88%EC%9D%B4%EC%85%98-%ED%85%8C%EC%8A%A4%ED%8A%B8%EC%97%90%EC%84%9C-%EC%A0%84%ED%99%98%EA%B3%BC-%EA%B2%B9%EC%B9%9C-%ED%9A%8C%EC%9D%98%EC%9D%98-%EC%A0%84%EC%82%AC-%EB%88%84%EB%9D%BD) | 해결 |
| 13 | 2026-10-26 | [2026-10-26 Replica 제외 순간 ProxySQL이 BE 조회 연결을 끊는 문제](https://github.com/100-hours-a-week/KTB4-6th-Cloud/wiki/13.-2026-10-26-Replica-%EC%A0%9C%EC%99%B8-%EC%88%9C%EA%B0%84-ProxySQL%EC%9D%B4-BE-%EC%A1%B0%ED%9A%8C-%EC%97%B0%EA%B2%B0%EC%9D%84-%EB%81%8A%EB%8A%94-%EB%AC%B8%EC%A0%9C) | 해결 |

<!-- AUTO:END -->