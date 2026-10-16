# v0.696 — 원래 NVIDIA export-private 세대·양성 파괴 관측

기준 `a5a59fb` / schema062. [검증 기록](../evidence/export-private-generation-v0696-2026-10-17.json). 실제 제품의 마지막 수용은 source75d4796/image690/v694다. 이번은 새 exporter component의 LOCAL 구현 및 실제 공개 ABI metadata 확인이며 전체 반환·S1 통합·중앙 정산·첫 배포판 수용이 아니다.

## 왜 이 경계가 필요한가

v694의 import→SGT→DMA 사슬은 importer 쪽의 원래 세대 연결이며 exporter의 외부 참조와 전체 반환을 대신하지 않는다. [고정 NVIDIA580.178.04 소스](https://github.com/NVIDIA/open-gpu-kernel-modules/blob/580.178.04/kernel-open/nvidia/nv-dmabuf.c)의 `nv_dma_buf_create`는 공개 `dma_buf_export_info`의 ops/priv를 전달하며 성공한 buffer의 마지막 참조가 release callback을 호출한다. 그러나 `nv_dma_buf_release`는 stack 할당 실패에서 정리 전에 복귀할 수 있다. 따라서 callback 복귀나 FD close/프로세스 종료를 양성 cleanup으로 세는 새 producer를 만들지 않았다.

생성/파괴용 내부 helper 둘은 현재 비특권 kallsyms 이름 목록에서 확인되지 않았으므로 가상의 사용 가능 hook으로 구현하지 않는다. 현재 제공되는 core `dma_buf_export`/`kfree`를 명시적으로 사용한다. 공개 `ops` 신원이 원래 loaded NVIDIA table과 일치하는 생성만 고르고, 같은 공개 `priv` 신원을 entry에서 고정해 성공한 non-NULL/non-ERR buffer 반환 뒤 원래 세대로 보존한다. `priv` 내용·dma_buf·NVIDIA private 구조체나 page/SGT 배열은 역참조하지 않는다.

같은 exporter-private 세대의 kfree 진입/복귀를 따로 관측하므로 다른 프로세스·스레드의 마지막 참조 해제도 추적할 수 있다. 원래 세대+phase 단일 CAS·write-once history를 재사용하며 live/inflight 재사용·늦은 free·경쟁 loser는 기존 성공 세대를 바꾸거나 지우지 않는다. 실패·누락·map/FD/owner/current/coverage 변경은 거절하며 failed capture를 새 observer로 재무장하지 않는다.

고정 공식 archive와 바이트가 같은 nv-dmabuf.c·nv-linux.h 두 파일에서 callback의 정리 전 조기 반환, private free helper의 NV_KFREE, 해당 매크로의 kfree 호출을 별도로 대조했다. 현재 ELF의 선택 함수 대조는 바이너리 유래 자료 반출이라는 자동 심사 거절로 실행되지 않았으며 우회하지 않았다. 비밀/전체 드라이버/사용자 데이터를 제외한 고정 관측 코드 및 공개 callback 한 함수 진단의 기존 Spark↔개발 호스트 전달 범위를 사용자에게 비동기 요청했으나, 실제 승인·컴파일 경계 검증·새 hook 부착 수용으로 취급하지 않는다. 공개 소스 대조는 현재 loaded binary의 동일성/실행 검증을 대신하지 않는다.

이 양성 사건도 **exporter-private metadata free**일 뿐 backing/client/device/firmware cleanup 또는 전체 target 자원의 물리 반환 증거가 아니다. 새 wire의 네 권위/완전성 필드는 항상 false이며 물리 fact issuer·ALL/RM USER 거절·중앙 usage/release/원장/Credit·S1/SQL/API는 변경하지 않는다.

## 공개 ABI와 현재성

factory는 기존 exact compiled module SHA/loaded build/srcversion과 현재 callback·원래 module text anchor를 재사용한다. caller가 ops 주소/build/provider를 지정하는 공개 입력은 없다. 같은 loaded NVIDIA의 유일한 read-only ops symbol만 고르고 ARM data marker 이외의 alias/숨겨진 주소/다른 module/재배치를 거절한다.

새 bounded reader는 `/sys/kernel/btf/vmlinux`의 공개 `dma_buf_export_info`를 최대64MiB·1백만 type 이내에서 파싱해 크기56 및 필드7개의 이름·offset을 확인한다. ops16/priv48을 추측하거나 알 수 없는 BTF kind를 건너뛰지 않는다. 자기 FD는 모든 실패에서 닫고 current를 전후 재검사한다. 이 검사는 object 내용이나 private 구조체 introspection이 아니다.

Spark의 기존 비특권 SSH에서 kernel7.0.0-1019·후보 심볼 이름을 읽고, 설치돼 있던 bpftool의 공개 선언을 확인했다. 같은 공개 BTF8235576 bytes/SHA89a05ad…를 새 로컬 private /tmp로 가져와 **로컬** decoder의56/16/48을 대조했다. 새 구현을 SSH로 보내는 시도는 자동 심사에서 소스 egress 위험으로 차단돼 실행되지 않았다. 이를 우회하지 않았고, 기존 공개 도구와 수신 artifact 대안으로 필요한 공개 ABI 검증만 완료했다. 이후 기존 승인 helper의 원래 UID/image/Ready/restart2·Spark UID/boot·현재 exec 권한을 재확인하고, 기존 read-only host mount에서 두 core trace 이름과 NVIDIA ops의 read-only symbol 종류/이름만 확인했다. 실제 주소는 출력하지 않았다. 최소 이미지에 없는 /usr/bin/awk의 exec 실패 뒤 기존 /busybox/awk를 확인해 조회했으며 도구 설치/공급은 없다. 이 가용성 확인은 BPF verifier/실제 부착·양성 파괴 수용과 다르다. 새 remote observer/host 파일/설치/재배포·GPU·운영DB/35DB 접근·cluster 변경0이다.

## 실제 부착 전 영향과 남은 연결

단독 component 예정치는 core 함수2의 entry/return4hook·5map·trace FD17·pin0이다. 생성은 원래 cgroup subtree/ops로 필터링하고 파괴는 다른 thread의 마지막 참조를 위해 전역 dispatch가 필요하다. 특히 kfree는 고빈도이므로 실제 지원 build의 부착/zero-miss·성능 영향·원래 자기 exporter/peer 수명·모든 FD 정리를 먼저 검증해야 한다. 이번에는 실제 hook을 부착하지 않았다. 이 추가 영향은 기존 승인된 host observer 범위와 대조할 대상이며, 로컬 시험의 성공으로 실제 허가·적격성을 대신하지 않는다.

새 관측은 아직 V5 원문/actor/pin/읽기 전용 복구나 공식 설치 import37에 들어가지 않는다. 다음은 위 actual component 경계가 적격한 경우 원래 grant 전 시작·서명 S1·actor/pin 복구를 하나의 명시적 profile로 연결하는 것이다. 완료한 V5 설치·OS·단순 owner 상실 반복을 다음 작업으로 되돌리지 않는다.

## 시험·보존

최종 관련3585개는 core1/capture6/physical1의8개 비중복 shard에서 수집·실행·통과했고 신규150개다. 전체 프로젝트 회귀 수집/실행0이며 RC 소스 고정 후 전수는 남는다. 실패/오류/skip0·collection/JUnit exact·최종 보정 core와 분할 capture의source1702 전후SHA 일치·기존1698 중1692 불변이다. baseline a5a59fb에서 독립 생성한 기존 bytecode52개가 바이트 일치하며 V5 DMA4개 SHA를 회귀에 고정했다. 기존 literal 회귀도 함께 실행했다.

최초 단일 capture는 살아 있는 CPU 연산을 PID/부모/cmdline·pidfd로 확인한 뒤,16CPU 개발 호스트의 여유에서 같은546개 node ID를6개 비중복 묶음으로 검증하도록 명시적 SIGINT로 계획 중단했다. 관측 timeout/로그 지연을 종료로 추정한 재시작이 아니다. terminal1·중단 원문·의도와 선택 목록을 보존하고 그 중단 전 통과는 최종에 합산하지 않았다. 분할 전체546개의 수집/JUnit node ID 일치와 source1702 SHA를 다시 확인했다. 시험 범위를 줄이거나 skip/xfail로 바꾸지 않았다.

새 시험은 공개 input slot 외 읽기 거절·foreign ops/group·NULL/ERR_PTR·중첩/상한/부분 setup·current/ABI/신원 손실·세대 재사용/CAS/늦은 free·peer thread·preexisting 비채택·계획 close/재시작 비재무장·불변 이력·owned FD 정리·wire의 권위 거절을 검증한다. 긍정 kernel/BPF 포트는 명시적 TEST다. 기존 TEST VM은 unsigned64 immediate 비교와 새 두 공개 slot의 제한적 읽기를 표현하도록 보정했고 제품의 읽기/권한 검사는 완화하지 않았다.

예비 export89개는 VM의 단일 output-slot 가정·주입 OSError 기대·잘못된 fixture fault 이름 때문에39통과/50실패였다. TEST 포트만 보정한89개는 통과했다. 공개 ABI46개는 fixture group-write mode로45통과/1실패였고 fixture를0600으로 고정했다. 중간850개 통과와 신규143개 중 CAS fixture callback 인자 오류1/142통과, 보정 뒤147통과는 최종에 합산하지 않는다. 최초 큰 core2818개에서는 새 mode를 생성하지 못하는 기존 TEST fixture 때문에2815통과/3실패였다. 생산 코드 변경 없이 해당 TEST port만 보정하고 core 전체2818개를 다시 검증했다. 다른1701개 소스(모든 생산 코드·다른 shard의 시험 포함)는 SHA 불변이고 보정 TEST 파일을 import하는 코드도 없음을 확인했다. 최초 큰 실행의 전체 전후 SHA 일치나 실패한 core의 성공을 주장하지 않는다. 모든 XML을 별도 보존했다. SQL001..062/uv.lock/원본11·동결45·native/서명 원문/민감 dump·oldGap/Unknown/예약/Credit·보존35DB는 변경하지 않는다.

다음 **P1-O3/R2:** 같은 build의 exporter 양성 파괴·peer 참조와 전역 kfree 관측 영향을 검증하고, 적격 보정 묶음으로 원래 grant 전 capture/actor/S1/pin 복구를 연결한다. preexisting/pool/deferred/firmware·지원 전체 inventory/독립 end/fence/host FD-VMA→같은 실제 사용자 GPU/raw/archive/headACK/current→기존 중앙 비영 usage/원장/Credit→지원 다중노드/진척·ETA/중지·drain→같은P2 공식 여정/복구→P3 장애/backup·restore/RPO·RTO/runbook/RC·고정 source 전수다. 부분 관측의 반환 권위 승격·완료한 OS/설치 반복·oldGap/Unknown 소급 해제0이다.
