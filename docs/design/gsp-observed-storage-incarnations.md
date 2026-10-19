# v0.770 — 관측한 큐 저장 영역 세대와 실행별 원문 결속

P1-O3/R2의 [전역 전이 가드](gsp-queue-transition-window.md) 후속이다. 기존 MQI 그룹에 **관측한 저장 영역 초기화 이벤트**를 붙인다. 주소나 RPC 번호가 같아도 새 초기화 이벤트라면 별도 토큰이다. 메모리 zeroing은 성공한 firmware queue 생성이나 GPU 반환/fence가 아니다. 캡처 전에 생성된 큐는 조용하더라도 Unknown이며 소급 채택하지 않는다.

## 계약과 구현

새 closed profile은 `runtime-original-rm-gsp-queue-incarnation/v1`, mode는 `rm-gsp-queue-incarnation`이다. 기존 mode/프레임/서명/기본 bytecode는 유지한다. 기존 큐 ID의 NOEXIST 승자 프로토콜을 복사하지 않고 공통 helper로 재사용한다. copy entry/return·receipt의 기존 MQI mode byte hash도 대조한다.

같은 OS entry 2개와 기존 5개, 총 **7개 hook**을 사용한다. 고정 공개 580.178.04 ARM ELF의 전체 함수/relocation oracle을 재사용한다. 선택한 continuation에서만 MQI 레지스터를 사적인 HASH key로 읽으며 역참조·주소 내보내기·PID·추가 kernel/user memory 읽기는 없다. 새 ABI oracle에 레지스터 recipe를 닫았다.

| 고정 continuation | 사적 MQI key | 관측 사건 |
| --- | --- | --- |
| Init+68 | x0+32 | collection zeroing |
| Init+460 / +576 | x23 | shared / workarea zeroing |
| Init+1164 | x23 | 실패 경로 workarea free entry |
| Cleanup+40 / +124 | x20+32 | workarea / collection free entry |
| StatusInit+356 | x19 | 실패 경로 workarea free entry |

전역 callback은 다른 cgroup 전이도 누락하지 않도록 cgroup 필터 없이 원래 master epoch/digest·arm/seal·callback admission을 재사용한다. 기존 native/copy clock은 증가시키지 않는다. `portMemFree`의 allocator dispatch는 간접이며 **모든 callback/reset 경로를 증명하지 않는다**.

한 캡처의 event ARRAY64×64byte와 header32byte, private MQI ID별 단일 state word를 사용한다. word는 `birth_event_sequence * 8 + phase`다. 정상 경로는 collection→shared→working→retired→dead이며 같은 주소의 다음 collection은 다른 birth sequence를 쓴다. **retired/dead는 정리 함수 entry를 관측한 내부 표지이며, free 성공/완료나 물리 종료 표지가 아니다.** workarea 정리 entry 관측 없이 collection free만으로 working을 닫을 수 없다. 누락 birth의 후속 전이는 UNKNOWN 원문만 남기고 state0을 유지한다. 반복 초기화·불가능 전이·CAS 충돌은 BAD/CONFLICT 원문과 원래 master sticky Gap을 남긴다. 포화·lookup/발행 실패는 구멍 또는 Gap이며 wrap/eviction/rearm/이력 덮어쓰기가 없다.

copy entry/return은 각각 현재 word와 CAS admission/publication을 별도 immutable slot에 기록한다. 서로 다른 세대 또는 working 밖의 태그는 미해결이다. receipt는 직접 MQI로 찾은 같은 word로 expected function/sequence 읽기를 앞뒤에서 감싸며, 읽는 동안 전이가 있으면 Gap이다. 주소/TID/마지막 RX/완료 순서/시간만으로 결속하지 않는다. 저장 영역 세대별 RPC 해석은 기존 recognition·RPC replay를 재사용하며 모든 관련 copy/receipt가 관측한 working 세대에 결속될 때만 별도로 제공한다. 원래 MQI metadata와 이 제한된 해석을 혼동하지 않는다. 결과의 source/queue lifetime/성공 초기화/전체 reset/physical/accounting 권위는 모두 false다.

## 기존 S1·전달·실패/재시작

원래 actor/S1·현재 lease/권한·CAS·Read intent·단회 arm/seal/sample·**Raw COMMIT 후 decode**를 재사용한다. 추가 map lookup 전에 기존 sample 시도를 소비한다. 추가 read의 부분 실패/identity drift를 다시 읽어 숨기지 않는다. 새로운 source/key/table/journal/회계기는 없다.

