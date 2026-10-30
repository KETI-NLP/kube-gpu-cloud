# 같은 설치의 실제 실행영역 생성·제한 worker 재확인

2026-10-30 · 기준 `84696325` · v0.829 후속 / schema066 유지.
[검증](../evidence/operating-user-scope-acceptance-2026-10-30.json) ·
[원래 계획](operating-user-lws-foundation.md) · [현재 상태](status.md).

## 실제 수용 범위

직전 목표 turn은 실제 정책/초안/계획과 구현/시험을 완료한 진척이었다.
이번에는 그 **같은 scope `888ee4ce-dc85-4d2f-b87e-89210b0b9a2b`**를 실제로 생성했다.
`run_release_pilot_scope_operator.py`의 원래 prepare→execute→verify를 사용했고,
새 권위/임의 SQL/개인 회계기로 원래 command journal을 우회하지 않았다.

최초 생성과 상시 복구 worker는 같은 command를 잡을 수 있다. 현재 Planned1·active command/group0을 확인한 뒤
새 v0829 설치의 `gpu-platform-serving-scope-worker` **하나만** UID/RV CAS로 replica1→0 전환했다.
공식 installed `gpuctl serving scope-apply --revision 1`로 원래 계획을 enqueue하고,
공식 owner 도구가 scope의 namespace/quota/LimitRange/default-deny/두 SA/제한 Role·Binding/Volcano Queue/identity ClusterRole·Binding을 생성했다.
owner receipt는 **GET12/POST11/DELETE0·12turn·Done/Ready3/accepted**다.
namespace는 `gpu-platform-p-bcaf287b-888ee4cedc85`, UID `681c44a9-272d-4669-b0c2-952699d50746`다.
이 Ready는 실행영역의 객체 소유/형태 확인이며 GPU 배치·할당/반환 증명이 아니다.

worker는 같은 Deployment UID/원래 spec/replica1로 복구·Ready1을 확인했다.
Deployment generation은1→2→3, worker Pod만 새 UID/모든 container Ready/restart0이다.
API와 나머지 두 worker의 UID/generation/이미지/Ready, 두 node/helper UID/boot는 유지했다.
실행영역/RBAC 검사는 이후 이 승인된 generation3을 기준으로 하며 옛 generation1을 강요해 재설치하지 않는다.
현재 metadata와 새 worker Pod pin은 비공개 `restore-current.json`/`worker-own-final-Pod.json`에 있다.

기존 `worker-access` 및 `scope_worker_reconcile_access.py prepare→execute`로 named RBAC4를 설치했다.
scope-provisioner SA에 **해당 scope11객체 GET/DELETE와 kube-system GET만** 부여했다.
worker에 namespace/RBAC CREATE·Secret read·Pod exec·node patch나 범용 관리 권한은 주지 않았다.
설치 도구 POST4/DELETE0·원래 scope/worker/spec/UID 재검사를 확인했다.

실제 복구된 worker Pod 안의 자기 projected token으로 SSR1과 최종 SSAR10을 수행했다.
지정 scope/cluster identity GET 및 자기 namespace DELETE 등4허용,
namespace CREATE/다른 pilot DELETE/ClusterRole CREATE/Secret GET/node PATCH/Pod exec6거절을 확인했다.
Pod exec는 resource=`pods`, subresource=`exec`로 구분했다. token은 Pod 밖으로 출력/전달하지 않았다.
앞선 예비 SSAR batch는 최종 수에 더하지 않는다. SSAR 자체가 GPU fence·자원 반환 권위는 아니다.

