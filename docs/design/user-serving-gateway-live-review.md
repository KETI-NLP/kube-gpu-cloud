# v0.88 CPU gateway NetworkPolicy·TLS 시험 범위

2026-09-21, 기반 c38341c. 사용자가 허용한 테스트 클러스터 개발/CPU 시험 범위에서 새 전용 scope만 사용한다. 기존 controller 설치·설정, GPU, PVC/host filesystem, 보존35DB를 변경하지 않는다.

대상은 UID가 기존 기록과 같은 workstation1(amd64)·spark-6bd6(arm64)다. 2026-09-21 사전 읽기에서 두 worker 모두 Ready, Disk/Memory/PIDPressure=False, uncordoned다. workstation2는 control-plane/etcd·cordoned이며 실행 대상이 아니다. 개발 호스트 san-Precision-5820-Tower와 실행 클러스터를 구별한다. 호스트 디스크 수리를 확인했다는 뜻은 아니다.

각 시험은 새 engine/gateway/negative namespace3개, Queue1개, ServiceAccount4개, ResourceQuota1개, NetworkPolicy4개, Role2개/RoleBinding2개, ClusterRole1개/Binding1개, immutable TLS Secret1개, CPU caller Pod3개로 bootstrap23객체를 생성한다. 사용자 LWS1개 및 controller 생성 하위 객체는 해당 scope에만 생성한다. 이미지들은 기존 캐시 digest를 읽기로 확인하며 설치/다운로드를 요청하지 않는다.

양 engine은 각각 CPU250m/256Mi·GPU0, caller3개는 각각25m/96Mi·GPU0이다. 합계575m/800Mi, 실행 노드2개다. engine absolute guard150초, caller native activeDeadlineSeconds220초이며 결과를 확인한 뒤 바로 정리한다. sum/squares 두 변형을 별도 scope에서 순차 실행한다. 실패 시 결과/진단/정리를 기록하고 해결 후 새 scope로 재검증한다.

CA/서버 key는 새 시험 디렉터리에 생성하며 key0600, engine namespace의 immutable Secret UID/resourceVersion·CA hash를 고정한다. key는 leader에만 readonly0440으로 mount하고 worker/caller에는 전달하지 않는다. gateway와 negative Pod에는 공개 CA만 제공한다. caller ServiceAccount는 token automount=false이며 Kubernetes API 권한을 부여하지 않는다. executor만 기존 launch 권한에 gateway namespace의 제한 조회와 지정 TLS Secret GET을 추가한다. operator kubeconfig는 bootstrap/증거 수집/정리용이며 workload에 전달하지 않는다.

검증 경로는 gateway namespace+Pod label의 교집합에서 정확한 leader TCP8080으로 향하는 ingress다. engine은 같은 group 통신·DNS egress만 유지한다. caller namespace는 leader TCP8080·고정 DNS로만 egress하며 ingress는 닫는다. 동일 namespace의 틀린 label과 다른 namespace의 복제 label은 실제 엔진 포트에 접속할 수 없어야 한다. 성공 호출은 TLS DNS 신원을 검증하고 입력 [1,2,3,4]를 두 노드에서 계산해20/60을 반환해야 한다. 이 시험은 제품 compiler/runtime 및 네트워크·TLS의 실제 검증이며 **전체 플랫폼 API→등록→start 여정·OIDC 실제 SSO·GPU 모델·Credit 정산 수용은 아니다.**

모든 생성은 이름/UID journal을 남기고 UID 조건부로 삭제한다. LWS 삭제 후 bootstrap을 역순 정리하고404/남은 객체 목록 및 executor401을 확인한다. 생성 응답 유실이나 cleanup 미확인은 성공으로 처리하지 않는다. 과거 DB는 시작/migrate하지 않고 새 persistent DB도 만들지 않는다.
