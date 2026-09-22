# v0.120 control TLS worker DB 선택·실제 CPU 재검증

2026-09-22. [현재 상태](status.md) · [검증 기록](../evidence/pilot-serving-worker-control-live-2026-09-22.json).
P1-V1의 독립 allocation/fence·정산 전체 수용이나 P2-D1 운영 설치 수용은 아니다.

## 실패 원인과 수정

최신 소스의 GPU 0 CPU 전용 live scope에서 API는 `serving_control_tls`의 고정 DB peer를 사용해 시작했지만,
`user-serving-worker` 진입점은 `config["database_url"]`을 무조건 읽었다. control TLS 구성은 보안상 독립
`database_url`을 금지하므로 worker가 `KeyError`로 즉시 종료됐고 group은 `Pending`에 머물렀다.
이 첫 실행은 `prepared` 후 `Submitted` 대기에서 실패했으며 새 25객체는 전부 UID 조건으로 정리됐다.

`_user_serving_worker_context`는 control TLS가 명시된 worker에서 기존 `ServingControlTLS.load`의 CA·TLS·
Kubernetes transport pin 검사를 재사용해 DB URL을 파생한다. 별도 `database_url`·`gateway_tls`을 함께 주면
catalog/DB를 열기 전에 거절한다. 파생 DB를 연 뒤 같은 control binding을 catalog에 고정하고, worker의
기존 `RegisteredUserLwsRuntime`·중앙 UoW를 사용한다. pin/DB 열기 실패는 열린 catalog를 닫는다.
기존 local `database_url` 모드는 유지하며 catalog 오류에서는 DB를 닫는다. 새 SQL·회계기·권한 완화는 없다.

이 control gateway는 시험용 API/worker가 같은 새 Pod의 private 파일을 공유하는 기존 개발 구성이다.
운영 pilot의 process별 계정·자격 분리와 managed DB/TLS를 이 수정으로 수용하지 않는다.

## 실제 CPU scope의 범위

명시 test cluster에서 node UID 두 개와 Ready/무압력/스케줄 가능, 캐시된 amd64/arm64 CPU probe image,
개발 호스트의 기존 고정 DB 주소, controller/webhook 생성 기록을 읽기 전용으로 대조했다. 기존 승인된 CPU
scope 안에서만 새 namespace3·Quota3·SA3·Queue1·TLS Secret2·Pod3·Role/Binding 각2·ClusterRole/
Binding 각1·NetworkPolicy4의 최대 25 bootstrap 객체와 LWS1개를 생성했다. GPU 요청0, PVC/hostPath/
node/operator 기존 설정 변경0이다. 새 `/tmp` PostgreSQL과 시험용 TLS 종단을 사용하고 기존 보존35DB는
시작하지 않았다. 원시 결과·private key·credential은 Git 제외 `.local/workloads-v120/`에 남긴다.

첫 실패 뒤 새 소스 bundle과 새 scope로 sum 정상 여정, 이어 다른 새 scope로 squares와 rank-1 장애 여정을
실행했다. 두 실행은 실제 API/worker·HTTPS 경로에서 각각 사용자 결과20/60, 양 rank Pod graph,
frontend 외부 부정, stop 뒤 Unknown hold·Charge posting0을 확인했다. 장애 실행은 rank-1 종료와 독립
health 거절도 확인했다. 두 scope 모두 bootstrap 생성25/정리25·잔여0, executor401,
controller4/webhook2 UID/spec 불변을 확인했다. API404/Pod 삭제는 GPU 물리 반환·fence 증거로 사용하지 않는다.

이는 최신 코드의 실제 CPU 사용자 여정 회귀를 복구한 결과지만, NRI observer S1 설치/원문·독립
allocation/deadline/fence/전체 반환이 없으므로 P1-O3 적격 정산과 P1-V1 전체 완료는 여전히 열려 있다.
P1-V2 실제 두 노드 GPU 사용자 모델과 P2-D1 managed DB/host 복원·P3-RC도 별개다.