공식 `serving scope-reconcile --revision 3`을 같은 installed CLI로 enqueue한 뒤 실제 상시 worker가 처리해 **Ready5**가 됐다.
11객체의 create_attempts는 각각1·원래 UID 그대로이며 별도 관리자 읽기로 scope11+RBAC4의 현재 UID/기존 계약 검증을 대조했다.
실행 namespace에 Pod/LWS0·사용자 Draft1/정책2·quota/Credit은 동일·예약/hold/GPU/NRI/S1/정산/claim0이다.
정상 scope command/이력/감사 DB 쓰기는 발생했지만 수동 SQL·Unknown 해제·새 source/epoch/키·host/driver 변경은 없다.
scope TTL의 미래 삭제/철회 장애나 실제 GPU Unknown 복구까지 이번 시험으로 수용했다고 표시하지 않는다.

## 원래 자격·유지보수 실패와 복구

같은 시험 issuer의1시간 임시 자격과 기존 `gp_serving_scope_worker` 역할만 사용했다.
DB는 원래 Pod UID를 확인한 loopback 전달·원래 hostname/CA·`verify-full` TLS다.
관리자 kubeconfig는 공식 owner의 로컬 FD/UDS에서만 사용·Pod로 전달하지 않았다.
자기 임시 token2/DSN8파일을 inode 확인 후 정리·원래 bundle 자격과 실제15객체는 보존했다.

연결 종료 시 RKE2 port-forward가 terminal1로 끝나는 것을 확인했다. 확인 없이 재시작하거나 DB 변경을 재전송하지 않았다.
각 공식 단계에 별도 자기 전달을 열고 원래 프로세스 핸들로 종료했다. DB ready() 반환/로컬 함수 이름 오류는 읽기 단계에서 보정했다.
Scale API는 replica0을 `spec:{}`로 생략한다. 첫 pause PATCH는 성공했지만 로컬 응답 단언이 중단됐다.
같은 UID/generation/spec의0을 읽어 확인했으며 pause PATCH를 반복하지 않았다.
첫 restore의 `/spec/replicas` test는 필드 부재로 서버에서 원자 거절됐다.
효과0/같은 generation2를 확인한 뒤 UID/RV/전체 Scale spec CAS와 add로 원래1을 복구했다.
상대 owner directory 거절·서로 다른 scope/RBAC 검증기 선택도 기존 절대 경로/각 계약의 원래 검증기로 보정했다.
모든 최초 입력/응답은 보존했고 실패를 실제 통과나 GPU 반환으로 합산하지 않았다.

## 시험·보존·다음

같은4556 source SHA의 `test_serving_scope_provisioning.py`, `test_serving_scope_resource_contract.py`,
`test_serving_scope_operator.py` 전체3파일 **64수집/64실행/64통과**다.
기존 실패/응답 유실/경쟁/CAS/재시작/UID 정리/Unknown 보존을 포함·신규0·실패/오류/skip0·경고2·새TMP PG 종료다.
실제 cluster 양성은 이 로컬 TEST와 별도로 위 실제 결과만 인정한다.
실제 installed gpuctl12exit0·owner CLI5exit0/로컬 verify1은 pytest 수에 더하지 않는다.
전체32,529는 직전 수집 이력·이번 전체 수집/전수 실행0·제품/script/TEST 변경0이다.
927/`18c45577` host·927/`41b8353f` 중앙·SQL001..066/uv.lock·원본11/동결45 유지·보존35DB 미접촉이다.
감사153참조 SHA는 `995b52c8391a565e6464f13c959932f8fbc4d65bafebc00f796bc4651087495b`다.

**다음 P1-O3/R2:** 같은 Ready5 scope/Draft1/정책2/source4 revision2를 재사용한다.
현재 의존성 UID를 고정해 기존 canonical route RBAC·placement와 제한 executor 경로를 연결하고,
원래 두 host bootstrap/FD custody·grant 전 운영 policy/pin·NRI를 준비한 뒤 실제 GPU/LWS를 실행한다.
같은 두 S1/raw/archive/headACK/current·유실/재전송/재시작·독립 심사·기존 원자 정산/정산 뒤 claim·지원 다중노드→
동일P2 사용자/제한 자격/복구→P3 배포/장애/복구/RPO-RTO/RC·최종 고정 전수다. 첫 배포판 미완료다.
