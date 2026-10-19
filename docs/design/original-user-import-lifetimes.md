# v0.793 — 원래 사용자 import와 파일·exporter 수명 관측 연결

기준 `86cb9cb`/v0.792/schema062. [검증 증거](../evidence/original-user-import-lifetimes-2026-10-20.json). 승인된 동일 Spark 개발 클러스터 범위에서 구현·로컬 시험·실제 OCI 구성요소 시험을 수행했다. 새 권한이나 별도 회계 경로는 추가하지 않았다.

## 계약과 구현

기존 `runtime_rm_user_tasks.select`는 원래 보유 init pidfd와 Start 전 cut/기동 계보에 속하는 호출·import를 고르지만 해당 원래 파일·exporter callback 결과는 전체 inventory에만 남겼다. `ImportLifetime` 불변 참조를 같은 `UserView`에 연결했다. 키는 숫자 FD/PID/inode/ordinal 단독이 아닌 **같은 capture epoch와 generation ordinal 전체**다. import 호출과 buffer generation을 함께 보존하며 다른 생성자의 파일을 사용자 소유 allocation으로 다시 이름 붙이지 않는다.

파일과 buffer의 세대 집합·중복, callback의 정확한 bool과 반환 순서를 검사한다. 알려진 세대가 없거나 다른 epoch면 거절한다. 관측 이전 파일 등 generation이 미해결인 import는 두 callback 결과도 `None`이다. 파일 callback 반환과 exporter callback 반환은 별개이며 `(false,false)`, `(true,false)`, `(true,true)`를 구분한다. 선택되지 않은 호출이나 cut 이전 import를 포함하지 않는다. import가 없는 birth만으로 사용자 allocation 전체 목록을 만들지 않는다.

기존 `OriginalRMHistoryCapture.retain`의 **원래 source/S1 Raw COMMIT 이후·같은 pidfd/current 재검사 전후** 파생 위치를 그대로 사용한다. 알려진 Raw 재전송은 기존 view와 불변 원문을 유지한다. wire/profile/frame 한도·BPF program/hook·인증 source/key/epoch·DB/table·archive/head/ACK·중앙 usage/release/원장/Credit은 변경하지 않았다. `complete_FD_VMA_history`, `delegation_closed`, `physical_authority`, `accounting_eligible`는 두 callback이 모두 반환돼도 계속 고정 false다. 이것은 선택된 참조의 관측 결과이지 전체 장치 반환·재실행 fence 권위가 아니다.

## 실제 Spark 시험과 한계

현재 cluster/subject·Spark UID/boot·580.178.04 모듈/runc SHA·기존 helper UID/restart와 허용 exec를 먼저 확인했다. 이미 승인된 helper의 기존 capability/mount만 사용하고 새 RBAC/Secret/Pod/host 서비스·OS/driver 변경은 하지 않았다. 기존 설치에서 수정 모듈을 자기 시험 프로세스 메모리에만 적재했다. 별도 신규 node 설치나 제품 rollout은 없다.

자기 private mount namespace의 tmpfs16MiB·빈 자기 cgroup branch/OCI leaf에서 원래 observer를 Create 이전 arm하고, UID/GID65532·capability 5종0·NoNewPrivs1인 init의 원래 pidfd를 Start 전부터 Raw까지 보유했다. GPU 호출 없는 init의 fork 자식이 자기16KiB NO_MAP metadata의 기존 ABI14회·Root2 단회 Free·export/dup/import를 수행했다. CUDA kernel/학습/추론 실행이 아니다. 같은 기존 **31 hook/54 map/value574336byte/관측FD150·33 program load** 범위다(커널 overhead 제외).

두 실행은 **각각 독립 capture**이며 한 파일의 전후 이력으로 합치지 않는다.

- `queue-retained`: 자기 AF_UNIX 소켓 쌍의 SCM_RIGHTS 메시지 큐에 자기 exported DMA-BUF FD를 넣고 송신 소켓·원래 GPU/DMA FD들을 닫았다. 사용자 `/proc/self/fdinfo`/fstat에 해당 GPU/DMA FD가 보이지 않아도 수신 큐 socket1이 남아 **file/exporter callback은 모두 false**였다. 다른 FD 집합은 복원됐다. Raw를 seal/read하고 observer를 닫은 뒤 명시 종료 단계에서 자기 수신 큐를 닫아 최종 FD도 복원했다. 이 후속 정리로 첫 Raw를 소급 수정하지 않았다.
- `received-and-closed`: 별도 실행에서 같은 자기 메시지를 recvmsg/CLOEXEC로 받고 payload/cmsg/단일 FD·원래 exported identity를 검사한 뒤 받은 FD와 수신 소켓을 Raw 전에 닫았다. 해당 GPU/DMA FD가 없으며 **file/exporter callback 모두 true**가 관측됐다. 그래도 위임 종료·물리/fence·회계 flags는 false다.

