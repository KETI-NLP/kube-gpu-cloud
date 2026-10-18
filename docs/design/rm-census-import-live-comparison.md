# 동일 실행의 RM census·자기 import root 실제 비교

2026-10-18 KST·개발 v731 추가 실제 검증. main/source f6f698f/schema062 고정. [봉인 원문·독립 대조](../evidence/rm-census-import-live-comparison-2026-10-18.json). **새 physical backend·실제 사용자 GPU 계산/S1·중앙 비영 정산 수용은 아니다.**

## 승인·현재 환경과 구현 범위

이전 승인된 동일 Spark helper·같은 설치의 자기16KiB NO_MAP export/import 범위를 사용했다. 이번 차이는 이미 검증한 자기 참조 단계와 RM census를 **같은 단회 실행에서** 함께 측정한 것이다. 새 hook/map/program/pin·권한/Pod/mount/RBAC·설치/OS/driver/런타임·source/key/epoch 변경0이다. 완료한 V6 owner-loss 전체 실험을 반복하거나 새로운 관측 코드를 host에 설치하지 않았다.

기존 source pin/current guard로 node UID/boot·helper 원래 UID/image/Ready/restart2·제품718 원래4Pod UID/image/Ready/restart0·설치 package/native 입력을 검사했다. 전후 host guard에서 기존22prefix/196source SHA·parent inventory·Python pin/route leaf 상태를 대조했다. 같은 boot/kernel과 exact580.178.04에서 설치된 helper 함수만 사용했고, 진단 조합 코드는 메모리 전달·package overlay/host 파일 쓰기0이다. 실제16KiB 할당과 자기 metadata root8개 생성/종료가 있었으므로 “driver 무효과/전체 읽기 전용”이라고 표시하지 않는다.

## 실제 단회6단계

모든 단계는 서로 다른 fresh census이며 응답 실패를 재시도한 것이 아니다. 각 census는 자기 metadata session을 닫은 뒤 다음 단계로 진행했다. 아래는 동일 프로세스의6필드 중 private/shared-owned/shared-duped이며 protected3필드는 항상0이었다.

| 단계 | private | shared-owned | shared-duped | 성공 응답을 받은 자기 import root |
| --- | ---: | ---: | ---: | --- |
| metadata만 | 0 | 0 | 0 | 아직 import 전 |
| 자기16KiB 할당 | 16384 | 0 | 0 | 아직 import 전 |
| export/import 유지 | 0 | 16384 | 0 | 유지 |
| exporter root 종료·export FD 유지 | 0 | 0 | 0 | 아직 닫지 않음 |
| export FD 둘 종료 | 0 | 0 | 0 | 아직 닫지 않음 |
| import root 종료 | 0 | 0 | 0 | 종료 |

**조회6필드가0이어도 성공 응답을 받은 자기 import root를 아직 닫지 않은 단계가 실제 존재했다.** 원래 source/root·성공한 import 호출·자기 FD만 유지/종료했으며 foreign FD/handle을 발견·재채택하지 않았다. 이것은 census가 모든 참조의 완료를 직접 표현하지 않는 실제 경계다.

다만 이번에는 같은 실행의 V6/SGT/DMA/exporter-private capture를 붙이지 않았다. 따라서 import root 유지가 물리 backing의 현재 상태를 직접 증명한다거나 최종 API/FD 종료가 실제 물리 반환을 증명한다고 주장하지 않는다. **과거 v726의 별도 root/capture를 이번 원문과 결합해 동일 실행의 반환 증거로 만들지 않는다.** [직전 CPU helper 모델](rm-census-source-cases.md)과도 실제/모델을 구분한다.

실제 comparison·전후 host exec 모두 exit0/stderr0이다. 자기 root/FD를 consume-before-I/O로 정리하고 원래 FD 집합 복귀를 확인했다. 이 정리는 자기 API/FD 수명 검증이지 GPU 전체 반환·fence·원래 Unknown 해제가 아니다. 현 제품 TLS/DB/PVC·Unknown row는 새로 조회하지 않았으며 DB35/SQL/회계 접근0이다.

## 로컬 실패 시험·초기 실패 보존

진단 조합은 로컬 MODEL 포트로 정상·open/부분 root·할당/응답·6단계 sample/current 실패·네 cleanup 실패를 시험했다. **17선택/17실행/17통과**, 자기 자원 cleanup 진행·최대1회 효과·실패 뒤 결과 발행 금지를 확인했다. 이17개는 실제 GPU 고장 주입/새 pytest 수가 아니다. 기존 root/FD 공개 ABI 함수와 제품 contract는 수정하지 않았다.

최초 로컬 scope loader는 synthetic module의 `__file__` 누락으로 external 요청 전에 exit1이었다. 그 실패를 보존하고 module metadata만 보정했다. pin/current 조건 완화·실제 comparison 재시도0이다. 최종 실제 단회 비교의 원문/의도/전후 guard·local MODEL 결과와 독립 audit를 대조했다.

## 다음 개발·시험과 보존

**P1-O3/R2:** census0을 새 물리 권위로 승격하지 않는다. 실제 사용자 실행 신원에 묶인 위임/import/지연 참조의 완료를 같은 원래 source/S1·독립 allocation/end/fence/전체 FD-VMA와 연결하는 적격 구현/관측 지점이 필요하다. 같은 실행 capture 부재를 과거 테스트나 서명/ACK로 채우지 않는다. unrelated 모든 kernel client 부재/global heap0 조건도 추가하지 않는다. 이어 실제 사용자GPU/LWS/기존 중앙 비영 usage/release·원장/Credit·지원 다중노드→동일 설치P2→고정P3/RC다.

main/source1713·SQL001..062/uv.lock·원본11/동결45·oldGap/Unknown180을 보존한다. 새 생산/TEST/pytest0·같은 전수57080은 별도 실행 중이며 이17개/6관측을21525건에 가산하지 않는다. 문서 branch만 검증/검토/커밋하고 원래 source reader 실제 종료 전 main 통합/전체 통과 승격0이다. 첫 팀 배포판 미완료다.
