# 사용자 LWS의 지정 CRI 실행기 선택

2026-10-05 KST, v0.299, 기준 `1e7438f`, DB schema062. 기존 사용자 LWS는 CRI의 기본 실행기를 사용했고,
v0.298의 별도 native factory와 실제 Kubernetes 실행을 연결하지 않았다. 이번에는 원래 운영자 placement와
불변 runtime binding에 RuntimeClass 신원을 고정하고 양 rank의 CRI 선택으로 연결했다. 실행기를 자동 설치하거나
기존 Pod 옆에 별도 runc를 만들지 않는다. 실제 native 집행과 GPU 반환 수용은 여전히 미완료다.

[검증 기록](../evidence/user-lws-cri-routing-v0299-2026-10-05.json)은 실제 pilot 읽기, 로컬 DB/API,
합성 Kubernetes 객체와 upstream 라이브러리 시험을 구분한다.

## 연결 계약과 실패 처리

`WorkloadBinding.runtime_class`는 `user-serving-runtime-class-v1`의 object name/UID와 handler를 고정한다.
이 선택은 사용자 draft의 임의 명령이나 권한 bool이 아니라 원래 운영자 placement 승인·CAS·불변 이력·runtime
digest에 포함된다. 같은 group의 양 Pod template에 `runtimeClassName`을 넣고 원래 manifest digest에 반영한다.
기존 중앙 usage/release·원장·Credit, source, native journal과 bootstrap 구현은 변경하지 않는다.

placement resolver는 고정 cluster transport로 RuntimeClass를 읽고 name/UID/handler·삭제 여부·cluster scope를
대조한다. worker는 동일 객체를 현재 검사하고 양 template의 class가 binding과 일치하는지도 검사한다.
다른 handler를 넣거나 선택을 지운 manifest를 다시 hash해도 거절한다. 생성 직전의 이름 조회 뒤 class를 다시
읽고 시작 기한을 다시 검사한다. 404/403/503·객체 교체·불일치 때 기본 runc로 fallback하거나 POST를 재시도하지 않는다.
이 추가 GET은 조회 중 교체를 발견하는 검사이지 GET과 Kubernetes POST 사이의 분산 원자 fence가 아니다.

