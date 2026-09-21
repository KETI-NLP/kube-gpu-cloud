# v0.90 제품 API·worker·HTTPS CPU 클러스터 시험 범위

2026-09-21, 기반 e76c6c6. 사용자가 허용한 test cluster 개발·CPU 시험 범위에서 새 전용 scope만 사용한다. 개발 호스트 san-Precision-5820-Tower의 cluster 경로 주소는 읽기로 확인한 10.1.92.1이다. workstation1·spark-6bd6은 기존 UID 일치, Ready/압력 없음/uncordoned이며 workstation2 control-plane은 cordoned다. `preflight.json`을 보존한다. 디스크 복구 완료 여부는 주장하지 않는다.

한 run의 bootstrap은 namespace3, ResourceQuota3, SA3, Queue1, TLS Secret2, Pod3, Role2/RoleBinding2, ClusterRole1/Binding1, NetworkPolicy4로 **25객체**다. 이후 제품 API/worker가 LWS1개와 controller 하위 객체를 생성한다. engine2Pod 각각250m/256Mi, gateway500m/768Mi, frontend와 negative 각50m/128Mi로 합계CPU1100m/1536Mi, GPU0이다. engine 예약240초+시작창30초와 기존 독립 실행 guard, bootstrap Pod activeDeadlineSeconds900초를 사용한다. namespace quota도 위 한도를 강제한다. 기존 캐시 digest만 사용하며 imagePullPolicy Never/bootstrap, engine digest 현재 캐시를 확인한다. GPU/PVC/hostPath/호스트 수리/기존 controller 변경은 없다.

Python server/contracts/evidence/SDK와 현재 설치된 전이 의존성만 RECORD 목록으로 offline tar를 만든다. SHA256를 고정해 새로 만든 소유 Pod에 stdin으로 전달하고 `/tmp/product`에만 풀며, 3.12 interpreter를 확인한다. Pod는 nonroot65532·readOnlyRootFilesystem·capabilities drop ALL·token automount false다. 이미지/호스트에 패키지를 설치하지 않는다. `kubectl exec`는 bootstrap 파일 전송과 frontend 실행에만 사용하며 API·DB·엔진의 네트워크 요청을 터널링하지 않는다.

새 PostgreSQL은 개발 호스트 `/tmp/gp-serving-composition-*`에서만 생성한다. 기존35DB를 시작/migrate하지 않는다. 새 TLS 인증서, SCRAM 비밀번호, 비-superuser platform_api 역할을 만든다. 내장 pgserver는 TLS 미지원이라 PostgreSQL은 private Unix 소켓만 열고, 시험용 SSLRequest TLS 종단이 개발 호스트10.1.92.1의 동적 전용 포트에서만 listen한다. gateway Pod IP 및 실행 노드 workstation1 주소만 허용하고 평문 startup은 거절한다. Unix 소켓도 모든 역할에 SCRAM을 요구하며, bootstrap postgres 비밀번호와 API 비밀번호는 서로 다르다. DB 연결은 literal hostaddr+TLS 이름+CA pin+verify-full·gssencmode=disable, API는8443의 새 TLS 인증서, Kubernetes는 기존 직접주소/CA pin을 사용한다. 실행 후 새 DB를 정지·임시 디렉터리 회수한다. 시험 결과와 DB 상태 요약은 보존한다.

engine namespace에만 기존 LWS webhook 선택 라벨 `gpu-platform.dev/serving-test=true`를 붙인다. 기존 webhook selector/설정은 수정하지 않는다. operator kubeconfig는 bootstrap/진단/UID 정리만 담당한다. gateway에는 새 짧은 SA token만 제공하며 새 engine namespace의 LWS get/create/delete와 지정 객체 조회, gateway namespace 읽기 및 지정 API TLS Secret 조회, 고정 controller/webhook/node/namespace/DNS/Queue GET만 허용한다. API 사용자/운영자 token·DB 비밀번호·executor token은 private 파일과 stdin으로만 전달한다. Pod spec/출력/공개 증거에 값이 남지 않아야 한다.

새 control gateway 정책은 literal frontend Pod IP/32→API8443 ingress, gateway→고정 DB IP/포트와 Kubernetes IP6443, 기존 engine leader8080·DNS egress만 허용한다. frontend namespace egress는 gateway8443 하나다. 다른 frontend Pod의 TCP 접속은 timeout4회·연결0이어야 한다. engine namespace의 기존 group peers/DNS·gateway→leader 규칙은 유지한다. 승인 정책의 완전한 집합/UID와 API TLS Secret UID·버전/CA를 route 등록·현재 호출 전에 재확인한다.

sum/squares는 별도 scope에서 순차 시행한다. 실제 TLS API를 통해 draft→reserve→prepare→route→start→backend→invoke→stop을 수행하고 결과20/60, 양 Pod UID/노드, 단일 invocation journal/replay, API404 이후 Unknown hold·Charge0을 대조한다. 자동 Credit 정산/전체 반환은 수용 대상이 아니다. catalog는 기존 시작 시 snapshot이므로 승인 프로필 준비 후와 실행 UID 확보 후 API/worker 자식 프로세스를 재시작한다. Pod 재시작과 hot reload 수용으로 간주하지 않는다.

생성 이름/UID journal과 실패 로그를 남긴다. bootstrap은 UID 조건부 역순 삭제하되 Queue는 namespace 회수 이후 삭제한다. 25객체의 사후404, executor401, controller4/webhook2 UID/설정 보존을 확인한다. 미확인 생성/정리는 성공으로 처리하지 않는다. 실패 원인을 해결한 재시험은 새 scope를 사용한다.

첫 run은 native DB TLS 시작에서 실패하고 생성15객체를 모두 정리했다. native TLS 미지원은 별도 새 Unix fixture에서 재현한다. 대체 TLS 종단은 시험 전용이며 운영 PostgreSQL 제품 기능이 아니다. 네트워크 TLS version/cipher는 종단에서 증거화하고, PostgreSQL `pg_stat_ssl=false`는 내부 Unix 연결이라는 사실을 별도 기록한다. 잘못된 비밀번호/hostname/평문 거부를 실제 로컬 PostgreSQL wire 시험으로 확인한다. [PostgreSQL SSL 흐름](https://www.postgresql.org/docs/current/protocol-flow.html#PROTOCOL-FLOW-SSL)과 [메시지 형식](https://www.postgresql.org/docs/current/protocol-message-formats.html)을 따른다.
