# v0.588 — ARM observer offline 공급·architecture 명시 계약·실제 CPU 수용

기준 `bc6ccf1` / schema062. [검증 자료](../evidence/arm-observer-offline-acceptance-v0588-2026-10-12.json)는 LOCAL 조립/fixture와 REAL ARM TLS/import/CPU/current를 구분한다. 같은 v580/Ready13/a762/native source8 revision2를 사용했고 첫 배포판 완료를 선언하지 않는다.

## 구현

`scripts/prepare_nri_arm64_offline_image.py`는 이미 확보한 ARM Python base의 전체 archive SHA·OCI tree를 검증하고 현재 source와 일치하는 wheel4·frozen agent dependency wheel을 offline UV로 교차 설치한다. ARM 프로그램/패키지를 개발 호스트에서 실행하거나 Docker/registry를 사용하지 않는다. 생성 launcher는 `/usr/local/bin/python`으로만 재배치하고 원래 RECORD를 정확히 대조·재해시한다. 원래 wheel payload와 최종 layer의 bytes를 검증한다. 기존 AMD 전용 base/OS 패치 경로는 변경하지 않았다.

private staging은 owner-only umask/copy로 생성하고, runtime layer는 root 소유 디렉터리0755·라이브러리0644·실행 파일0755로 직렬화한다. 원문 base blob/diffID를 그대로 유지하며 추가 layer·config·manifest를 기존 full OCI verifier로 재검증한다. symlink/FIFO/hardlink·크기 초과·경쟁 생성·기존/partial 출력 채택을 거절한다. CLI `--verify DIRECTORY`는 완성 artifact를 읽기만 하고 복구를 이유로 재생성/repair하지 않는다. 익숙한 image tag는 CRI의 canonical Docker ref로 조립한다.

import target/v3는 `architecture`를 반드시 명시하고 amd64/arm64만 허용한다. offline loader/probe·공통 agent validator·TLSConfig·매 요청의 live target snapshot이 같은 선언을 검증한다. node name/UID/boot/runtime/Ready/pressure·namespace UID·현재 subject/권한·CAS·멱등 journal은 유지한다. **v2는 기존 shape와 AMD-only 검사 그대로**다. architecture 누락/자동 채택·새 회계·SQL·권위0이다. agent validator 변경은 새 observer wheel에 포함했으며 기존 host/API producer/source8을 재공급·회전하지 않았다.

## 실제 환경·영향·결과

기존 승인된 같은 격리 system/trial namespace, endpoint `10.1.92.1:18766`, 원래 Rancher subject `user-25cp2`를 사용했다. ARM spark-6bd6 UID `3b7cf6ae-2634-45f6-9296-55f72f24035e`, boot `9758d236-4d56-4166-a689-39c9b4e8f1f4`, 현재 InternalIP `10.1.92.13`을 두 번 대조했다. 이 노드만의 client `/32`로 제한했다. node cache의 새 observer ref와 동일 digest alias·임시 import4 및 CPU Pod만 변경했다. 새 RBAC/namespace·원래 daemon/kubelet/socket·host capsule·GPU·source epoch/key·DB 변경0이다. 같은 승인 재질의0이다.

기존 ARM base는 Python3.12.15이고 archive SHA `c71aac9637a75e8c1c5e10e0796dbe6b073a3f6e6bf9092bcd0994dd586d8aed`다. product API image의 Python3.12.14/AMD manifest와 혼동하지 않는다. observer code는 `bc6ccf1` 이후 기록한 공통 review/v3 delta의 current wheel SHA로 고정했다. API/worker imagev0.586 및 native host source25ea357/a762는 그대로다.

실제 coherent artifact는 tar91,105,280 bytes·SHA `a64695d321aed74e9dfddfef030d17f0657b33f74d286b380dc23a222a979efa`, gzip61,699,824 bytes·SHA `bd3b7bb8a0a200cf1f107da38e8cc3f46128d33b25a9260df1071c7370f5e9c3`다. config ID `sha256:5187c8bff65fe95745601417d3749c2565623f58d490ed669002c256a8703d0f`는 registry manifest digest가 아니다. containerd imported index digest는 `sha256:1c4876882a557a7cbf724a00623d6742e1ea4214f71317dff9ac4658a0bb6ada`다.

