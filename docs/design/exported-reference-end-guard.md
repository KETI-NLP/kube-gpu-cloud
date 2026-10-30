# 종료 census의 알려진 NVIDIA 수출 참조 거절

2026-10-30 / 기준 `57144d64` / v0.829 후속 / schema064. [검증](../evidence/exported-reference-end-guard-2026-10-30.json) · [현재 backend 선행 조건](first-release-backend-applicability-915.md). **P1-O3/R2 공유 참조 경계의 로컬 구현**이며 적격 물리 backend를 완성하거나 실제 GPU/정산을 수용한 것이 아니다.

## 재현한 누락과 보정 범위

기존 `device_descriptors`는 전체 task의 FD metadata를 두 번 확인하지만 보호 대상 문자 장치의 rdev만 반환한다. 기존 저장소의 `OwnDMABufReferences._identity`가 확인하는 NVIDIA580 수출 FD는 일반 파일 형태와 `fdinfo`의 `exp_name: nv_dmabuf`를 사용한다. 따라서 그 참조가 남은 합성 proc에서도 종료 `census`가 문자 장치 목록이 비었다는 이유로 통과했다. 수정 전 명시1시험의 **1수집/1실행/1실패(DID NOT RAISE)**로 재현했다. 실제 GPU 반환의 오수용을 현장에서 측정했다는 뜻은 아니다.

새 `end_device_descriptors`는 기존 제한·동일 FD집합/메타데이터 재검사에 **알려진 수출 참조의 거절 검사만** 더한다. 일반 파일 FD의 kernel `fdinfo`를 기존65536byte 상한/NOFOLLOW 읽기로 확인하고, 단일 숫자 inode와 직전 stat의 inode를 대조한다. 빈/중복/불명확한 exporter 필드·NUL·너무 큰/읽기 실패·FD 교체는 닫힌 오류로 거절한다. `nv_dmabuf`가 남으면 GPU 번호/소유권을 추측하지 않고 종료 관측을 거절한다. 파일 내용·명령행·환경·메모리를 읽거나 FD를 복제/닫지 않는다. 오류 원문은 외부에 내보내지 않는다.

`runtime_gpu_allocation_end.census`와 원래 관측자의 `observer_idle`만 이 검사를 사용한다. **정상 실행/admission의 기존 `device_descriptors`는 그대로**라서 살아 있는 원래 실행의 수출 FD를 새 전역 기동 금지로 바꾸지 않는다. 기존 infrastructure의 rdev 허용도 이 익명 참조의 backing/GPU 소유권 허가가 아니다. 이름/UID/역할 whitelist나 새 권위/회계기/SQL은 추가하지 않았다.

일반 파일·다른 exporter·사용자 지정 `name: nv_dmabuf`만 있는 경우는 GPU 참조라고 판정하지 않는다. 정상 파일의 pos 변경도 새 거절 조건이 아니다. exporter 이름은 **거절 힌트일 뿐**, 알려지지 않은 exporter/닫힌 FD의 VMA·kernel/대기 SCM 참조·firmware까지 없다는 증명이 아니다. 명확한 원래 backing 결속이 없는 동안 관련 노드의 알려진 NVIDIA 수출 참조가 남으면 보수적으로 종료를 거절하며, 다른 GPU의 무관한 참조라는 추정을 허용하지 않는다. GUI/다른 서비스를 자동 중지하지 않는다.

