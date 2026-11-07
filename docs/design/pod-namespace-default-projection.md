# 실제 Pod의 false 생략과 원래 member graph 검증

2026-11-08 · P1 정상 사용자 GPU·비영 정산은 계속 미완료다.
후속 [같은 커밋의 두 노드 공급·설치본 수용](pod-defaults-runtime-supply.md)을 완료했다.
새8bce3de6 경로·986파일/양 아키텍처·wheel-only365통과를 수용했으며 기존5ec9/986·source119는 보존한다.
아래 원인과 소스 시험은 공급 전 증분의 기록이다. 설치/CPU 표본은 실제 bind/GPU/정산 수용이 아니다.

## 실제 거절 원인

`863eb255`의 새 원래 packet을 기존 동일 설치에 전달했다. group
`5bc0be68-48ff-4bc3-a033-1be6a313b913` / attempt
`9dc872c4-36cc-4899-8d5a-0e6147c02225`는 실제 Ready 42.789초를 통과했으나 첫 bind가 거절됐다.
bind intent `2026-11-07T19:19:06.328783Z`는 start_before `19:19:53.556000Z`보다47.227초 앞섰다.
새 제한 진단은 frame1575 → first-driver162 → member-resolution → member-graph291을 남겼다.
원래 native activation/start와 정상 사용자 GPU·비영 정산은0이다. 같은 실패 attempt는 다시 시작하지 않았다.

중앙의 원래 compiled manifest를 기존 API Pod의 `gp_api`·verify-full TLS·REPEATABLE READ/READ ONLY로
대조했고 원래 manifest 해시를 검증했다. 원문·자격은 비공개 backup 디스크에만 보관했다.
실제로 수용 전 읽어 보존한 두 Pod는 nodeName이 맞았지만 중앙 템플릿의 세 false 필드가 빠져 있었다.
기존 `projected`는 모든 예상 키의 존재를 요구하여 이 차이를 거절했다.
거절 뒤 새 Pod 조회는 빈 목록이었으므로 이를 새로운 현재성/실행 허가 증거로 삼지 않았다.
원인 대조의 Pod 자료는 **사전 보존한 실제 객체**이며 새로운 합성 성공이나 거절 시점 재조회라고 표시하지 않는다.

두 노드의 실제 kubelet은 `v1.35.5+rke2r2`다. 대응하는
[공식 PodSpec 정의](https://github.com/kubernetes/api/blob/v0.35.5/core/v1/types.go#L3960-L3985)는
`hostNetwork`, `hostPID`, `hostIPC`를 false 기본값의 비포인터 bool/omitempty로 정의한다.
따라서 누락을 무조건 허용하는 정책 변경이 아니라 이 세 필드의 동일한 값 표현만 비교해야 한다.

## 좁은 구현 계약

`_pod_namespace_defaults(expected, actual)`는 다음 조건에서만 detached 비교 사본에 false를 채운다.

- 실제 위치가 검증 중인 PodSpec이며 필드가 위 세 이름 중 하나다.
- 중앙 예상 값이 정확한 bool `False`이고 실제 키가 아예 없다.

LWS의 PodTemplate.spec와 실제 Pod.spec의 투영에만 이 사본을 사용한다. 원래 `projected`의 범용 의미,
실제 응답·중앙 템플릿·서명·template 해시·target/binding/source 식별자는 바꾸지 않는다.
`True`, null, 숫자0, 문자열, 배열은 false로 강제 변환하지 않는다. expected True나 임의 bool,
포인터 bool인 shareProcessNamespace/automountServiceAccountToken, 다른 누락 필드는 기본화하지 않는다.

명시적 host namespace 금지·단일 engine/sidecar/init/ephemeral 금지·실제 node/Pod/LWS UID·owner chain·
현재 권한·기동 기한·원래 creator/FD 검사는 유지한다. 원래 Pod/LWS를 전후 두 번 읽는 검사는 raw spec의
정확한 동일성 비교를 그대로 한다. 그 사이 키가 생기거나 바뀌면 의미상 false여도 거절한다.
실패한 enrollment의 FIRST 표식이나 다음 accept 금지도 되돌리지 않는다.

이는 Python agent 모듈 변경이다. 이전과 달리 새 installer packet만으로 노드에 적용되지 않는다.
기존 native986·원래 source119/키·S1·driver·RBAC를 보존하고, 시험한 커밋의 새 offline 배포물을 별도
비활성 prefix에 설치·해시/설치본 시험으로 검증한 뒤 새 실제 실행에 사용해야 한다.
이미 닫힌 원래 실행의 모듈/객체를 교체하거나 과거 실패를 성공으로 바꾸지 않는다.

## 다음 필수 수용

관련9전체파일365수집/365실행/365통과·신규44, 실패/오류/skip/중복0·경고2·668.35초다.
새 `/tmp` PG 종료·고정 소스·Ruff/format2·mypy1·SQL68/lock/원본11/동결45/내구92·보존35DB 비기동을 확인했다.
기존2,378 pin 중2,377 보존/1변경·신규 시험1이다. 기존382는 재실행/합산하지 않았고 전체 회귀는 아직이다.
실제 원래 frame2 exit0/자격 제거·namespace 복귀·S1 24,576바이트, NRI434/420초 exit0/DurationElapsed·raw49/109,
독립 socket stat·이번26 UID 정리/system quota0을 확인했다. observer restart0/coordinator restart6을 구분한다.
이번 사고a4881051만 기존 source 자기4KiB/free/destroy·각4기록과 별도 계정 결정83f83f60으로 종결했다.
GPU예약2/hold780μC·quota6만 반환하며 Unknown 이력/retirement·물리 반환/정상 정산 false를 유지한다.
결정35테이블 delta7/보존28·재생 추가 쓰기0·source119/기존 native986/GET8/route·과거 사고 보존이다.
독립된 사람의 심사는 아니다. [검증 기록](../evidence/pod-namespace-default-projection-2026-11-08.json)은 비공개 감사473/174참조다.

이 수정의 관련 실패/경쟁/재시작 회귀와 실제 실패 한 건의 기존 공식 복구 뒤,
후속 양 아키텍처 공급·설치본 검증까지 완료했다. 새로운 source 회전·권한 증설·GPU reset은 필요 작업으로 추가하지 않는다.
새 정상 사용자 GPU 계산·독립 raw/headACK·긍정적 종료/차단·기존 중앙 비영 usage/release/원장/Credit/claim CAS가
여전히 P1-O2/O3 수용 조건이다. 이 세 필드 대조의 로컬 통과는 실제 bind·GPU·정산 성공을 대신하지 않는다.
지원 다중노드/학습/LWS/ETA·실패/경쟁/재시작 P1 → 동일 설치 offline/TLS/분리DB/공식 여정 P2 →
비영 복원/RPO·RTO/고정RC/전체 회귀/runbook P3를 완료한다. 선택 기능을 추가하지 않는다.
