# ADR-001: CSP 선정

## Status

`Accepted`

## Context

팀 프로젝트는 다음과 같은 서비스 규모를 가정하고, 지원금 제약사항이 존재한다.

> 서비스 규모: 초기 스타트업 상황 가정. 총 사용자 120명(부트캠프 수강생 한정), 적은 자금과 빠른 배포가 핵심 기준
> 
> 프로젝트 전체 지원금: 90만 원
> 

### 비교 전 각 CSP 특징

#### 1) 비용 (온디맨드 요금, us-east-2(AWS) / us-east1(GCP) / East US(Azure) 리전 기준, 월 환산 730h)

| 사이즈(2vCPU 기준) | AWS | GCP | Azure |
| --- | --- | --- | --- |
| micro (1GiB) | t3.micro — $0.0104/hr(약 $7.59/월) | e2-micro — $0.008376/hr(약 $6.11/월) | B2ts v2 — $0.0104/hr(약 $7.59/월) |
| small (2GiB) | t3.small — $0.0208/hr(약 $15.18/월) | e2-small — $0.016753/hr(약 $12.23/월) | 해당 사양 없음 |
| medium (4GiB) | t3.medium — $0.0416/hr(약 $30.37/월) | e2-medium — $0.033506/hr(약 $24.46/월) | B2ls v2 — $0.0416/hr(약 $30.37/월) |

> GCP 단가는 Google Cloud 공식 가격 계산기(South Carolina, us-east1) 기준.
> 

스펙·리전(us-east-2/us-east1/East US)·과금 모델(순수 온디맨드)을 통일해 비교하면 AWS와 Azure는 사실상 동일 단가이고 GCP만 약 19% 저렴하다. 월 기준 차이도 6달러 안팎에 불과해 V1 규모에서는 CSP 간 온디맨드 비용 차이가 단독 결정 기준이 되기 어렵다.

#### 2) 신규가입 크레딧(체험판)

| 항목 | AWS | GCP | Azure |
| --- | --- | --- | --- |
| 금액 | $200 | $300 | $200 |
| 유효기간 | 12개월 | 90일 | **30일** |
| 리전 제한 | 없음(중국·GovCloud 제외) | 명시적 제한 없음(미확인) | 없음(미국정부·중국·독일 소버린 제외) |
| 주요 제외 서비스 | 명시적 제외 없음 | Gemini API, 생성형 AI 파트너 모델, VM GPU 추가, Marketplace | 확인 안 됨 |
| 소진/만료 시 | Free Plan 자동 계정 폐쇄(과금 없음) / Paid Plan 전환 시 자동 과금 | 자동 중지 → 30일 유예 내 업그레이드해야 재개 | 자동 비활성화 → 업그레이드해야 재개 |

#### 3) 상시/기간제 무료 서비스 (크레딧과 별개)

| 항목 | AWS | GCP (Always Free) | Azure (12개월 무료) |
| --- | --- | --- | --- |
| 컴퓨팅 | 해당 없음(크레딧에 통합 운영) | e2-micro 1개/월, 영구 무료(**us-east1 포함**) | B1s·B2pts v2·B2ats v2 각 750시간/월, 12개월 |
| 스토리지 | 해당 없음 | Cloud Storage 5GB, 영구 무료(**us-east1 포함**) | 컨테이너 전용 스토리지 5TiB 미만, 상시 무료 |
| 관리형 DB | RDS(db.t3.micro, db.t4g.micro / MySQL·PostgreSQL·MariaDB) 크레딧 대상 확인 | 확인 안 됨 | 확인 안 됨 |