[Linux DMA-BUF 문서](https://docs.kernel.org/driver-api/dma-buf.html)는 DMA-BUF를 공유 가능한 별도 파일 참조로 설명하며 proc 통계의 관측 범위에도 한계가 있음을 명시한다. 이번 보정은 그 한계를 해소한 완전한 census가 아니다. 기존 NVML ALL·원래 preclose witness·kernel end/fence·현재 권한·S1/Raw/ACK·중앙 심사는 계속 필수다. 검사 통과를 새 physical/release/accounting bool로 내보내지 않고 기존 출력 shape도 유지한다.

## 실패·경쟁·재관측 시험

신규 [TEST](../../tests/test_runtime_gpu_exported_end.py)30개는 원래 anchor/외부 process/비leader thread·FD0/dup 별칭·infrastructure rdev 허용의 비승격·다른 exporter/사용자 name·inode/중복/빈/큰 metadata·권한/소멸 오류·두 cut 사이 수출 생성·읽기 중 inode 교체·남은 참조의 명시 재관측·일반 pos 변화·살아 있는 FD selector 불변을 다룬다. 실제 로컬 자기 regular FD의 `fdinfo` 읽기도 수행했다. NVIDIA 수출/커널/root/GPU 양성은 TEST fixture이며 실제 DMA-BUF·물리 반환 시험으로 표시하지 않는다. 새 전송/observer 재시작·타인 FD 종료는 없다.

기존 두 proc/observer fixture에 정상 `fdinfo` 응답의 **각2줄만** 보충했다. 해당 분기를 제거한 AST가 기준과 정확히 같으며 기존 test/단언은 전부 유지된다. 첫 관련 실행은 observer fixture가 새 읽기를 알지 못해 중단됐고, 기존 광역 os.stat mock이 pytest의 오류 표시도 깨뜨렸다. 610개를 수집했지만 첫376개의 call 통과와 다음 setup까지만 기록됐으며 완성 JUnit은 없다. 원래 exit1/로그/phase를 보존하고 **부분376과 예비26 통과를 최종 수용에 가산하지 않는다.** 제품 오류를 fixture로 숨기거나 guard를 낮춘 것이 아니다.

보정 후 같은4496 source SHA 전후·관련14전체파일 **610수집/610실행/610통과(신규30)**, 실패/오류/skip0·경고3·1830 phase를 수용했다. collection/실행/JUnit의 ID집합과 개수가 일치한다. JUnit283.398초·runner wall290.006초이며 각 원래 Popen wait/terminal을 확인했다. 원래 CPU/서명 journal·로컬 API/새PG/mTLS 경로와 TEST GPU/driver/Root 양성을 구분한다.

같은 소스의 **전체32,270은 수집만/전수 실행0**이다. 이번 최신 관련 통과610에 과거32,240 탐색이나 실제 Root CPU4를 더하지 않는다. Ruff check/format5파일·비증분 mypy2모듈·diff가 통과했다. 새 `/tmp/gpef.xXIXFvvZ` 시험 뒤 postmaster.pid0·남은 fixture 약33MiB, 중단 실행의 약63MiB도 보존했다. 루트 여유는 약1.5TB·최소10GiB/각 임시2GiB 예산 안이며 보존35DB는 읽거나 시작하지 않았다.

## 소스·설치·권위 경계

개발 payload는 **915파일 / `e78670c99ecba9c0b1428865918725bf8455d866d96876f3c200eae58b73b7e7`**다. 직전915/8863 대비 agent의 mappings/allocation_end **2파일만** 다르고 나머지 payload/set는 같다. 새 wheel/native/V6 공급·실제 배포는 하지 않았다. 실제 Spark915/8863의 앞선 설치/Root CPU4와 중앙317 이력은 그대로 보존하며 이번 개발 guard가 그 설치에 반영됐다고 하지 않는다.

SQL001..064·uv.lock·원본11/동결45·역사 서명/Raw/Gap·기존 중앙 usage/release/원장/Credit·CAS/멱등성/불변 이력/현재 권한은 유지한다. 이번 실제 cluster/host/GPU/source/키/Secret/운영DB/PVC/Unknown/Credit/slot 작업0이다. API404·Pod 종료·NDMA/FD 부재·counter/ACK만으로 물리 반환이나 fence를 만들지 않는다.

[감사](../../.local/regression-evidence/exported-reference-final.FJlVV0oM/audit-result.json)는38참조·SHA `aaa719caee0a2056dbd91aa81f497434c90178eb436f6d833cf1511b6958e6c6`다. 초기 실패·예비/최종 source·phase/JUnit·수집·fixture AST·915 payload 차이·정적 검사까지 backup에 보존한다.

## 다음 필수 개발·시험

P1-O3/R2의 **긍정적인 적격 반환 backend**는 여전히 미완료다. 이번 거절 힌트를 원래 target/native 자원 세대·source/current 및 공유/위임·닫힌 FD/VMA·kernel/대기 참조·지연/GSP 완료와 결속하는 완전한 생산 계약이 필요하다. 더 많은 guard 통과나 선택 진단을 대신 제시하지 않는다. 기존 Spark ALL3/TITAN 적용 공백은 해결되지 않았으며 새 실제 GPU 발행을 시작하지 않는다.

적격 backend 뒤 같은 후보의 Root/native IO·컨테이너/host 복구와 같은 실제 실행 P1 source/S1/Raw/archive/headACK/current·비영GPU/LWS/지원 다중노드 중앙 정산→동일 설치 P2 공식 여정→P3 장애/복구/RPO·RTO/runbook/RC·최종 고정 전수로 간다. 새 공급은 필요한 안정 후보에 묶으며 완료한 같은 설치/CPU 보관·OS/reset·선택 기능을 반복하지 않는다. **첫 배포판은 미완료**다.