같은 자식 안의 자기 소켓 큐 시험이다. 다른 사용자/노드로의 위임 전체, VMA·shared file table·모든 constructor/MIG·전역 inventory나 지연 작업 완료를 입증하지 않는다. 실제 runc Create/state/Start/state/delete 5개는 각각 exit0이고 원래 pidfd exit 후 거절·정확한 자기 자식 회수·trace/FD·tmpfs/cgroup 정리 오류0·기존 helper/Pod controller 및 sibling 보존을 확인했다. timeout 강제 kill/재기동은 하지 않았다.

각 실제 Raw는 **20 frame/92624byte**다. 별도 fresh interpreter의 LOCAL TEST scope/서명 wrapper로 각2회, 총4회 기존 decoder/선택/전달·reassembly를 재생해 각각 동일한 원문과 결과를 확인했다. 기존 **24조각/29batch** 한도는 그대로다. LOCAL wrapper는 실제 제품 registration/live source/S1·현재 pidfd의 대체물이 아니다. 실제 구성요소 성공 역시 whole native factory·사용자 LWS·독립 allocation/end/fence·비영 중앙 정산 수용은 아니다.

## 로컬 시험·실패 기록·보존

고정 source1915의 **관련16파일249수집/실행/통과·신규16·실패/오류/skip0**, 63+62+62+62 네 shard의 실제 경고 합계11이다. lint/format/type/collection/diff 정적5exit0·offline agent wheel340 source byte 동일/build1/import1 exit0이며 설치하지 않았다. **이번 전체 수집/실행0**다. 신규 시험은 callback 세 상태·미해결 참조·다른 생성자·중복 import 참조·다른 epoch/없는/중복 세대·정수 bool 위조·역순·cut/다른 사용자 제외·재생을 검증한다. 기존 두 S1 integration 시험에서도 COMMIT 뒤 view와 재전송 동일성을 확인했다.

초기 mutable miniforge interpreter로 16통과/29 setup 오류가 났다. 원래 프로세스 신원 검사를 완화하지 않고 기존 root-owned `/usr/bin/python3` devsafe를 사용했다. 다음 시도249개는 178통과/71 setup 오류였다. 사적 증거 writer의 umask077이 fixture mkdir0755를0700으로 만든 원인이므로 **시험 자식만 umask022**로 보정했다. 사적 root0700/parent077과 제품 image 비교는 유지했다. 이후 동일249개를 모두 다시 실행했고 초기 통과를 최종 통과 수에 가산하지 않았다. DB 시험은 모두 새 `/tmp` Unix-socket PostgreSQL이며 보존35DB I/O0이다.

Spark 설치 payload770/regular46 전체 SHA·기존22 prefix manifest/parent sibling pin을 전후 보존했고 제품6 Pod UID/image/Ready/restart도 이전 기준과 같다. 제품 image718/rollout0이며 최신 전체 설치 수용은 아니다. 이번 중앙 업무 API/기존 Unknown의 새 재감사는 하지 않았다. 제품 DB/source/key/Raw/ACK/fact·예약/Unknown/Credit/slot/정산 쓰기는0이며 이전 Unknown을 해제하거나 우회하지 않았다.

사적 root `/tmp/gp793-lifetime.VTpfg0OF`의 원문218·audit `c0e73686`/result `0f1e47dc`를 봉인했다. 이전 원문305/508/259/338/657/22/272·SQL001..062/uv.lock/원본11/동결45의 bytes를 보존했다. 최종 자기 시험/전송/PG live0이며 검토·커밋/main clean은 같은 root의 후속 review/postcommit 기록을 따른다. 비밀이나 실제 Raw는 저장소에 넣지 않는다.

## 다음 필수 개발·시험

**P1-O3/R2-A:** 완료된 SCM 양상·Memory/ALL/준비 checkpoint를 반복하지 않고 원래 whole native factory의 Create·anchor·Start/exit·재시작·live 제품 관측 source/S1 연결을 수용한다. 전체 FD/VMA/위임·지원 inventory/지연 완료와 독립 allocation/end/fence는 여전히 미완료다. 적격 복구 근거 없는 기존 Unknown을 새 project/source/timeout으로 우회하지 않는다. 같은 사용자 GPU/LWS의 기존 중앙 **비영 정산·지원 다중노드 → 동일 설치 P2 API/CLI/worker·복구 여정 → 고정 P3 배포/운영/RC·안정 source 전체 회귀**가 남는다. 선택 기능은 추가하지 않으며 **첫 배포판은 미완료다.**