- 출처
    - [AWS 프리티어](https://aws.amazon.com/ko/free/)
    - [AWS S3 요금](https://aws.amazon.com/ko/s3/pricing/?loc=ft&refid=011f28e3-1dfa-405d-894f-3e05b14038a6#AWS_Free_Tier)
    - [AWS 프리티어 F&A - 리전 확인](https://aws.amazon.com/ko/free/free-tier-faqs/?p=ft&c=hp2&z=6)
    - [무료 GCP 기능 및 혜택](https://docs.cloud.google.com/free/docs/free-cloud-features?hl=ko)
    - [Azure 무료 계정](https://azure.microsoft.com/ko-kr/pricing/purchase-options/azure-account)
    - [Azure 체험 서비스](https://azure.microsoft.com/ko-kr/pricing/free-services/)

> Azure는 온디맨드 비용 자체는 AWS와 동일하지만, 신규가입 크레딧 유효기간이 30일로 3주(21일) 배포 주기와 맞물려 사실상 여유가 거의 없고, 팀 숙련도도 낮아 비교 대상에서 배제하고 시작한다.
> 

## Decision Drivers

- 비용: V1 예상 사용량 대비 신규가입 크레딧의 여유분
- 팀 숙련도: 인프라 담당자 1인의 학습 곡선과 구현 속도

## Considered Options

### 1. GCP

GCP의 신규가입 크레딧과 상시 무료(Always Free)를 활용해 V1을 진행한다.

**장점**

1. 신규가입 크레딧이 3사 중 가장 크다($300)
2. e2-micro는 크레딧과 별개로 영구 무료이고, 검토 대상 리전(us-east1)이 Always Free 대상에 포함되어 V1 컴퓨팅 비용을 0에 가깝게 유지할 수 있다
3. Cloud Storage도 5GB까지 상시 무료로 제공된다

**단점**

1. 인프라 팀원이 AWS에 익숙하고 GCP 실무 경험은 상대적으로 적어, 3주 배포 주기 안에 학습 곡선을 감당해야 한다

### 2. AWS

**장점**

1. 인프라 팀원이 3개 CSP 중 AWS에 가장 익숙해 V1의 핵심 목표인 "빠른 배포"를 만족할 수 있다
2. 실제 채택 예정 사양인 t3.small의 온디맨드 요금은 시간당 약 $0.0208로, V1 3주(약 504시간) 예상 소모액은 약 $10.5 수준이며 $200 크레딧의 극히 일부에 불과하다

**단점**

1. 신규가입 크레딧이 GCP보다 $100(약 14만원) 적다
2. GCP의 Always Free 같은 영구 무료 옵션이 없다

## Decision

AWS

### 선택 이유

- 팀 숙련도 기준을 가장 잘 만족한다. 유일한 인프라 팀원이 이미 AWS 실습 경험이 있어 V1의 핵심 목표인 "빠른 배포"를 쉽게 달성할 수 있다
- 비용 측면에서 GCP 대비 크레딧이 $100 적지만, V1 예상 사용량(t3.small 기준 3주 약 $10.5) 대비 AWS $200 크레딧은 충분히 여유가 있어 실질적 제약이 되지 않는다
- 리전 지연시간은 AWS·GCP 어느 쪽을 택하든 미국 리전을 쓰는 이상 동일하게 발생해 이번 CSP 선택에서 차별점이 되지 못했다. 이 리스크는 CSP 선정이 아니라 리전 선정 단계([CSP 및 서버 구성 요소])에서 별도로 감수·관리한다

## Consequences

### Positive

- 인프라 담당자의 기존 실습 경험으로 인해 V1의 목표인 빠른 배포를 달성할 수 있다
- GCP 대비 크레딧 유효기간이 4배(12개월 vs 90일) 길어, V1 이후 QA 기간이 늘어져도 크레딧 소진 걱정이 상대적으로 적다

### Negative

- GCP 대비 확보 가능한 무료 크레딧 총액이 약 14만원 적다
- GCP의 Always Free 같은 영구 무료 안전망이 없어, 프로젝트 종료 후에도 서비스를 유지하려면 실비용이 발생한다
- AWS는 서비스 종류가 많아 필요 이상으로 복잡한 서비스를 선택할 위험이 있어 비용 관리에 별도 주의가 필요하다

## Revisit When

- V1 3주간 실제 크레딧 소모량이 예상치(약 $10.5~수십 달러)를 크게 초과해, 12개월 내 크레딧이 V3 이전에 소진될 것으로 예측될 때
- AI/ML 특화 서비스나 특정 관리형 데이터베이스 등 AWS에 없는 서비스가 V2·V3 기능 구현에 필수적으로 필요해질 때
- 검토 대상 리전(us-east-2)의 AWS 요금이 예상보다 크게 상승하거나, GCP가 us-east1 Always Free 자격을 변경하는 등 정책 변경이 발생할 때