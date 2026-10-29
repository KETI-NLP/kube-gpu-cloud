# 원래 manager 수명 감시909/b0b5의 offline 공급

기준 `23572fbf` / v0.829 후속 / DB schema064. [구현 계약](original-manager-lifetime.md) · [검증](../evidence/original-manager-lifetime-offline-2026-10-29.json). 원래 process pidfd 감시를 새 release wheel·양 아키텍처 V6에 반영한 **로컬 공급/설치 CPU 수용**이다. 실제 host 설치·ARM 실행·GPU/source/S1·정산 수용은 아니다.

후속 [실제 Spark ARM 비활성 설치·CPU 수명](original-manager-arm-inactive-install.md)은 완료했다. 아래 실제 적용0/ARM 설치가 다음이라는 설명은 이 로컬 공급 당시 이력이며, 실제 GPU/원래 source/S1·정산 수용은 여전히 미완료다.

## 공식 입력과 변경 범위

현재 전체909 payload SHA는 `b0b5caecaa752ec92ae9923dfdc2b2f9366dee06f91e3b8a119d1e81a1f330e2`다. 이전26f4 공급 대비 `runtime_kubelet_command.py`와 `runtime_kubelet_manager.py`만 바뀌었다. 새 content prefix는 `/var/lib/gpu-platform/runtime-pilot-b0b5caecaa752ec92ae9923dfdc2b2f9`이며 실제 host에는 아직 만들지 않았다. 각 capsule은 기존45artifact+manifest이고 artifact 변경은 runtime.toml의 prefix와 agent wheel, **2개뿐**이다. native6·나머지43artifact·별도 FIRST·stdlib installer·SQL64/uv.lock을 보존했다.

| 전달 파일 | bytes | SHA256 |
| --- | ---: | --- |
| amd64-inputs.tar | 144107520 | `bf3ad4124c6f791a0303b60111ab9da8b0c798fbc68bf3893e9e5e1a0af7ef1a` |
| arm64-inputs.tar | 138639360 | `d36b273f0cf8045387661bb1d9bfaf5fd689a10b707b5ce8ff8920e7013bc5bc` |
| install_runtime_pilot_inputs.py | 56115 | `e6dfbe7c4e8e521b9959a2a8fed262afdd101a1ba4c33040f8d8440f8f89bc36` |
| runtime_first_driver_probe.py | 19073 | `8ca546e455b1b7aa3b2ba2671af581304c451003b95103b9e46e6080dc61ed41` |

[전달 metadata](../../.local/release-manager-offline-b0b5caecaa75/delivery.json)를 포함한5파일을 새0700 디렉터리/0600 파일에 O_EXCL·SHA/bytes/mode 재검사·fsync로 보존했다. 이전26f4/317 등의 입력·설치 prefix·원문을 덮지 않는다. FIRST는 별도 공개 pin이며 capsule의46번째 artifact로 넣지 않는다. 자격·키·DB 데이터는 포함하지 않는다.

## 설치와 실패·경쟁·재시작 시험

고정 tool161·upstream1409를 재확인해 wheel7/native6을 만들고 기존 공식 `verify_release_install.py`로 실제 새 venv에 dependency31/product7을 offline 설치했다. 전체909 bytes·CLI27·runtime import51·recovery help3를 확인했다. 개발 의존성 bridge나 source PYTHONPATH로 설치 제품을 대체하지 않았다. native ELF6은 이전과 같은 bytes이며 ARM은 ELF/바이트 검증일 뿐 실행하지 않았다.

두 번째 새 설치 환경에서도 전체909 SHA를 확인하고, **설치된 감시자 모듈을 isolated interpreter로 읽어 CPU/pidfd 수명17경우**를 실행했다. 실제 자기 disposable CPU 프로세스의 전체 종료(좀비/회수 후)와 worker/생성 스레드만 종료된 경우를 구분했다. 빈 poll·동시 close32회·시작 중단3종·감시 오류·FD 교체·PID 재개방/신호 부재·죽은 owner 재감시/자기 owner/메타데이터 거절을 확인했다. TEST 종료에만 그 자기 pidfd의 SIGKILL을 사용하며 실제 외부 프로세스나 GPU에는 신호를 보내지 않는다. poll/Thread.start 오류 주입은 TEST이며 물리/fence 권위가 아니다.

