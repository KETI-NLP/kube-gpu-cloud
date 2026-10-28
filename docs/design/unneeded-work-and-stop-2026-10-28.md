# 불필요 실행 조사와 Spark Ollama 정상 중지

기준 `a18a2dee` / v0.829 후속 / schema064. [실제 검증](../evidence/unneeded-work-and-stop-2026-10-28.json). 사용자 요청에 따라 실행 상태와 미정산 기록을 분리했다. Rancher 이동·GPU reset·새 설치는 하지 않았다.

## 실제 상태와 조치

UTC 2026-10-28 12:49:03의 조회에서 전체 클러스터 LWS0, 두 GPU 노드의 Pod84개 중 `nvidia.com/gpu` 요청/limit Pod0이다. 원래 LWS UID `f3ee97b5-942d-4a4f-9880-9f6b02c06379`도 없다. 두 노드의 NVIDIA compute 목록은 빈 값·조회 exit0, 순간 GPU utilization0이다. Spark memory 조회는 N/A이며 이를0으로 바꾸지 않는다. 이 진단은 전체 backing 반환·미래 실행 차단·정산 증거가 아니다.

Spark의 별도 `ollama.service`는 active/running·MainPID2149였다. `packages`, `scripts`, `deploy`, `tests`, `pyproject.toml` 검색에서 Ollama 사용을 찾지 못했고 systemd RequiredBy/RequisiteOf/BoundBy/TriggeredBy는 비어 있었다. WantedBy=graphical.target·enabled·Restart=always였으나 누가 이 invocation을 시작했는지는 확정하지 않는다. 플랫폼 필수 의존성이 아닌 별도 서비스로 판단했다.

기존 Spark 서비스 중지 승인과 이번 요청에 따라 현재 subject/exec 권한·node UID/boot·toolkit helper UID/image/container/restart·RO host mount를 전후 대조했다. 정확한 unit ID/FragmentPath/InvocationID/MainPID/역의존성을 직전 재검사하고 **`systemctl stop ollama.service` 정상1회**를 실행했다. exit0·inactive/dead·MainPID0이다. 응답 유실 후 중복 stop·PID kill·disable/mask·설정 파일 수정은 없다.

gdm·nvidia-persistenced·RKE2 agent·Docker·containerd의 active 상태/MainPID/InvocationID와 조회 속성은 전후 같다. Spark graphics 목록은 전후 Xorg125MiB·gnome-shell18MiB 두 행이다. 계산 작업과 구분하며 GUI 종료나 graphics 메모리0을 이번 성공 조건으로 두지 않는다. Rancher·관리 Pod·DB/PVC·source/Unknown/Credit/예약 변경0이다. DB를 다시 조회하지 않아 전체 DB 불변 지문을 새로 확인했다고 주장하지 않는다.

부팅 시 자동 시작 설정은 **enabled로 유지**하므로 이후 재부팅/명시 start로 다시 시작될 수 있다. 필요하면 Spark에서 `sudo systemctl start ollama.service`로 원복한다. 모델 파일은 삭제하지 않았다. 정상 중지의 OS 로그 같은 부수 효과까지0이라고 주장하지 않는다.

## 원인 구분과 다음 개발·시험

[원래 조사](first-admission-recovery-hardening-v0619.md)에 따르면 10월13일 중앙 Create 발행 직후 `CurrentDependenciesOrRanksUnverified`로 health stop이 발생했고 같은 Delete가 ApiAbsent를 기록했다. 원래 holder도 그날 DeadlineExceeded로 끝났다. **ExecutionUnknown은 계속 실행 중이라는 뜻이 아니다.** 당시 정확한 내부 health 예외는 미기록이므로 Ollama·AMD·Rancher 권한을 원인으로 단정하지 않는다.

원래 startup은 S1/runtime activation·journal 생성 단계 이전에 중단됐다. 중앙 외부 발행과 내구 복구 입력 확보 사이의 실패 구간이 핵심이다. owner/FD 소실 뒤 누락된 signed 원문을 새 source로 만들거나, API/compute 부재·Ollama 중지를 원래 물리 반환으로 올리지 않는다. 별도로 재현한 current 경쟁과 부분 receipt로 stop이 막히던 결함은 이미 [기존 중앙 취소 경로](partial-admission-central-stop.md)에서 보정됐다. 이번은 그 구현 반복·과거 정산 강제 해제가 아니다.

명시 Kubernetes metadata/exec 명령은 조사18+중지15=**33개/exit0 33개**다. discovery 내부 HTTP 수는 이 숫자로 주장하지 않는다. 입력4395파일 SHA가 실제 조치 뒤에도 같다. SQL001..064·uv.lock·원본11/동결자료 유지·제품/scripts/TEST 변경0·새 pytest 수집/실행/통과0·전체 회귀0·새PG/보존35DB 접근0·감사48참조다. 과거331/173/전체 회귀를 이번 통과로 합산하지 않는다.

다음 필수는 **P1-O3/R2 발행 전 내구 guardian/복구 입력과 적격 실제 allocation/end/fence 생산 경로**다. 같은 서비스 정지·원문 탐색·관리 이동의 반복으로 대체하지 않는다. 같은 실행의 P1-O2 source/S1/Raw/archive/headACK·유실/재전송/재시작/current·중앙 비영 GPU/LWS 정산·지원 다중노드→동일P2/P3·고정RC·최종 전수는 남는다. 이번 정상 중지는 GPU 수용·첫 배포판 완료가 아니다.
