# ADR-009: IaC 도구 선정

## Status

`Accepted` (2026-10-07)

> 도구 선택을 확정했다는 의미다. V1 import 완료나 `plan` 결과 변경 없음의 검증은 아직 끝나지 않았다. 검증 결과는 별도 작업 기록에 남긴다.

## Context

V1 인프라는 `us-east-2` 리전에 AWS 콘솔로 직접 구성했다. EC2 t3.small 한 대에 Nginx, FE, BE, AI를 함께 두고, EC2 t3.micro 한 대에 DB와 Redis를 두는 구조다. V2 목표 MAU 25만 명(설계 추정치)을 감당하려면 다중 인스턴스 환경으로 바꿔야 해서, 2026-10-07부터 1주 동안 다음 순서로 진행한다.

1. 기존 V1 인프라를 IaC 코드로 가져온다(import). 이 단계에서는 실제 리소스를 바꾸지 않고, 코드와 실제 리소스 사이에 차이가 없는지 확인한 뒤 다음 단계로 넘어간다.
2. REST 서버와 실시간(WebSocket, SSE) 서버를 나누고, REST 서버를 ECS Fargate 오토스케일링으로 구성한다. CI/CD도 ECS 배포 방식에 맞게 바꾼다.
3. DB를 Primary와 Read Replica 2대 이상으로 구성한다.

이 ADR은 위 작업 전체에서 쓸 IaC 도구를 정한다. 마일스톤상 11주차에는 Kubernetes 기반 CI/CD(M32)와 IaC 최종 업데이트(M33)가 예정되어 있어, 이번에 고른 도구를 약 6주 동안 계속 사용하게 된다.

### 콘솔로 구성한 운영 경로

V1에는 서버 외에도 콘솔로 만든 접근 경로가 있다. 이 경로들은 import 대상이면서, 도구를 고를 때의 조건이 된다.