기존 설치 복구 정리8경우·생성자 AST2·실제 자기 file flock/FD 해제, cold storage 변조 거절/원복과 memory 출력 계약4경우·FIRST AST도 같은 새 설치에서 확인했다. 이 보조 검증을 새 pytest 또는 원래 signed S1/Raw 수용으로 표시하지 않는다.

양 아키텍처 capsule별45artifact+manifest의 SHA/bytes/mode를 검증하고 byte staging **16사례/18child**를 실행했다. 각 아키텍처의 경쟁1승자/1거절·완료 재시작·부분/부분 재시작·잘못된 pin·전송/내부 변조·잘림을 확인했으며 성공2/예상 거절16이다. 완료/부분 대상을 자동 채택하지 않았다. 검증을 끝낸 자기 합성 race/partial/corrupt/truncated fixture만 별도 보존 볼륨으로 이동하고 모든 파일의 mode/bytes/SHA를 전후 대조했다. 실제 원문·원래 capsule/staging·기존 DB를 삭제하거나 이동한 것이 아니다.

## 초기 실패와 경로 보정

`/tmp` 여유가 약2GB여서 큰 wheel/native 빌드는 저장소의 새 비공개 `.local/gp-manager-offline.pk9fojaY`에 배치했다. 그러나 첫 capsule helper도 그곳을 출력으로 지정해 양쪽이 거절됐고 초기 pipeline은 exit1/135.781초였다. 공식 생성기의 `_private_output_directory`는 **비공개 /tmp 출력만 허용**한다. 기존 제품 정책을 완화하거나 작업 공간 권한을 바꾸지 않았다.

실패 출력 leaf가 생성되지 않았음을 확인하고 새 `/tmp/gp-manager-capsules.zpZn7fpR`에서 capsule/staging과 같은16사례를 재개했다. 통과한 wheel·설치 시험·native를 재빌드하지 않았고 기존 runtime config/현재 payload를 재검사했다. 보정 재개 exit0/35.079초이며 초기 실패/로그를 보존한다. 큰 합성 fixture의 검증 후 보존 이동으로 `/tmp` 여유를 유지했다. 성공·실패를 섞어 최초 pipeline 성공으로 표시하지 않는다.

## 증거 수준과 다음 티켓

현재4405파일 SHA 전후 일치·동결45/원본11·SQL64/lock과 이전 공급203/관련67참조를 확인했고 새 감사319참조를 보존했다. 같은 제품/scripts/TEST bytes의 직전 **254수집/254실행/254통과(신규18)는 재사용**이다. 이번 새 pytest 수집/실행/통과·새 PG fixture·전체 프로젝트 회귀는0이다. 실제 cluster 재조회/host 설치/ARM 실행/GPU/hook/source/키·Unknown/Credit/slot 변경·보존35DB 접근도0이다. 마지막 실제 ARM26f4/중앙317 수용을 새b0b5 수용으로 올리지 않는다.

다음은 기존 승인과 현재 환경·권한·UID/boot를 대조한 **새b0b5 ARM capsule의 실제 비활성 설치·독립 재개방·설치 CPU 수명 수용**이다. 이어 P1-O3/R2의 자식 자체/host 소실·막힌 in-flight 내구 복구와 적격 실제 allocation/end/fence, 같은 실행 P1-O2 source/S1/Raw/archive/headACK 유실·재전송/재시작/current·기존 중앙 비영GPU/LWS/지원 다중노드 정산→동일 설치 P2 사용자/복구→P3 운영/배포·고정RC·최종 전수가 남는다. 공급/CPU 수용은 이 실제 필수 증거를 대신하지 않으며 첫 배포판 미완료다.
