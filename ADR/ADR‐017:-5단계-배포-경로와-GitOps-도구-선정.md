# ADR-017: 5단계 배포 경로와 GitOps 도구 선정

## Status

`Accepted` (2026-11-07)

> 5단계 설계에서 배포는 클러스터 안의 Argo CD가 Git을 가져와 반영하는 방식(pull)으로 하고, `prod`와 `staging` 모두 자동 동기화와 자가 복구를 켜기로 정했다는 의미다. 실제로 구축하거나 검증하지는 않았다. 설계 본문은 [8. 배포 설계](https://github.com/100-hours-a-week/KTB4-6th-wiki/wiki/8.-%EB%B0%B0%ED%8F%AC-%EC%84%A4%EA%B3%84) 2장이다.

## Context

이 ADR은 **Git에 있는 배포 설정을 어떤 경로와 도구로 클러스터에 반영할지**를 정한다.

- 5단계는 운영 플랫폼으로 EKS를 쓴다([ADR-012](https://github.com/100-hours-a-week/KTB4-6th-Cloud/wiki/ADR%E2%80%90012:-5%EB%8B%A8%EA%B3%84-%EC%9A%B4%EC%98%81-%ED%94%8C%EB%9E%AB%ED%8F%BC-%EC%84%A0%EC%A0%95)).
- 매니페스트 저장소 구조, 이미지 빌드와 태그 반영, 워크로드별 배포 전략, 롤백은 이 ADR의 범위가 아니다. 8번 배포 설계의 다음 절에서 정한다.

### 판단에 영향을 준 사실

- **GitOps는 Kubernetes 도입의 핵심 근거다.**
  - 팀은 Git의 배포 설정만 바꾸고, AWS 배포 권한은 플랫폼에만 둔다([2. Kubernetes 도입 여부](https://github.com/100-hours-a-week/KTB4-6th-wiki/wiki/2.-Kubernetes-%EB%8F%84%EC%9E%85-%EC%97%AC%EB%B6%80)).
  - 6개 팀을 가정하며, 도입 초기에는 팀별 배포를 GitOps와 Git 리뷰로 나눈다.
- **클러스터 API 엔드포인트는 비공개만 둔다.**
  - 인터넷의 CI는 클러스터 API에 접속할 수 없다([ADR-014](https://github.com/100-hours-a-week/KTB4-6th-Cloud/wiki/ADR%E2%80%90014:-5%EB%8B%A8%EA%B3%84-EKS-%ED%81%B4%EB%9F%AC%EC%8A%A4%ED%84%B0-API-%EC%97%94%EB%93%9C%ED%8F%AC%EC%9D%B8%ED%8A%B8-%EC%A0%91%EA%B7%BC-%EB%B0%A9%EC%8B%9D)).
  - 구축 초기에 GitOps 도구를 설치하는 동안에만 담당자 IP로 공개 접근을 잠시 켠다.
- **V2는 CI가 직접 배포한다(push).**
  - BE, FE, AI 저장소의 GitHub Actions가 OIDC로 AWS 역할을 받아 `aws ecs update-service`를 실행한다.
  - `dev` 브랜치는 V2 staging, `main` 브랜치는 prod로 배포한다.
  - DB 마이그레이션이 있는 배포는 GitHub environment 승인을 거친다.
  - 저장소마다 CI에 AWS 배포 권한이 있다.
- **운영 도구는 `platform` 노드에 둔다.**
  - `platform`은 m7g.xlarge 2대이며, 자원 추정은 Argo CD 기준 약 1.5 vCPU, 2.5Gi로 잡았다([5. 노드 설계](https://github.com/100-hours-a-week/KTB4-6th-wiki/wiki/5.-%EB%85%B8%EB%93%9C-%EC%84%A4%EA%B3%84) 6장).
- **클러스터는 1개이고, Namespace는 `prod`, `staging`과 운영 도구별로 나눈다.** 환경 격리의 "배포 대상" 문제는 이 결정 뒤 9번 보안과 격리 설계에서 다룬다.

## Decision Drivers

우선순위 순서다.

1. **비공개 API와의 일치**: 클러스터 API를 인터넷에 열지 않고 배포할 수 있는가
2. **배포 권한의 위치**: 앱 팀의 CI에 클러스터나 AWS 배포 권한을 두지 않을 수 있는가
3. **팀 셀프 서비스**: 각 팀이 플랫폼 담당에게 묻지 않고 자기 배포의 반영 상태와 차이를 볼 수 있는가
4. **환경, 팀 분리로 확장**: 배포 대상 Namespace와 저장소를 팀이나 환경 단위로 제한할 수 있는가
5. **운영 부담과 자료**: 구축과 문제 해결에 참고할 자료가 충분하고, 업그레이드와 장애 대응이 감당할 만한가
6. **비용**: 노드 자원 외의 추가 요금이 있는가

## Considered Options

### 1. Argo CD (직접 운영)

[Argo CD](https://argo-cd.readthedocs.io/en/stable/)를 클러스터 안 `platform` 노드에 설치한다. Application이 "이 Git 경로를 이 Namespace에 맞춘다"를 정의하고, Argo CD가 Git을 주기적으로 가져와 클러스터를 그 상태로 맞춘다.

**장점**

1. pull 방식이라 클러스터 API를 열지 않는다. CI는 Git에 쓰기만 하면 된다.
2. 웹 UI에서 Application마다 동기화 상태, Git과의 차이, 배포 이력을 볼 수 있다. 팀이 자기 배포를 직접 확인한다.
3. [AppProject](https://argo-cd.readthedocs.io/en/stable/user-guide/projects/)로 Application이 가져올 수 있는 저장소, 배포할 수 있는 Namespace, 리소스 종류를 제한한다. 환경별이나 팀별 분리에 그대로 쓴다.
4. 점진 배포 도구 [Argo Rollouts](https://argo-rollouts.readthedocs.io/en/stable/)와 같은 프로젝트 계열이다.
5. 자료와 사용 사례가 가장 많다.
6. 노드 자원 외의 추가 요금이 없다. 자원은 `platform` 노드 추정에 이미 포함되어 있다.

**단점**

1. 업그레이드, 설정, 장애 대응을 직접 한다.
2. 구성 요소가 많다(API 서버, 저장소 서버, 애플리케이션 컨트롤러, Redis 등). Flux보다 자원을 더 쓴다.
3. 이미지 태그를 Git에 자동으로 반영하려면 별도 도구([Argo CD Image Updater](https://argocd-image-updater.readthedocs.io/en/stable/))가 필요하다.
4. 기본은 약 3분 주기로 Git을 확인한다. 머지 직후 반영하려면 [GitHub 웹훅](https://argo-cd.readthedocs.io/en/stable/operator-manual/webhook/)을 받아야 하는데, 클러스터가 비공개라 받을 입구를 따로 열어야 한다.
5. UI와 API 서버 자체가 접근 통제 대상이 된다. 로그인 방식과 접근 경로를 정해야 한다.

### 2. Flux

[Flux](https://fluxcd.io/flux/components/)는 컨트롤러 여러 개(소스, Kustomize, Helm, 알림)로 같은 pull 방식을 구현한다.

**장점**

1. pull 방식이라 클러스터 API를 열지 않는다.
2. 구성 요소가 컨트롤러 위주라 자원이 적다.
3. 이미지 태그 자동 반영(image reflector, image automation)이 Flux 구성 요소에 포함된다.
4. Kustomization마다 ServiceAccount를 지정해 [팀별 권한](https://fluxcd.io/flux/installation/configuration/multitenancy/)을 나눌 수 있다.

**단점**

1. 기본 웹 UI가 없다. 팀은 CLI, 알림, 별도 대시보드로 상태를 본다. 팀 셀프 서비스에 도구를 하나 더 붙이거나 플랫폼 담당이 대신 확인해야 한다.
2. 점진 배포는 [Flagger](https://docs.flagger.app/)를 따로 쓴다.
3. Git 변경 감지는 주기 확인이 기본이고, 즉시 반영하려면 웹훅 입구가 필요하다는 점은 Argo CD와 같다.

### 3. VPC 안 CI 러너로 push

GitHub Actions 러너를 클러스터 안([Actions Runner Controller](https://docs.github.com/en/actions/hosting-your-own-runners/managing-self-hosted-runners-with-actions-runner-controller/about-actions-runner-controller))이나 VPC 안 EC2에 두고, 러너가 `kubectl`이나 `helm`으로 직접 배포한다.

**장점**

1. V2와 흐름이 가장 비슷하다. 워크플로에 배포 단계만 바꾸면 된다.
2. 머지 직후 바로 배포한다.
3. 러너가 VPC 안에 있어 비공개 API에 닿는다.

**단점**

1. 러너가 클러스터 배포 권한을 가진다. 각 팀의 워크플로가 그 러너에서 임의 코드를 실행할 수 있어, "배포 권한은 플랫폼에만"이 약해진다.
2. Git과 실제 클러스터 상태를 계속 맞추지 않는다. 누가 손으로 바꾸면 다음 배포 전까지 어긋난 채 남는다.
3. 러너를 운영해야 하고, 빌드할 때 러너가 노드 자원을 크게 쓴다.

### 4. EKS 관리형 Argo CD (EKS Capabilities)

AWS가 운영하는 [Argo CD](https://docs.aws.amazon.com/eks/latest/userguide/argocd.html)를 쓴다. 2025-11에 EKS Capabilities로 발표됐다.

**장점**

1. 설치, 업그레이드, 확장을 AWS가 한다. 내 노드 자원을 쓰지 않는다.
2. AWS 문서에 따르면 비공개 클러스터에 별도 네트워크 구성 없이 배포할 수 있다.
3. Argo CD와 같은 Application, AppProject 형식을 쓴다. 직접 운영하는 Argo CD와 서로 옮기기 쉽다.

**단점**

1. 별도 요금이 붙는다. 요금 페이지 예시 단가(Capability 시간당 $0.03, Application 시간당 $0.0015) 기준으로, Application 약 20개(두 환경의 워크로드 7개씩과 플랫폼 애드온)면 월 약 $44다. 서울 단가는 확인하지 않았다.
2. 출시 후 기간이 짧아 사례가 적다.
3. 클러스터 안 기본 대상(`kubernetes.default.svc`)을 쓰지 않고 클러스터 ARN으로 대상을 등록하는 등, 직접 운영하는 Argo CD와 다른 점이 있다.
4. 플랫폼 담당이 Argo CD 내부 동작을 배울 기회가 줄어든다.

> 출처
> - [OpenGitOps](https://opengitops.dev/): 선언적, 버전 관리, 자동으로 가져옴(pull), 계속 맞춤의 4원칙
> - [Argo CD](https://argo-cd.readthedocs.io/en/stable/): [AppProject](https://argo-cd.readthedocs.io/en/stable/user-guide/projects/), [자동 동기화](https://argo-cd.readthedocs.io/en/stable/user-guide/auto_sync/), [웹훅](https://argo-cd.readthedocs.io/en/stable/operator-manual/webhook/)
> - [Flux 구성 요소](https://fluxcd.io/flux/components/), [Flux 멀티 테넌시](https://fluxcd.io/flux/installation/configuration/multitenancy/)
> - [Actions Runner Controller](https://docs.github.com/en/actions/hosting-your-own-runners/managing-self-hosted-runners-with-actions-runner-controller/about-actions-runner-controller)
> - [EKS의 Argo CD](https://docs.aws.amazon.com/eks/latest/userguide/argocd.html), [Argo CD 고려 사항](https://docs.aws.amazon.com/eks/latest/userguide/argocd-considerations.html), [EKS 요금](https://aws.amazon.com/eks/pricing/), [EKS Capabilities 발표](https://aws.amazon.com/about-aws/whats-new/2025/11/amazon-eks-capabilities/)
> - 모두 2026-11-07에 확인했다. 기능 비교는 문서 기준이며, 우리 환경에서 시험하지 않았다.

## Decision

**옵션 1(Argo CD 직접 운영)을 선택한다.** 배포는 클러스터 안 Argo CD가 Git을 가져와 반영하는 pull 방식으로 한다.

- CI는 테스트, 이미지 빌드, 배포 설정 저장소의 변경까지만 한다. 클러스터 API와 AWS 배포 권한을 갖지 않는다.
- Argo CD는 `platform` 노드에 설치한다. 처음 설치는 구축 초기에 API 공개 접근을 잠시 켠 상태에서 한다(ADR-014).
- **동기화는 `prod`와 `staging` 모두 자동 동기화와 자가 복구(selfHeal)를 켠다.** 배포 승인은 Argo CD가 아니라 Git의 PR 머지에서 한다.
  - Git이 바뀌면 바로 반영하고, 클러스터를 손으로 바꾸면 Git 상태로 되돌린다.
  - 긴급 수정도 Git revert나 PR로 한다.

### 선택 이유

- **비공개 API와 배포 권한 조건을 모두 만족한다**: pull 방식이라 API를 열지 않고, CI에는 Git 쓰기 권한만 있다. 러너 push(옵션 3)는 비공개 API에는 맞지만 러너가 배포 권한을 가져 2번 문서의 핵심 근거가 약해진다.
- **팀 셀프 서비스에 UI가 필요하다**: 6개 팀이 각자 "내 배포가 반영됐는지, Git과 무엇이 다른지"를 확인해야 한다. Flux(옵션 2)는 이 화면을 따로 붙여야 한다.
- **AppProject가 다음 결정의 도구가 된다**: 9번 보안과 격리 설계에서 다룰 "배포 대상" 분리(환경별이나 팀별로 배포할 수 있는 Namespace 제한)를 AppProject로 구현할 수 있다.
- **자원과 비용이 이미 설계에 들어 있다**: `platform` 노드의 자원 추정이 Argo CD 기준이라 추가 요금이 없다. 관리형(옵션 4)은 월 약 $44가 더 들고, 사례가 적다.
- **동기화를 자동으로 두는 이유**: GitOps에서 승인 지점은 Git이다. Argo CD에서 한 번 더 승인하면 승인을 두 곳에서 봐야 하고, Git과 클러스터가 어긋난 시간이 생긴다. V2에서 GitHub environment로 받던 DB 마이그레이션 승인은 10번 데이터 설계에서 다시 정한다.
- **자가 복구를 켜는 이유**: 손으로 바꾼 상태가 남으면 Git이 실제 상태를 설명하지 못한다. 대신 긴급 수정도 Git으로 해야 한다는 원칙을 함께 둔다.

## Consequences

### Positive

- 클러스터 API를 인터넷에 열지 않고 배포한다.
- 앱 저장소의 CI에서 AWS 배포 권한을 뺄 수 있다.
- 팀이 UI에서 자기 배포 상태를 확인한다.
- Git이 클러스터의 실제 상태를 설명한다.

이 효과는 설계상 기대하는 결과이며, 실제로 구축하거나 측정한 결과는 아니다.

### Negative

- Argo CD의 설치, 업그레이드, 장애 대응을 직접 한다. Argo CD가 멈추면 배포가 멈춘다. 이미 실행 중인 워크로드는 영향을 받지 않는다.
- 기본 폴링 주기(약 3분)만큼 머지 후 반영이 늦다. 즉시 반영하려면 웹훅 입구를 열어야 한다.
- 장애 중 `kubectl`로 급히 고친 내용도 자가 복구가 되돌린다. 긴급 수정도 Git으로 해야 해서, Git 리뷰가 늦으면 대응이 늦어진다.
- Argo CD UI와 API 서버의 접근 통제(로그인 방식, 접근 경로)를 새로 정해야 한다.
- 이미지 태그 자동 반영에 별도 도구가 필요할 수 있다.
- V2의 배포 워크플로(BE, FE, AI 저장소)를 이미지 빌드와 Git 반영까지로 바꿔야 한다.

### 후속 결정

- 매니페스트 저장소와 구조, 공통 템플릿, 자가 복구와 함께 쓸 삭제(prune) 설정: 8번 배포 설계
- Git 변경 감지 방식(폴링 주기 또는 웹훅 입구): 8번 배포 설계
- 이미지 저장소(V2의 Docker Hub, 5단계 네트워크 설계의 ECR 전제)와 태그 반영 방식: 8번 배포 설계
- Argo CD 자신과 클러스터 애드온의 관리 방식(Terraform 또는 Argo CD): 8번 배포 설계
- AppProject 단위(환경별, 팀별)와 Argo CD 접근 권한: 9번 보안과 격리 설계
- DB 마이그레이션을 배포와 묶는 방법과 승인: 10번 데이터 설계

## Revisit When

- Argo CD의 업그레이드나 장애 대응이 운영 부담이 될 때 (EKS 관리형 Argo CD로 이전 검토)
- 클러스터가 여러 개로 늘어 여러 클러스터를 한 곳에서 관리해야 할 때 (관리형 또는 별도 관리 클러스터 검토)
- 자가 복구 때문에 장애 대응이 실제로 늦어진 일이 생길 때 (리소스별 자가 복구 예외 검토)
- 머지 후 반영 지연(폴링 주기)이 배포나 장애 대응에 문제가 될 때 (웹훅 입구 검토)