공식 server dry-run4→TLS 단일 전송/원래 server terminal0→원래 import Pod terminal0→독립 ARM helper ref/content를 수용했다. bare ref `gpu-platform-nri-observer:local-v0588-arm64`와 같은 digest의 `docker.io/library/gpu-platform-nri-observer:local-v0588-arm64` alias를 모두 보존했다. 기존 normalized ref 부재와 원래 digest를 확인한 뒤 overwrite/reimport 없이 alias만 추가했다.

첫 CPU smoke UID `21a884f3…`는 ErrImageNeverPull/DeadlineExceeded·ContainerStatusUnknown137·빈 imageID여서 미수용이다. 실제 native ref에는 bare tag만 있었고 CRI lookup의 canonical ref가 없었다. 실패한 Pod를 재시작하지 않고 별도 새 attempt/journal·UID `1240d0d9…`의 no-hostPath/GPU0·UID10001 smoke에서 **exit0/marker/imageID/restart0**를 수용했다. 원래 UID로 import4·실패/성공 CPU Pod를 정리하고 실제 부재/receipt를 확정했다. 실패 receipt는 smoke_accepted=false를 유지한다. metadata와 부재는 physical return/fence 권위가 아니다.

최종 installed TLS CLI/native DB READ ONLY·원래 양 노드 helper는 제품4/Pod UID·Secret/PVC/DB UID·비-release·Ready13·source8 revision2/current/원래 파일 SHA와 observation/session/fact/group/usage/ledger0을 재확인했다. 기존 두 pilot·Unknown hold180/CreditExposureUncertain 유지다. 실제 NRI observer 기동·원문/headACK·GPU·비영 정산0이다.

## 실패 기록·시험·남은 조건

초기 UV의 group-write staging은 기존 strict reader가 거절했다. guard를 낮추지 않고 생성 umask/copy를 수정했다. private0600을 runtime에도 복사하던 모드는 import 전에 고쳤다. readable 조립은 provenance까지 완료했지만 외부 private summary filename이 충돌했다. 원래 결과를 보존하고 완성 artifact만 독립 verify했으며 partial을 채택하거나 조립을 재실행하지 않았다.

첫 dry-run ProtocolError는 공통 agent validator가 v2만 허용한 **로컬 schema 거절/객체 intent 전** 오류였다. 처음 네트워크 오류라고 표현한 것을 정정한다. 공통 v3 validator와 coherent wheel을 반영한 새 계획으로 수용했다. 새 성공 smoke의 Create도 journal상 UID/current 기록 이후 private output filename 충돌로 wrapper가 실패했다. 원래 live UID를 관측했고 CREATE를 재발행하지 않았다. 조기 receipt 및 기존 cursor가 새 replacement UID를 본 거절을 보존하며 최종 actual absence만 기록했다.

최종 related13파일 **405 수집/실행/통과**, 신규58·failure/error/skip0·경고2·same source/literal collection-JUnit exact다. 전체586파일 **16,943 수집만/전수 실행0**이다. 예비24·184/TEST1·337·344·이전405는 합산하지 않는다. 새 /tmp fixture·local PG 잔존0·보존35DB 접촉0이다. 기존 source1541 중 package1/script3 외·새 script/TEST3의 현재1544, SQL001..062/uv.lock63·원본11/frozen45/native70·서명 이력·직전56증거/private11,240을 보존했다.

ruff/format·문서 링크/OpenAPI/CRI descriptor/diff 결과는 검증 자료를 따른다. **mypy** 최초 invocation은 module 중복으로 중단됐고 explicit-package-bases/silent-imports의 target5 검사는 **새 builder의 IO/None 타입 오류5로 실패**했다. 정적 타입 검사를 통과했다고 표시하지 않는다. ARM OS/OCI SBOM·CVE review나 실제 NRI/GPU 보안 수용을 이 byte/CPU 검증으로 대체하지 않는다.

다음은 builder 타입 오류 보정과 필요한 정적 회귀, 이미 공급한 정확한 ARM image/ref를 재사용한 original live custody→같은 설치 actual admission/Submitted scheduled member→prospective source/observer/publisher Ready→first Create/Start/GPU·actual raw/headACK/응답 유실·재전송·재시작/current→독립 반환/기존 비영 정산·다중 노드다. 이후 same P2 사용자·제한 자격·복구와 P3 장애·backup/restore·RC·고정 source 전수 실행을 수용한다. 불필요한 source/epoch/image/host 반복·historical backfill·Unknown 해제·선택 기능 확대0이며 **첫 배포판 미완료**다.
