# v0.225 NRI S1 actual secure import와 CPU smoke

2026-09-28 KST. [현재 상태](status.md),
[검증 기록](../evidence/nri-s1-actual-import-v0225-2026-09-28.json),
[남은 티켓](../handoff/sol-development/04-remaining-work.md)을 함께 본다.

## 범위와 승인

사용자가 Rancher machine/registration credential 회전 완료를 알리고, 격리 pilot의 임시 Secret server dry-run/생성,
ConfigMap·Secret·NetworkPolicy·import Pod, 개발 host `10.1.92.1:18766` TLS 전송, `workstation1` containerd import,
ref/content 확인, CPU smoke와 알려진 UID 조건부 정리를 승인했다. 회전 완료는 **운영자 진술**이며 kubeconfig나 cluster
API로 독립 검증한 사실로 승격하지 않는다. runtime restart, old image/content GC, NRI socket 등록·권한 변경, GPU workload,
managed DB와 중앙 회계 변경은 승인 범위 밖이라 수행하지 않았다.

새 private `/tmp` 경로의 mode0600 kubeconfig와 materialized CA/token만 사용했다. current subject `user-25cp2`, cluster·두
namespace·`workstation1` UID/boot, helper UID/imageID와 현재 권한을 각 mutation 경계에서 다시 확인했다. bearer, token,
private key와 그 hash는 stdout·문서·Git에 기록하지 않았다.

## 실제 import와 발견한 호환성

실제 API server와 CNI/containerd 경로에서 다음 차이를 발견해 계약·구현·회귀시험을 함께 수정했다.

- API server가 빈 `ingress: []`를 생략하므로 `policyTypes: [Ingress, Egress]`로 deny-ingress 의미를 유지하면서 계획의
  불필요한 empty slice를 제거했다.
- BusyBox `wget`의 TLS helper가 명시 port를 IP 검증 값에 포함해 실패했다. import Pod는 `/usr/bin/openssl s_client`의
  pinned CA와 `-verify_ip`를 사용해 직접 bounded HTTP GET/ACK를 교환한다. artifact byte 수와 gzip/tar SHA 검사는 그대로다.
- CNI를 지난 실제 source가 node IP일 수 있어 transfer server allowlist에 승인된 exact node IP와 node PodCIDR만 사용했다.
- Docker archive의 `RepoTags`가 null이므로 `ctr images import --index-name`으로 완전한
  `docker.io/library/gpu-platform-nri-s1:local-v0206-socket-lease` ref를 원자적으로 만든다.
- Kubernetes/CNI가 추가한 annotation·label과 API가 생략한 false PodSpec boolean은 planned subset/default로만 수용한다.
  `hostIPC/hostNetwork/hostPID=true`, spec 보안 변경, helper UID/imageID 변경은 계속 거부한다.
- DELETE 응답 직후 inventory GET 사이에서 객체가 사라지는 정상 경쟁은 같은 UID의 pending absence로 처리하며, 다음
  event-head CAS 호출이 부재를 저널링한다. replacement나 node/GPU 반환으로 추정하지 않는다.
- TLS accept polling 250ms와 connection I/O timeout을 분리했다. handshake 실패 로그는 peer IP·예외 종류만 남기고
  request/header/credential은 남기지 않는다.

최종 plan `752520a5…fb9`는 server-side dry-run 4/4를 통과했다. TLS bearer+CA 전송은 정확히 78,337,830 byte와
SHA `b71795f1…20b`를 한 번 내려받아 durable ACK를 남겼다. import Pod는 exit0/restart0와 exact completion marker로
종료했다. 기존 NVIDIA toolkit helper의 read-only `/host` exec로 node ref와 OCI index manifest
`sha256:d6df6acf…e381`, current-platform content ready를 검증했다.

중간 실패 attempt는 각각 fresh credential/plan/attempt를 사용했고 같은 POST를 unknown 상태에서 재전송하지 않았다.
실제 lifecycle 6회가 만든 임시 객체 24개는 모두 journal UID precondition으로 정리됐다. 실패 경로도 물리 GPU 반환,
allocation/fence, Credit 또는 slot 해제 근거로 사용하지 않는다.

## 실제 CPU smoke와 정리

qualified ref, config imageID, manifest digest, node UID/boot에 묶인 non-root UID/GID10001, read-only root, cap-drop,
privileged false, token false, hostPath/GPU 0 Pod를 trial namespace에 server dry-run 후 생성했다. 첫 Pod는 실제로
Succeeded했지만 API default field를 strict validator가 거부해 create response UID가 저널에 남지 않은 unknown attempt가
됐다. 이를 성공으로 승격하지 않고 exact planned object와 관측 UID를 다시 대조한 뒤 UID precondition으로 삭제·부재를
별도 감사 기록에 남겼다.

새 attempt `59bd73c3-7987-4fc7-9b92-e614c7e64a18`은 create/current→terminal/log→delete/absence 전 과정을 불변
SQLite hash chain과 event-head CAS로 완료했다. Pod UID `2ff9ca4d-6ed2-47fe-a455-eeb337e51afb`는 Succeeded, exit0,
restart0, reason Completed, exact config imageID, 단일 marker였고 최종 smoke receipt SHA는
`066adcb3…f245`다.

최종 import Pod·NetworkPolicy·Secret·ConfigMap도 역순 UID cleanup하고 정확한 다섯 Kubernetes 이름의 부재를 확인했다.
`workstation1`의 qualified ref/content는 정리 뒤에도 current/ready이고 node image GC는 하지 않았다. 개발 host 18766
listener와 transfer process는 남지 않았다. private kubeconfig/CA/token/certificate/key/bearer/plan/journal 경로는 증거
요약과 hash를 고정한 뒤 삭제한다.

## 검증 범위와 다음 티켓

관련 7개 테스트 파일 **129/129 통과**, 실패·오류·건너뜀0, 기존 deprecation 경고2다. 현재 전체는 **5,077건을
수집만** 했고 최신 전체 실행은 v0.224의 5,070/5,070이다. 변경 파일 Ruff/format과 compileall도 통과했다. 기존35DB,
managed DB, 원장·Credit에는 접촉하지 않았다.

이 결과는 actual node import와 non-GPU/no-hostPath CPU 실행의 수용이다. H200은 필요하지 않았고 현재 GPU의 모델이나
GPU 실행·NRI callback·socket lease·독립 allocation/fence/전체 반환은 검증하지 않았다. 따라서 P1-O3/V1/V2는 완료가
아니다. 다음 티켓은 새 user LWS/source identity를 별도 승인된 NRI socket lease에 연결해 durable raw/head/ACK·Gap·
재전송·restart를 실제로 관측하고, 그 적격 증거만 기존 중앙 usage/release·원장·Credit bridge에 통과시키는 것이다.
GPU 종류와 무관한 source/CPU 부분을 먼저 수행하고, 현재 사용 가능한 GPU에서 P1-V2를 별도 수용한다.
