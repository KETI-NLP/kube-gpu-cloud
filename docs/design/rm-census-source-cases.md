# RM census의 실제 보장 범위 — 공개580 원문 helper CPU 실험

2026-10-18 KST·개발 v731 추가 검증. main/source f6f698f/schema062 고정. [봉인 원문·실제 종료/집계](../evidence/rm-census-source-cases-2026-10-18.json). **제품 구현 변경·새 backend·실제 driver/GPU 수용은 아니다.** 부분 진행 수치만을 위한 새 버전은 만들지 않았다.

## 목적과 입력

[v730의 정적 ALL/RM 연결](nvml-rm-scope-comparison-v0730.md)만으로 exact580의 관측 범위가 완전하다고 결론 내리지 않는다. 공개 NVIDIA580.178.04 archive SHA를 재검사하고 관련9개 파일을 archive bytes와 대조했다. PID 변환/일치·vidmem/sysmem 클래스 선택·메모리 집계 helper5개를 **원문 그대로** 추출해 MIT 고지와 함께 CPU C 모델에 연결했다. 실제 RM iterator/PID namespace·메모리 객체 대신 명시적 MODEL adapter를 사용한다. 실제 NVIDIA library/module 로드·GPU ioctl·host/클러스터 변경0이다.

## 실행 결과와 한계

| 조건 | 확인한 결과 | 해석 |
| --- | --- | --- |
| 변환 가능한 PID/같은 sub-PID | 일치·다른 sub-PID 거절 | helper 양성/부정 대조 |
| PID 변환 OBJECT_NOT_FOUND | PID match helper는 false | GET_PIDS가 그 오류만 제외하고 계속하는 분기는 별도 원문 대조이며 실제 kernel query를 실행한 것은 아님 |
| vidmem private·zeroFB sysmem | 각각16384바이트 집계 | 메모리 helper 양성 대조 |
| OS_DESCRIPTOR 클래스·zeroFB=true | 모델 자원1개/16384바이트를 유지해도6필드 집계0 | 실제 constructor/category 설정과 대조한 클래스 제외. **실제 사용자 실행 종료 후 같은 자원이 남았다는 실측은 아님** |
| shared-duped·protected shared-duped | owned/private0·duped16384 | owned-only 합계는 모든 참조와 같은 의미가 아님 |
| shared-owner | shared-owned16384 | 복제 참조와 구별 |
| nonzeroFB에서 sysmem | 집계0 | 이 조건을 Spark의 현재 zeroFB 상태라고 주장하지 않음 |

정확한 원문의 `_gpuConvertPid`/`_gpuMatchClientPid`/두 클래스 predicate/`_gpuCollectMemInfo`5개 bytes/SHA가 초기·최종 C 파일과 같다. 실제 class 상수6개와 OS_DESCRIPTOR constructor/category 설정을 대조했다. stub가 실제 driver 객체/수명/iterator를 증명하지 않으므로 이 실험은 **조회 helper의 조건부 의미를 검증하는 반례 모델**이다. 실제 driver bug나 모든 대안 불가능의 증거가 아니다. 전체 kernel client 부재/global heap0도 요구하지 않는다.

최초 MODEL adapter의 opaque Heap typedef 누락으로 compile exit1·사례 실행0이었다. 원문 helper는 바꾸지 않고 adapter typedef만 보정해 strict C11/Wall/Wextra/Werror·AddressSanitizer/UndefinedBehaviorSanitizer 빌드 exit0을 확인했다.

sandbox에서의 최초10개 프로세스는 LeakSanitizer가 ptrace 환경을 거절하여 모두 exit1·수용0이었다. 원문 stdout/stderr·실패 결과를 보존했다. **같은 바이너리 SHA·같은10사례·같은 ASan/UBSan/LSan 설정**을 비추적 환경에서 실행해 **10선택/10실행/10통과·각 exit0·stderr0**을 확인했다. sanitizer 비활성화·성공 기대값/제품 변경0·초기10건 통과 가산0이다. 이10개는 C 모델 사례이지 새 pytest 수/전체 회귀/실제 GPU 통과가 아니다.

## 이번에 확정한 경계와 다음 개발·시험

RM USER query와 NVML ALL의 후보 control이 비슷하다는 이유로 기존 diagnostic 원문을 전체 반환으로 재분류하지 않는다. 대상 client의 PID가 변환 불가/정리 중일 때의 관측 누락, 제외 클래스, 위임/복제/기존 pool·지연/GSP 완료는 **원래 실행 신원과 독립 완료 출처**로 해결해야 한다. metadata가0이라는 이유만으로 해결됐다고 표시하지 않는다. 반대로 모델의 제외 사례가 실제 독립 end/fence/전체 FD-VMA 뒤에도 남는다고 가정하지 않는다.

다음 **P1-O3/R2**는 이 구체적 누락/참조 경계를 원래 source/S1·allocation/end/fence/host FD-VMA에 연결할 수 있는 적격 구현/실제 관측 지점을 확인하는 것이다. 근거 없이 새 physical profile을 켜거나 kernel 보호·권한·driver 변경으로 우회하지 않는다. 이어 같은 실제 사용자GPU/LWS→기존 중앙 비영 usage/release·원장/Credit·지원 다중노드→동일 설치P2→고정P3/RC다. 기존 allocator/회계기·Unknown180/oldGap·SQL001..062/uv.lock/원본11/동결45는 그대로다.

같은 전수57080의 원래 coordinator/8worker는 별도 실행 중이며 main/source1713을 유지한다. 이번 모델 결과를21525건 전수에 가산하지 않는다. 실제 종료·전체 raw/JUnit/source 감사 전 최종 통과/문서 branch main 통합0이다. 첫 팀 배포판은 미완료다.