새 mode는 map16개·value108944byte(키/allocator overhead 제외)·관측FD39다. 이전 window의 map12/value97680/FD35 대비 범위를 사전 대조했다. 원문9frame은 208/32768/36864/8256/1040/1024/4160/4096/2048byte, 총90464byte다. 기존 8KiB 조각23개/총28batch로 전달하고 envelope32768·record196608·최대24fragment는 바꾸지 않는다. head/ACK·중복·유실·철회·archive·원래 key 없는 재시작을 같은 경로로 시험한다. ACK나 계획된 관측 종료는 물리 종료가 아니다.

## 실제와 로컬 증거 구분

같은 승인 개발 Spark/helper의 cluster/node/boot·module·권한·기존 설치를 읽기18명령으로 재확인했다. 실제 단일 native15/copy36/receipt18, 두 thread native8/copy24/receipt12/overlap5쌍을 관측했다. 각7link/miss0·관측FD39/native3 또는4·자기Root3 또는2단회Free·FD복원·정리 오류0·actual각22명령exit0다. 최신22개 component의 원래 함수 본문을 private memory에서 결속했으며 whole 설치나 원래 제품 source/S1 live 수용은 아니다.

실제 storage event는 각각0이며 기존 큐이므로 **54/36개 세대 결속이 미해결**, qualified interpretation은 None이다. 의도대로 borrowed Unknown을 유지한 시험이지 실제 생성/reset 양성이 아니다. 두 thread는 한 노드이며 다중노드 시험도 아니다. reset·드라이버 교체·새 권한/RBAC·설치·제품DB·보존DB35·Unknown/Credit/slot은 변경하지 않았다.

실제 단일 원문90464byte의 로컬 TEST 라벨/새 TEST 서명 재생은23조각/28batch 뒤 byte가 같고 새 interpreter2회도 같다. 이것을 원래 source/key/epoch 수용으로 표시하지 않는다. 생성/재사용/RPC 번호 재시작·전역 다른 cgroup·CAS 경쟁·부분 발행·Raw-before-Gap·원래 S1의 양성 storage birth·keyless 복구는 CPU/로컬 TEST 입력으로 시험한다. 초기 CPU40 및 비고정 trial50은 최종 회귀에 중복 가산하지 않는다. trial 실행 중 receipt bracket을 보완한 사실을 보존하며 그 trial을 고정 소스 통과로 주장하지 않는다. 최종 시험 집계/해시·offline wheel·검토/커밋 기록은 봉인 증거를 따른다.

최종 고정 source1832의 **관련52파일1011수집/실행/통과·신규112 포함·실패/오류/skip0·warning17(8+2+3+4)**다. 겹치지 않는253/253/253/252 구간의 terminal/JUnit/nodeid·전후SHA·정적8/관련8명령exit0를 대조했다. 전체756파일23569건은 수집만·최신 전수 실행0이다. agent314/evidence75source offline wheel byte/import3명령exit0도 같다. [봉인 증거](../evidence/gsp-observed-storage-incarnations-2026-10-19.json)의 audit `8583510d70e1569c7ba69ea16809cd05e95b5bdeabb95c7ba8efb15b821cd77e`/result `b616af4f678ad35a1e9d3ecd4790d02f13f6e6f7fd4a6b1266531a4666064ca5`/raw181을 대조했다. 소유 pytest/새 fixture PG 잔여0·기존DB 신호/정리0이며 staged 검토·커밋·main fast-forward·clean 기록은 같은 root의 `review-result.json`/`postcommit.json`을 따른다.

## 남은 필수·다음 티켓

이번 것은 관측한 저장 영역 incarnation의 로컬 구현과 기존 내구 경로 연결이다. 실제 큐 생성 이전부터의 원래 source/S1 연속성, 성공한 protocol 초기화, 간접 allocator/누락 reset·비동기/공유/위임/지연의 완전성은 남는다. exact580 명시적 완전 지원·독립 allocation/end/fence/FD-VMA와 같은 사용자 GPU/LWS의 기존 중앙 **비영 정산**·지원 다중노드를 닫은 뒤 동일 설치 P2 → 고정 P3/RC·최종 안정 소스 전체 회귀로 종료한다.

같은 승인/완료 OS/ALL3의 반복, partial 합집합이나 진단 승격, Unknown180/source196/oldGap 소급 해제, 새 source/project 우회와 선택 기능 추가는 하지 않는다. SQL001..062·uv.lock·원본11·동결45·옛 서명을 보존한다. **첫 배포판 미완료**다.