첫 scoped class는 추가 `overhead`와 `scheduling`이 없는 범위다. 비어 있거나 생략된 값은 허용하고 내용이 있거나
null인 값은 거절한다. 이 둘은 자원과 배치 의미를 바꾸므로 승인된 기존 quota/두 rank 계획에 몰래 더하지 않는다.
metadata labels나 resourceVersion만 바뀌었다고 신원을 철회하지 않으며 UID/handler와 실행 의미를 검사한다.
[Kubernetes RuntimeClass 계약](https://kubernetes.io/docs/concepts/containers/runtime-class/)의 선택 기능을 사용하되
name/UID/handler 일치만으로 노드의 실제 binary·독점 allocation·독립 기한·fence를 인증하지 않는다.

pin이 없는 기존 binding은 필드를 직렬화하지 않아 원래 bytes와 manifest가 유지된다. 하지만 이것은 첫 배포판의
물리 권위 경계를 통과했다는 뜻이 아니다. 새 scoped native 배포에는 검증된 전용 class와 실제 집행기를 함께 공급해야
한다. 새 pin의 구형 reader 전방 호환이나 downgrade 수용은 주장하지 않는다. 현재 batch/torchrun compiler는 이
serving pin을 조용히 무시하지 않고 명시적으로 거절한다.

원래 registry에서 worker를 재기동해도 pin을 보존한다. 발행 후 class 교체·생성 응답 유실은 기존 Unknown 경로에
남으며 새 journal·route·generation으로 우회하거나 hold를 환급하지 않는다. 이미 소유한 LWS의 UID 조건부 정리는
사라진 launch class 때문에 차단하지 않는다. 삭제 성공이나 ApiAbsent는 물리 반환·정산 증거가 아니다.

## NRI 관측과 native 실행 차단의 분리

[containerd 2.2.3의 CRI Start](https://github.com/containerd/containerd/blob/v2.2.3/internal/cri/server/container_start.go)는
task 생성 뒤 NRI Start callback을 호출하고 이어 native task를 시작한다. 그러나
[NRI 0.11의 plugin 오류 처리](https://github.com/containerd/nri/blob/v0.11.0/pkg/adaptation/plugin.go)는 callback의
deadline/closed 오류를 plugin 제거와 성공 반환으로 처리하는 경로를 갖는다. 이를 독립 fail-closed 실행기로 채택하지 않는다.

[기존 Go oracle의 새 회귀 시험](../../scripts/nri_oracle/control_test.go)은 수정하지 않은 NRI 0.11 adaptation과
default validator를 실행한다. callback 자체는 주입된 builtin fixture이며 실제 containerd daemon이나 pilot socket을
사용하지 않는다. 등록 누락/validator, Create timeout·closed·명시 거절, Start timeout·closed·명시 거절의 8개 경우를
검사한다. 통과는 unsafe upstream 동작의 재현이지 안전한 실행 차단의 수용이 아니다. actual wire timeout이나 실제
GPU 재실행은 이번에 시험하지 않았다.

특히 Create 중 timeout이어도 consulted-plugin 목록 때문에 required annotation만으로는 차단되지 않는 경우와,
검증된 Create 뒤 Start callback이 끊기면 허용되는 경우를 재현했다.
[같은 계열의 upstream 보고](https://github.com/containerd/nri/issues/316)는 참고 자료다. 해당 이슈를 읽었다는 사실만으로
현재 RKE2 fork의 실제 장애를 수용하거나 증명하지 않는다. global required_plugins 추가는 static Pod 등에도 영향을
주므로 임시 해결책으로 적용하지 않았다. 기존 read-only NRI source와 원래 Gap은 그대로 보존한다.

## 실제 pilot 확인과 다음 구현

현재 승인된 클러스터의 exact UID·node UID/boot·Ready·기존 helper UID/이미지/RO mount를 전후 대조했다.
두 node의 containerd는 `2.2.3-k3s1`, 현재 제품 deployment 이미지는 v0.259이며 API/worker는 각각 ready1이다.
이 readiness로 제품 API 인증·schema·source head를 재조회했다고 주장하지 않는다. RuntimeClass 5개를 읽었지만
전용 gpu-platform handler class는 없었다.

기존 RO helper에서 비밀을 제외한 containerd v3 설정만 읽었다. 두 config의 SHA는 같고 runc/NVIDIA handler 선언이
있지만 NRI table은 원문에 생략돼 있다. import/default·active daemon의 합성 결과는 이번에 확인하지 않았으므로
NRI나 validator가 꺼졌다고 결론내리지 않는다. host/runtime/config/helper/GPU/Secret/DB/회계 변경은 없다.

다음 P1-O3는 이 class가 선택하는 **동일 CRI 실행의 native Create/Start**를 기존 custody·현재 provider·독립 OS
기한/device 집행에 연결하는 것이다. NRI pre-Start-only 또는 sidecar의 중복 runc로 대체하지 않는다. 기존 inline
guard 명령과 승인된 `ServingProgram`/OCI의 차이, shim의 bundle/root/pid/stdio와 image·mount/CNI 소유를 함께 연결해야
한다. 전용 binary/child/key/journal·필요 mount/권한·config 적용과 재시작 영향·정확한 rollback을 기존 pilot 승인에
대조하며 완료한 class 선택이나 같은 metadata 확인을 다음 개발로 반복하지 않는다.

이어 actual GPU 허용·우회·단절/재시작/clock·전체 generation/thread/FD/context/DMA 반환과 같은 LWS의 기존 중앙 비영
정산, 지원 다중 노드 학습·추론, 동일 offline 설치 P2와 배포·복구 P3 및 고정 소스 전체 RC를 수용한다.
선택 UI나 부가 기능으로 첫 배포판의 필수 종료 조건을 바꾸지 않는다.
