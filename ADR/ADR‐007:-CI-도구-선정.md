# ADR-007: CI 도구 선정

## Status

`Proposed`

## Context

Meety는 BE·AI·FE를 각각 별도 GitHub 레포로 운영하며, 서비스 개발이 본격화되면서 코드 변경 빈도가 늘고 있다. 레포마다 독립적으로 CI(테스트, 이미지 빌드·푸시)를 구성해야 하며, 특히 QA 기간에는 배포가 3주 정기 주기 외에도 수시로 발생한다.

세 서비스는 이미 GitHub에서 코드를 관리하고 있으며(레포는 **public**), 인프라 담당은 1명이다. 이 상황에서 CI 도구는 "빠른 서비스 출시", "적은 비용과 운영 복잡도"라는 배포 원칙을 만족해야 한다.

## Decision Drivers

- 기존 코드 저장소(GitHub)와의 통합 용이성 — 별도 연동 설정이 필요한지
- 인프라 담당 1인이 추가로 구축·학습·운영해야 하는 항목의 최소화
- 비용 — public 레포 기준으로 사용량 제한 없이 충분한지
- BE·AI·FE 3개 레포에 각각 독립적인 파이프라인을 구성하기 쉬운지
- 3주 배포 주기(및 QA 기간 잦은 배포) 안에 바로 도입 가능한지

## Considered Options

### 1. GitHub Actions

GitHub 저장소에 내장된 CI/CD 도구로, 워크플로우를 레포 안의 YAML 파일로 정의한다.

**장점**

1. 이미 코드가 GitHub에 있으므로 별도 플랫폼 연동, Webhook 설정 없이 바로 사용할 수 있다.
2. GitHub-hosted 러너를 사용하면 빌드 서버를 별도로 구축·운영할 필요가 없다.
3. Meety의 레포는 **public**이므로, public 레포에서 GitHub-hosted 러너를 사용하는 GitHub Actions는 사용량 제한 없이 완전히 무료다. private 레포의 조직 단위 무료 사용량(2,000분/월)을 신경 쓸 필요 자체가 없다.
4. 레포별로 `.github/workflows/*.yml`을 독립적으로 두면 되므로, BE·AI·FE 3개 레포에 각각 파이프라인을 구성하는 구조와 자연스럽게 맞는다.

**단점**

1. GitHub-hosted 러너는 사양이 고정되어 있어, 특수한 빌드 환경(예: GPU 필요)에는 유연성이 떨어진다.

