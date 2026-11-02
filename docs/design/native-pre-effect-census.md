# GPU root 효과 전에 원래 호스트 FD/VMA 검사

2026-11-02 · 기반 `e58209f8` · v0.829 후속 / schema066.
[검증](../evidence/native-pre-effect-census-2026-11-02.json) ·
[직전 실제 d51aa/source4](operating-early-infrastructure-alignment.md).

## 실제 사전 진단

같은 기존 RO helper/노드/boot·설치된 모듈 SHA를 확인해 두 노드에서 각1회 기존
host task/FD/VMA 함수를 호출했다. `/dev`는 stat만 하며 장치를 열거나 GPU/BPF/서비스·
호스트 파일·source/DB를 변경하지 않았다. W1은579프로세스/2975task inventory 뒤
FD 단계에서 GPUDeviceMappingsError로 거절됐다. 구체적인 FD 소실/변경/권한 원인은
이 기록만으로 확정하지 않는다. Spark는559프로세스/2880task의 FD69698/VMA115273
항목과 마지막 cut 일치를 관측했다. 보호 FD/VMA689/399는 thread 표의 반복 항목이며
작업/할당/GPU 개수가 아니다. helper의 읽기 진단이지 원래 owner·커널 custody나
물리 fence/반환 증거는 아니다. 이 실패를 GPU 사용0/반환으로 해석하지 않는다.

## 구현 계약

기존 엄격한 foreign-FD/VMA 검사는 root 프로그램 장착 이후 실제 grant 전 custody에서
수행됐다. 원래 host 상태가 이미 읽기 불가/부적격이면 root 효과 뒤에야 실패할 수 있었다.
`OriginalGPUHostRuntime._install_boundary`의 최초 경계 생성 전에 같은 검사를 실행한다.
같은 원래 creation lease·PID1·root/parent FD·정책·cgroup namespace·현재성으로 검사
전후를 검증한다. 사전 함수는 반환 영수증·양성 상태·cache·프로그램·slot·새 이력을 만들지 않는다.

기존 검사 본문을 함수로 공유했다. `self.lease.owner`/`self.policy`를 명시 인자로 바꾼
것 외 AST가 동일하다. 전체 task cut·FD/VMA·birth/cgroup·원래 인프라 허용·마지막 cut
검사를 삭제·완화하지 않았다. 장착 후 실제 grant 전의 기존 `_original`/엄격한 census도
그대로 실행한다. 사전 통과는 현재 중앙 권한/기한 검사·커널 장착/실효성·후속 grant 검사를
대체하지 않는다. 새 authority profile/API/회계기는 없다.

사전 실패 시 root installer를 만들지 않아 원래 deny slot·program load/attach·GPUKernelAttempt가
없다. 원래 metadata daemon stop은 가능하다. 기존 S1 선행 reference를 삭제하거나 이미
장착한 경계/Unknown 효과의 owner slot을 해제하는 변경은 아니다. 기존 경계 재시작은
같은 원래 객체/이력을 유지하며 후속 custody를 재검사한다.

## 시험·공급·실제 배포 구분

제품2모듈/TEST2파일 변경이다. 최종 관련13전체파일 **922수집/922실행/922통과·신규18**,
별도 collect-only922/실행0/동일 ID·실패/오류/skip/중복/잔여 `/tmp` PG0·경고2,
source19 SHA·Ruff check/format4·mypy2(import 추적 제외)를 확인했다.
사전 전/중/후 current 오류3종·외부 포트5종·kernel/slot/원장 무효과·metadata 정상 종료,
기존 동시32/install 응답 유실/worker 재시작/Owned 정리·foreign FD/VMA 거절을 포함한다.
privileged root/PID1/BPF 양성은 TEST다. 초기 선택20은 최종 일부로 합산하지 않으며
직전811/577/84를 현재 소스의 전수로 표시하지 않는다. 프로젝트 전체 수집/전수0다.

고정161도구로 새933/0e1435d6afd7의 제품7wheel+기존31의존을 offline 빌드했다.
이전 d51aa payload에서 agent2모듈만 바뀌었고 추가/삭제0이다. 기존 native 구현을
같은 전체 Python payload에 결합해 양 아키텍처3바이너리씩/V6 각45artifact·933파일을
독립 대조했다. 공개9자료를 backup의 `release-native-preflight-0e1435d6afd7`에 보존했다.
자격·키·DB 데이터 포함0·새 공급물의 실제 node/중앙 배포0이다.

audit146은 직전 audit415 SHA·이번 소스/시험/원래 검사 AST·공급·실제 RO 진단/공식
조회 증거를 연결한다. 직전 스냅샷 이후 이미 커밋된 문서8개는 HEAD와 따로 대조했다.
실제는 d51aa/source4·공식GET4/옛401×4/원문92·Unknown6/예약 활성·보류180/청구0/GPU2,
제품 API/DB/PVC/중지0/가드2/GET4·이전 키/epoch/Gap 유지다.
SQL001..066·uv.lock·원본11/동결45·보존35DB는 유지한다.

## 다음 필수 수용

변경된0e14 공급물의 같은 승인 범위 실제 설치/현재 build binding/중앙 payload 연결이
필요하다. 변경 없는 d51aa의 완료 설치/FIRST/CAS를 반복하는 작업이 아니다.
P1-O3/R2의 원래 native/전향적 독립 물리 제어 인계와 실제 실패·경쟁·재시작,
현재 적격 범위/권한/정상 예산의 같은 개발 GPU 실제 LWS/NRI/raw/archive/headACK·
독립 allocation/반환 심사·기존 중앙 비영 정산·다중노드로 이어간다.
이후 동일P2 공식 API/CLI/worker와 P3 배포/장애/복구/고정RC 전수가 남았다.
Unknown 강제 해제·새 DB/quota/물리 별칭 우회·추가 GPU 필수 요구·반복 승인·
선택 기능 확대는 하지 않는다. 첫 배포판은 아직 미완료다.