| 구성 | 현재 용도 | 근거 |
| --- | --- | --- |
| GitHub OIDC Provider와 IAM Role | BE, AI, FE 3개 레포의 GitHub Actions가 장기 자격증명 없이 단기 토큰으로 AWS에 접근 | 각 레포의 `cicd.yml`(`aws-actions/configure-aws-credentials`, `role-to-assume`), 팀 Wiki `3단계. CD(지속적 배포) 파이프라인 설계`(Wiki 링크 확인 필요) |
| SSM Run Command | GitHub Actions가 EC2에 배포 명령을 보냄 (`aws ssm send-command`) | 같은 `cicd.yml`, 같은 설계 문서 |
| SSM Parameter Store | `/meety/<dev\|prod>/<구역>/<KEY>` 경로로 서버 환경변수를 저장. 비밀값은 `SecureString`으로 저장. `push-params.sh`로 등록하고 IAM 정책 `meety-params-viewer`, `meety-params-editor`, `meety-params-read-server`로 권한을 나눔 | [10.03 환경변수 Parameter Store 테스트](https://github.com/100-hours-a-week/KTB4-6th-Cloud/wiki/2.-10.03-%ED%99%98%EA%B2%BD%EB%B3%80%EC%88%98-Parameter-Store-%ED%85%8C%EC%8A%A4%ED%8A%B8) |
| SSM Session Manager 포트 포워딩 | 팀원이 SSH 키 없이 개발 MySQL을 조회. 사용자 정의 Session 문서 `Meety-Dev-MySQL-Tunnel`과 IAM 정책 `MeetyDevMySQLTunnelAccess` 사용 | 트러블슈팅 `2026-10-04 SSM 포트 포워딩으로 dev MySQL 접속 실패`(Wiki 링크 확인 필요) |

이 구성에서 나오는 조건은 세 가지다.

- 서버뿐 아니라 IAM(OIDC Provider, Role, Policy)과 SSM(Document, Parameter)도 코드로 가져올 수 있어야 한다.
- 나중에 IaC를 GitHub Actions에서 실행할 때도 기존 OIDC 방식을 그대로 써서, 장기 자격증명을 새로 두지 않아야 한다.
- Parameter Store의 `SecureString` 값이 IaC 코드나 상태 저장소에 평문으로 남지 않아야 한다.

### 작업자 조건

- 인프라는 1명이 맡고 있다([ADR-007: CI 도구 선정](https://github.com/100-hours-a-week/KTB4-6th-Cloud-/wiki/ADR%E2%80%90007:-CI-%EB%8F%84%EA%B5%AC-%EC%84%A0%EC%A0%95) 작성 시점 기준).
- 작업자는 IaC를 처음 쓰며, 가장 익숙한 언어는 Java다.
- V1 import는 2026-10-07 하루 안에 끝내야 한다.

## Decision Drivers

필수 조건과 우선순위를 나눴다.

**필수**

- 콘솔로 만든 V1 리소스(EC2, 보안 그룹, IAM, SSM 포함)를 하루 안에 코드로 가져올 수 있어야 한다.
- import한 뒤 코드와 **실제 리소스**의 차이가 없음을 확인할 수 있어야 한다. 1단계 완료 조건이기 때문이다.
- 이후 6주 동안 ECS 오토스케일링, 다중 DB, 필요 시 Kubernetes 단계까지 같은 도구로 이어갈 수 있어야 한다.

**우선순위**

1. IaC를 처음 쓰는 1인 작업자의 학습 부담이 작을 것
2. 기존 GitHub OIDC 구조에 그대로 연결할 수 있을 것
3. 비밀값이 상태 저장소에 평문으로 남지 않게 다룰 수 있을 것

## Considered Options

모든 후보는 AWS 리소스를 다룰 수 있다. 그래서 일반적인 기능 목록이 아니라 **V1을 어떻게 가져오는지, 가져온 결과를 어떻게 검증하는지**를 중심으로 비교했다.

### 1. Terraform (HCL)

import할 리소스마다 `import` 블록에 리소스 ID를 적고 `terraform plan -generate-config-out=<파일>`을 실행한다. 그러면 실제 리소스를 읽어서 HCL 코드를 생성한다. 생성된 코드를 정리한 뒤 다시 `plan`을 실행해서 "변경 없음"이 나오면 import가 끝난다. 상태 파일은 S3 backend에 두고, 잠금은 S3 자체 잠금(`use_lockfile`)을 쓴다.

**장점**

1. `plan`이 매번 실제 리소스를 조회해서 코드와 비교한다. "import 후 변경 없음"이라는 1단계 완료 조건을 별도 도구 없이 바로 확인할 수 있다.
2. 학습할 것이 HCL과 Terraform CLI 두 가지뿐이다. 중간에 거치는 계층(CloudFormation 등)이 없어서 오류를 추적하기 쉽다.
3. AWS provider에 OIDC Provider(`aws_iam_openid_connect_provider`), IAM Role과 Policy, SSM Document와 Parameter 리소스가 있어서 콘솔로 만든 운영 경로도 같은 방식으로 가져올 수 있다.
4. `aws_ssm_parameter`는 write-only 인자 `value_wo`를 지원한다(Terraform 1.11 이상). 이 값은 상태 파일에 저장되지 않는다.
5. ECS, EKS, Kubernetes, Helm에 쓸 수 있는 공식 문서와 예제가 많아서, 6주 동안 막혔을 때 참고할 자료를 찾기 쉽다.
6. GitHub Actions에서 실행할 때 기존 OIDC Provider에 plan과 apply용 IAM Role만 추가하면 된다.

**단점**

1. HCL을 처음부터 배워야 한다. 익숙한 Java를 쓸 수 없다.
2. 코드 생성 기능은 공식 문서에서 실험 기능으로 표시되어 있다. 속성이 복잡한 리소스는 잘못된 코드를 생성할 수 있어서 직접 고쳐야 한다.
3. `value`로 관리하는 `SecureString`은 상태 파일에 평문으로 저장된다. `value_wo`를 쓰지 않으면 상태 파일을 비밀값처럼 보호해야 한다.

> 출처
>
> - [Terraform: Generating configuration](https://developer.hashicorp.com/terraform/language/import/generating-configuration) — `-generate-config-out` 사용법, 실험 기능 표시, 복잡한 스키마의 한계
> - [Terraform: S3 backend](https://developer.hashicorp.com/terraform/language/backend/s3) — `use_lockfile` S3 자체 잠금 권장, DynamoDB 잠금 deprecated
> - [Terraform AWS provider: aws_ssm_parameter](https://github.com/hashicorp/terraform-provider-aws/blob/main/website/docs/r/ssm_parameter.html.markdown) — `SecureString` 값이 상태에 평문으로 저장된다는 주의, `value_wo`는 상태에 저장되지 않음(Terraform 1.11 이상)

### 2. AWS CDK (Java)

`cdk migrate --from-scan --language java`를 실행하면 CloudFormation IaC generator가 계정의 리소스를 스캔해서 템플릿을 만들고, CDK가 그 템플릿을 Java 앱으로 바꾼다. 배포할 때는 CDK가 CloudFormation 템플릿을 생성하고, CloudFormation 스택이 리소스를 관리한다.

**장점**

1. 익숙한 Java로 코드를 작성한다. V2에서는 ECS 같은 고수준 construct로 반복되는 설정을 줄일 수 있다.
2. 상태를 CloudFormation이 관리하므로 상태 저장소를 따로 만들 필요가 없다.

**단점**

1. `cdk migrate`는 공식 문서에 preview이자 실험 기능으로 표시되어 있다. 생성 결과는 저수준(L1) construct뿐이고, 가져온 리소스 전체가 스택 하나에 들어간다. 그래서 가져온 V1 코드는 Java 로직이라기보다 리소스 속성을 하나씩 나열한 긴 빌더 코드가 되며, Java가 익숙하다는 장점이 import 단계에서는 크게 작동하지 않는다.
2. 학습할 것이 CDK, CloudFormation, CDK CLI(Node.js 필요), `cdk bootstrap` 네 가지다. 오류가 나면 Java 코드, 생성된 템플릿, CloudFormation 이벤트를 차례로 확인해야 해서 처음 IaC를 쓰며 하루 안에 import를 끝내기에는 위험이 크다.
3. `cdk diff`는 배포된 템플릿과 비교한다. 콘솔에서 바뀐 실제 리소스를 확인하려면 `cdk drift`(CloudFormation drift 감지)를 따로 실행해야 하고, drift 감지를 지원하지 않는 리소스 유형도 있다.
4. CloudFormation의 `AWS::SSM::Parameter`는 `SecureString` 유형을 지원하지 않는다. 그래서 현재 Parameter Store의 비밀값은 CDK로 관리할 수 없고 별도 방식이 필요하다.

> 출처
>
> - [AWS CDK: Migrate existing resources](https://docs.aws.amazon.com/cdk/v2/guide/migrate.html) — preview 표시, L1 construct만 생성, 단일 스택
> - [AWS CDK: cdk migrate](https://docs.aws.amazon.com/cdk/v2/guide/ref-cli-cdk-migrate.html) — 실험 기능 표시, `--language java` 지원
> - [AWS CDK: cdk drift](https://docs.aws.amazon.com/cdk/v2/guide/ref-cli-cmd-drift.html) — CloudFormation drift 감지 사용, 지원하지 않는 리소스 존재
> - [CloudFormation: IaC generator](https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/generate-IaC.html) — Cloud Control API를 지원하는 리소스만 대상
> - [CloudFormation: AWS::SSM::Parameter](https://docs.aws.amazon.com/AWSCloudFormation/latest/TemplateReference/aws-resource-ssm-parameter.html) — "Parameters of type `SecureString` are not supported"

### 3. Pulumi (Java)

`pulumi import`로 리소스를 하나씩 또는 파일 목록으로 가져오면 Java 코드가 생성된다. `pulumi preview`로 실제 리소스와 비교한다. 상태는 Pulumi Cloud 무료 플랜(사용자 1명) 또는 직접 만든 S3 저장소에 둔다.

**장점**

1. Java로 작성하면서도 CloudFormation을 거치지 않고 리소스를 직접 관리한다.
2. 가져올 때 Java 코드를 생성해 주고, 가져온 리소스는 기본적으로 삭제 보호(`protect`)가 걸린다.

**단점**

1. Terraform이나 CDK에 비해 Java 예제와 한국어 자료가 적다. 처음 IaC를 쓰는 작업자가 6주 동안 ECS, EKS 문제를 풀 때 참고할 자료를 찾기 어렵다.
2. 팀원이 함께 보려면 Pulumi Cloud 유료 플랜이 필요하거나 S3 상태 저장소를 직접 운영해야 한다. 무료 플랜은 사용자 1명이다.
3. 비밀번호 같은 write-only 값은 생성된 코드에 빠지므로 직접 채워야 한다. 이 점은 다른 후보도 같다.

> 출처
>
> - [Pulumi: Importing resources](https://www.pulumi.com/docs/iac/guides/migration/import/) — Java 코드 생성, write-only 값 누락, 기본 protect
> - [Pulumi: Java](https://www.pulumi.com/docs/iac/languages-sdks/java/)
> - [Pulumi Pricing](https://www.pulumi.com/pricing/) — 무료 플랜은 사용자 1명(2026-10-07 확인)

### 상세 비교에서 제외한 후보

- **CloudFormation 직접 작성**: CDK가 결국 CloudFormation을 생성하므로, CDK의 단점(`SecureString` 미지원, drift 확인 방식)을 그대로 가지면서 Java의 장점은 없다.
- **OpenTofu**: Terraform에서 갈라져 나온 오픈소스 도구로, 사용법과 HCL이 거의 같고 상태 파일 암호화를 기본 지원한다. 하지만 이번 결정에 영향을 준 기준(import 방식, 자료의 양)에서 Terraform과 차이가 작거나 자료가 적은 쪽이라서 Terraform으로 정했다. 라이선스(Terraform은 BSL)가 문제가 되면 다시 검토한다. ([Infisical: Terraform vs OpenTofu](https://infisical.com/blog/terraform-vs-opentofu.md))

## Decision

**Terraform**을 사용한다.

### 선택 이유

| 기준 | Terraform | AWS CDK (Java) | Pulumi (Java) |
| --- | --- | --- | --- |
| 하루 안에 V1 import | 리소스별 `import` 블록과 코드 생성(실험 기능) | `cdk migrate --from-scan`(preview, 실험 기능) | 리소스별 `pulumi import` |
| 실제 리소스와 차이 확인 | `plan`이 실제 리소스를 직접 조회 | `cdk drift`로 따로 확인, 지원하지 않는 유형 있음 | `preview`가 실제 리소스를 조회 |
| 학습할 대상 | HCL, Terraform CLI | Java CDK, CloudFormation, CDK CLI, bootstrap | Pulumi 모델, Java SDK |
| `SecureString` 관리 | `value_wo`로 상태에 남기지 않음 | CloudFormation이 지원하지 않음 | 시크릿 암호화 지원 (이번 비교에서 상세 검증 안 함) |
| 6주 확장 자료 | 많음 | 많음 | Java 자료 적음 |

- 결정적인 이유는 **1단계 완료 조건**이다. Terraform은 import, 코드 생성, 실제 리소스와의 비교가 `plan` 하나로 이어진다. 그래서 오늘 안에 "변경 없음"까지 확인하는 흐름이 가장 짧다.
- 가장 강한 대안은 Java로 쓸 수 있는 CDK였다. 하지만 가져온 코드가 L1 속성을 나열한 형태라서 Java가 익숙하다는 장점이 import 단계에서는 크게 작동하지 않는다. 반면 CloudFormation이라는 계층이 하나 더 생겨서 처음 쓰는 작업자의 디버깅 부담이 커진다. 또 현재 운영 중인 Parameter Store `SecureString`을 관리할 수 없다.
- HCL은 대부분 리소스의 속성을 선언하는 문법이라서, 배워야 할 범위가 언어 하나를 새로 배우는 것보다 작다고 판단했다. 이 판단은 아직 직접 확인하지 않은 추정이다.
- 기존 GitHub OIDC 구조를 그대로 쓸 수 있어서, IaC를 CI에 연결해도 장기 자격증명을 새로 만들지 않는다.

## Consequences

### Positive

- 콘솔로 만든 서버, 네트워크, IAM, SSM 구성을 한 도구로 코드에 남길 수 있다.
- 콘솔에서 누군가 설정을 바꾸면 다음 `plan`에서 차이로 드러난다.
- V2 ECS와 이후 Kubernetes 단계까지 같은 도구와 같은 상태 저장소를 이어서 쓸 수 있다.

### Negative

- HCL과 Terraform의 상태 개념(state, import, plan)을 처음부터 배워야 한다.
- 코드 생성 결과를 사람이 검토하고 고쳐야 한다. 생성된 코드를 그대로 쓰면 불필요한 속성이 남거나 `plan`에서 변경이 생길 수 있다.
- 상태 파일을 보관할 S3 버킷이 필요하다. 이 버킷은 처음에 콘솔이나 CLI로 만들어야 한다. 상태 파일에는 리소스 정보가 들어가므로 접근 권한과 암호화를 제한해야 한다.
- Parameter Store 비밀값을 `value`로 관리하면 상태 파일에 평문으로 남는다. 그래서 값의 관리 방식은 후속 결정으로 미룬다.

### 후속 결정과 검증

- **최소 검증 (미실행)**: 보안 그룹 한 개를 `import` 블록과 `-generate-config-out`으로 가져온 뒤, 생성된 코드로 `terraform plan`을 실행해서 "No changes"가 나오는지 확인한다. 이 결과로 오늘 안에 나머지 V1 리소스를 가져올 수 있을지 판단한다. 이 ADR을 작성한 세션에는 AWS 자격증명이 없어서 V1 리소스 목록과 개수를 직접 확인하지 못했다.
- **Parameter Store 값 관리 (미정)**: 다음 중 하나를 정한다. (1) 파라미터 값은 지금처럼 `push-params.sh`로 관리하고 Terraform에서는 제외한다. (2) Terraform으로 이름과 유형만 관리하고 값은 `value_wo`로 넣는다. 팀원이 환경변수를 함께 다루는 방식도 이 결정에서 함께 정한다.
- **GitHub Actions에서 Terraform 실행 (2단계)**: 기존 OIDC Provider에 plan용과 apply용 IAM Role을 따로 추가할지 정한다.

## Revisit When

- 1단계 최소 검증에서 코드 생성 결과로 `plan` "No changes"를 반복해서 얻지 못해 import 일정이 지켜지지 않을 때
- 팀원이 IaC 코드를 직접 함께 수정하게 되어, 팀 전체가 쓰는 언어(Java 등)가 HCL보다 중요해질 때
- Terraform의 BSL 라이선스나 IBM 인수 이후의 정책 변경이 프로젝트 사용에 영향을 줄 때 (OpenTofu로 전환 검토)
- Kubernetes 단계에서 클러스터 내부 리소스 관리 방식(Helm, Argo CD 등)을 정할 때, Terraform이 담당할 범위를 다시 나눈다
