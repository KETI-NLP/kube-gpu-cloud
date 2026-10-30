# 첫 배포판 차단 원인과 반환 계약 결정

후속 사용자 승인으로 [첫 배포 운영 계약](first-release-operating-contract.md)을 적용해 개발을 재개했다.
아래의 결정 대기/blocked는 그 승인 전 이력이다. 기존 물리 backend의 한계를 지우거나 그 검사를 완화한 것은 아니다.

2026-10-30 · 기준 `706bbe7a` · 개발 v0.829 후속 / schema064.
[검증](../evidence/release-backend-feasibility-decision-2026-10-30.json) ·
[기존 적용 범위](first-release-backend-applicability-915.md).

## 결론

현재 P1-O3/R2의 차단은 Kubernetes 권한이나 추가 설치 승인이 아니다.
현 제품의 유일한 긍정적 반환 backend는 NVML ALL3와 명시 architecture9/10에 의존한다.
현재 Spark R580은 그 입력을 지원하지 않고, TITAN RTX는 해당 backend의 적용 범위 밖이다.
이 사실은 기존 실제 관측과 고정 library SHA에 대한 판정이며 이번에 실제 GPU/API를 재호출한 결과가 아니다.

기존 Root-Free 수집에 단순히 성공 플래그를 추가하면 해결된다는 가설도 수용할 수 없다.
아래 새 공개 소스 확인과 기존 회귀를 근거로 **현재 확보한 계약/관측만으로 새 물리 반환 권위를 구현하지 않는다.**
이는 모든 NVIDIA backend가 불가능하다는 결론이나 H200/새 클러스터가 필요하다는 결론이 아니다.
지원 계약이 없는 상태를 반복 승인·설치·진단 증분으로 해결한 것처럼 표시하지 않는다.

## 이번에 새로 확인한 소스

삭제된 과거 `/tmp` 자료를 복원한 것이 아니다. NVIDIA 공식 tag580.178.04의 공개 archive를
새로 내려받았으며 SHA256 `f30d4c20feda9f570a69084573a72423067e1e2d46c50ca58c391664872a9e01`이
기존 봉인과 같았다. private Raw/자격/옛 disassembly는 복구·재감사하지 않았다.

- [GSP Free](https://github.com/NVIDIA/open-gpu-kernel-modules/blob/580.178.04/src/nvidia/src/kernel/vgpu/rpc.c)의
  `rpcRmApiFree_GSP`는 FREE RPC의 응답을 기다린다. 응답 관측과 대상 backing 전체 반환은 다른 주장이다.
- [host 자원 정리](https://github.com/NVIDIA/open-gpu-kernel-modules/blob/580.178.04/src/nvidia/src/libraries/resserv/src/rs_client.c)의
  `clientFreeResource_IMPL`은 RPC 상태 assertion 뒤에도 `objDelete`로 진행한다.
  따라서 host 객체 소멸만으로 RPC 성공을 대신 입증하지 못한다.
- [메모리 descriptor](https://github.com/NVIDIA/open-gpu-kernel-modules/blob/580.178.04/src/nvidia/src/kernel/gpu/mem_mgr/mem_desc.c)의
  `memdescFree`는 `RefCount > 1 && Allocated == 1`이면 deferred 표시 뒤 반환한다.
  `memdescDestroy`는 마지막 descriptor 참조에서 deferred free를 다시 수행한다.
  그러므로 모든 관측 alias/Root의 성공 응답이 있다는 사실도 그 backing의 마지막 참조/실제 해제와 동일하지 않다.

이는 공개 소스의 구체적인 분기 확인이다. 현재 loaded module의 전체 의미, GSP 내부 전체 구현,
모든 export/위임/지연 참조 또는 해당 실제 실행의 완전성을 검증한 것은 아니다.
함수 entry/return을 추가 수집하기만 하면 그 공백이 해소된다는 주장도 하지 않는다.

## 검증과 유지한 경계

제품/script/기존 TEST 수정 없이 관련4전체파일 **131수집/131실행/131통과**,
실패/오류/skip0·경고2·JUnit46.104초·부모47.512초다.
구성은 critical-path5 / driver74 / backing-obligations34 / Root-Free18이다.
관련 시험은 합성 GPU/Root 입력과 로컬 TEST ELF를 사용한다. 실제 GPU 수용이 아니다.
공개 소스 assertion8개는 pytest8개가 아니며 131에 가산하지 않는다.

실행 전후 tracked4498 SHA가 같고 원래 pytest/runner는 exit0로 종료했다.
이번 전체 프로젝트 수집/전수 실행0·새 `/tmp` PG pidfile0·실제 cluster/GPU/35DB 작업0이다.
이전610·32,270 수집 이력을 이번 현재 전체 통과로 합산하지 않는다.
SQL001..064·uv.lock·원본11/동결 자료·Unknown/Credit/slot·기존 중앙 회계는 변경하지 않았다.
개발915/e786 미공급·실제 Spark915/8863·중앙317은 그대로이며 이번에 새 current 검증했다고 쓰지 않는다.

## 다음에 필요한 결정 — 임의로 목표를 바꾸지 않는다

현재 조건을 그대로 지키는 경로는 **이 두 장비/driver에서 해당 실행의 공유·지연 backing까지
입증할 수 있는 생산용 완료 계약과 관측 방법을 확보하고 적격 backend를 구현하는 것**이다.
현재 조사로 그 계약은 확보하지 못했다. 공급자 확인 등 외부 근거 없이 완료 날짜를 약속할 수 없다.

첫 배포판을 표준 클러스터 운영 계약으로 끝내는 다른 경로는, 독립적인 물리 backing 증명 연구를
첫 배포 필수 조건에서 분리하고 드라이버가 보장하는 실행 종료·재실행 차단·자원 소유권 반환의
구체적인 수용 기준을 다시 정하는 것이다. 이는 단순 구현 허가가 아니라 **제품 목표/정산 계약 변경**이므로
사용자 결정 전에는 적용하지 않는다. Pod 종료/404/관측 누락을 물리 반환으로 이름만 바꾸거나,
기존 Unknown/Credit을 timeout/SQL로 해제하는 변경은 어느 경로에서도 하지 않는다.

이 차단은 적용 범위 정정→종료 guard 보정→이번 조사까지 계속 남아 있다.
새 거절 검사/선택 진단을 늘리는 자동 진행은 중단하고 위 계약 결정을 요청한다.
기존 목표는 완료가 아닌 차단 상태로 기록한다. 외부 연락·driver 교체·reset·노드 변경은 하지 않았다.
계약이 확정되면 그 구현/실패·공유·경쟁·재시작 시험→같은 실제 GPU/LWS 비영 중앙 정산과
지원 다중노드→동일 P2/P3/RC·최종 고정 전수 순서로 재개한다.