**적합 조건**: 이미 GitHub을 사용 중이고, 별도 빌드 서버 운영 부담 없이 빠르게 CI를 도입해야 할 때 적합하다.
> 출처
> 
> - [Github Actions](https://docs.github.com/ko/actions/get-started/understand-github-actions)

### 2. Jenkins

오픈소스 자동화 서버로, 플러그인 기반으로 자유롭게 파이프라인을 구성할 수 있다.

**장점**

1. 플러그인 생태계가 넓어, 어떤 빌드·배포 환경에도 유연하게 대응할 수 있다.
2. 셀프호스팅이라 외부 서비스의 정책 변경(무료 사용량 축소 등)에 영향받지 않는다.

**단점**

1. Jenkins 서버 자체를 EC2 등에 직접 설치·운영해야 해, 가용성·백업·보안 패치까지 인프라 담당 1인이 전담해야 한다. 이는 EC2 자원을 하나 더 늘리는 것과 같아 "적은 비용과 운영 복잡도" 원칙과 정면으로 배치된다.
2. GitHub과의 연동(Webhook, 자격증명 관리)을 처음부터 직접 구성해야 해, 3주 배포 주기 안에 도입하기에는 학습·구축 비용이 크다.

**적합 조건**: 온프레미스 환경이거나, GitHub-hosted 러너로 해결되지 않는 특수한 빌드 요구사항이 있고, 이를 운영할 여력이 있는 팀에 적합하다. Meety처럼 인프라 1인 체제에는 맞지 않아 상세 비교에서 제외한다.

> 출처
> 
> - [Jenkins](https://www.jenkins.io/doc/book/installing/)

### 3. GitLab CI

GitLab 저장소에 내장된 CI/CD 도구.

**단점**

1. Meety는 이미 GitHub에 코드가 있으므로, GitLab CI를 쓰려면 레포 자체를 GitLab으로 이전하거나 GitHub 레포를 GitLab에 미러링해야 한다. 이 이전 작업 자체가 3주 배포 주기 안에서 불필요한 비용이다.

**적합 조건**: 처음부터 GitLab을 저장소로 사용 중일 때 적합하다. Meety 상황에는 맞지 않아 상세 비교에서 제외한다.

> 출처
> 
> - [GitLab](https://about.gitlab.com/why-gitlab/)

### 4. CircleCI

클라우드 기반 CI/CD SaaS로, GitHub 레포와 연동해 사용할 수 있다.

**장점**

1. GitHub과 연동이 가능하고, 무료 tier도 제공한다.

**단점**

1. GitHub Actions와 달리 레포 내장 기능이 아니라 별도 서비스 가입과 계정 연동이 필요하다.
2. 무료 tier의 크레딧(빌드 시간) 정책이 GitHub Actions의 조직 단위 무료 사용량과 별도로 관리되어야 해, 이미 GitHub Actions로 충분히 커버되는 상황에서 굳이 추가로 계정을 관리할 실익이 없다.

**적합 조건**: GitHub Actions만으로 빌드 사양이 부족하거나, 여러 CI 서비스를 비교해 더 유리한 무료 tier를 찾아야 할 때 검토할 가치가 있다. Meety의 규모에서는 GitHub Actions로 충분해 상세 비교에서 제외한다.

> 출처
> 
> - [CircleCI](https://youtu.be/dLdy3WUizAI?si=U07ZivDrRfaaZJ0a)

### 비교 요약

| 기준 | GitHub Actions | Jenkins | GitLab CI | CircleCI |
| --- | --- | --- | --- | --- |
| 기존 GitHub과의 통합 | 별도 설정 없이 즉시 가능 | Webhook·자격증명 직접 구성 | 레포 이전 필요 | 별도 계정 연동 필요 |
| 인프라 담당 1인의 운영 부담 | 없음(관리형) | 큼(서버 직접 운영) | 해당 없음(레포 이전 시 발생) | 적음(계정 관리만) |
| 비용(레포 3개, 팀 5명 기준) | 완전 무료(public 레포, 사용량 제한 없음) | 서버 비용 별도 발생 | 해당 없음 | 무료 tier 존재하나 별도 관리 필요 |
| 3주 배포 주기 내 도입 가능성 | 높음 | 낮음 | 낮음 | 중간 |

> 출처
> 
> - [atlassian](https://www.atlassian.com/ko/continuous-delivery/continuous-integration/tools)
> - [apidog](https://apidog.com/kr/blog/best-ci-cd-tools-2/)

---

## Decision

CI 도구로 **GitHub Actions**를 채택한다. BE·AI·FE는 서로 다른 레포이므로 레포마다 독립된 워크플로우를 구성한다.

**선택 이유**

- Decision Drivers 중 "기존 GitHub과의 통합 용이성", "인프라 담당 1인의 운영 부담 최소화", "3주 배포 주기 내 도입 가능성"을 다른 세 옵션보다 명확히 잘 만족한다.
- Jenkins의 유연성, GitLab CI·CircleCI의 기능은 매력적이지만, 이를 얻기 위한 비용(서버 운영, 레포 이전, 별도 계정 관리)이 지금 감수하기에는 크다. Meety는 GitHub Actions의 기본 기능만으로 요구되는 CI 파이프라인(테스트, 이미지 빌드·푸시)을 충분히 구현할 수 있다.
- 감수하기로 한 단점(GitHub-hosted 러너의 고정된 사양)은 현재 팀 규모와 트래픽에서는 실질적인 제약으로 작용하지 않는다고 판단했다.

## Consequences

### Positive

- 별도 플랫폼 연동, 서버 구축 없이 즉시 CI 파이프라인 구현을 시작할 수 있다.
- 레포가 public이라 GitHub-hosted 러너 사용량 제한이 없어, BE·AI·FE 3개 레포의 CI를 아무리 자주 돌려도 추가 비용이 발생하지 않는다.
- 레포 구조(BE·AI·FE 별도)와 워크플로우 구조(레포별 `.github/workflows/`)가 자연스럽게 일치해 관리가 단순하다.

### Negative

- GitHub-hosted 러너의 고정 사양을 벗어나는 특수한 빌드 요구가 생기면(예: GPU 필요, 매우 무거운 빌드) 대응이 어렵다.

## Revisit When

- GitHub-hosted 러너의 사양으로 감당할 수 없는 빌드 요구(GPU 등)가 생겼을 때
- 레포가 private으로 전환되어, GitHub Actions 무료 사용량 제한(조직 단위 2,000분/월)이 다시 적용되기 시작했을 때
- 팀 규모가 커져 Jenkins 같은 유연한 파이프라인이 필요한 복잡한 빌드·배포 요구가 생겼을 때