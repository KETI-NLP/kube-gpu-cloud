# 원래 제어 TLS와 임시 자격 writer 연결

2026-11-07 · 기반 `d89a6ec6` / v0.829 후속 / schema068.
[현재 상태](status.md) · [검증](../evidence/original-control-credential-stage-2026-11-07.json).

## 실제 기동에서 확인한 원인

같은 설치986·Draft/profile/route·GET-only8개를 유지하고 새 attempt/stage의 두 원래 bootstrap을 한 번씩 전송했다.
현재 native 권한 검사와 읽기 전용 infrastructure 준비를 통과했지만 두 자식 모두
`bind_original_operating → stage_write`에서 `OriginalCredentialStageRejected`, 원래 exit1로 종료했다.
첫 `operating-ca.pem` 쓰기의 이름 검사에서 거절됐으며 S1·이미지 child·native activation·GPU·예약은0이다.
권한 부족이나 driver 문제가 아니며 실패한 packet을 재전송하지 않았다.

기존 제어 binder는 `operating-`/`observation-` PEM5개씩을 쓰지만 원래 tmpfs writer는 이전7개 이름만
허용했다. 앞선 binder 시험은 TEST writer로 파일을 작성해 실제 writer와의 결합 누락을 발견하지 못했다.
이번에는 binder부터 원래 writer·자격 custody·실제 로컬 TLS까지 연결한 시험으로 공백을 닫았다.

## 구현과 유지한 경계

`runtime_original_native_frame.py`의 `STAGE_CONTROL_FILES`는 두 명시 모드의
`ca`, `server_certificate`, `server_key`, `controller_certificate`, `controller_key`라는
정확한10개 이름만 허용한다. 임의 prefix/glob/외부 경로나 source 키 파일은 허용하지 않는다.
각 제어 파일은 기존 TLS reader와 같은64KiB 상한이며 기존7개 설정/자격의2MiB 상한은 유지한다.

원래 root 소유·0700 TMPFS 판정, 열린 원래 dirfd/현재 pin, `O_EXCL|O_NOFOLLOW`, 0600/nlink1,
완전 쓰기·fsync·현재성 재검사와 부분 실패 원문 보존을 유지했다.
같은 stage의 재시작은 기존 파일을 덮거나 지우지 못한다. issuer/source·회계·기동 허용 정책은 바꾸지 않았다.

변경은 원래 caller가 packet에 전송하는 공식 installer frame1개다.
노드의986 package payload에는 이 `scripts/` 파일이 없으며7 wheel/native/45자료·source binding은 그대로다.
변경 없는 두 노드 설치나 source 키/epoch 회전은 필요하지 않다. 새 caller는 검토·커밋된 최신 frame을
새 명시적 attempt/stage에 전송해야 하며 이전 packet/FD를 채택하지 않는다.
같은 설치 전체 후보의 P2 수용이 완료됐다는 뜻은 아니다.

## 실제 정리와 검증

같은 원래 caller에서 두 exit1/ready0·미예약을 확인하고 자기 pipe를 닫았다.
이번 holder2/egress2만 UID/RV 조건으로 정리하고 quota0·기존 정책 inventory를 확인했다.
별도 RO helper에서 각 원래 Pod UID mount/Memory 자격 부재·underlying stage 빈 상태·
이번 S1 부재·새 native root 빈 상태·daemon log 부재를 확인했다.
원래 로컬 gateway forward와 API client도 종료했다. GPU 반환·fence 권위로 이 부재를 사용하지 않는다.

정리용 개인 wrapper의 모듈 import 누락과 문자열 변수의 metadata reader 가림은 첫 pipe/DELETE 전에
발생했다. 원래 오류와 이미 작성한 실패 단계 기록을 보존하고, 미요청 정리 구간만 같은 caller에서 재개했다.
불명확한 DELETE를 재발행하거나 원래 실패 기록을 성공으로 고치지 않았다.

중앙35테이블은 동일하고 같은 Draft1/배치/route·GET-only8 UID·중앙/gateway·node boot/helper가 현재다.
기존 source119파일·은퇴 S1/immutable 차단·SQL001..068·uv.lock·원본11/동결45/내구92를 보존했다.
보존35DB는 기동/migrate하지 않았다.

## 시험

관련7전체파일 **317수집/317실행/317통과·신규39**, 실패/오류/skip/중복0·프로세스별 경고2다.
실제 dirfd/파일·O_EXCL/fsync·로컬 TLS/loopback·동시 생성·부분 쓰기/경로 교체·재시작·
원래 packet/현재 권한을 검증한다. root/tmpfs 양성은 TEST이며 실제 GPU/host 수용과 구분한다.
실제 kernel fstatfs 조회 시험은 별도로 유지했다. 새 `/tmp` 시험 범위의 PG pidfile0을 확인했다.
Ruff/check·format2파일·mypy1모듈을 통과했다. 전체 저장소 수집/전수·추가 설치본 검증은0이다.

초기299는297통과/새 TEST2실패였다. fake stat의 root 소유와 실제/effective UID 가정을 일치시켜
TEST fixture만 보정했고 제품 소유권 검사는 완화하지 않았다. 별도2건 진단 실패도 원문을 보존했다.
이후18개 실패/경쟁 사례를 확장한 최종317만 집계한다. 예비·진단·직전150/808을 더하지 않는다.
원래 파일35사례→최종74사례와 나머지6파일243사례로 신규39/고유317을 대조했다.
개인 runner의 신규 수21 상수는 옛 예비 수였으며 원래 결과를 수정하지 않고 별도 정정 자료에 기록했다.

## 다음 필수 P1 → P2/P3

이 수정의 실제 새 원래 수명/S1 통합은 아직이다. 변경 없는986 공급·GET8 설치·source 회전이나
사고/driver/reset 작업을 반복하지 않는다. 현재 입력·같은 Draft/profile/route와 원래 현재성 검사를 사용해
새 명시적 attempt/stage에서 예약 전 내구 S1 → 같은 GPU 계산/독립 raw·headACK →
긍정적 종료/재실행 차단 → 기존 중앙 비영 usage/원장/Credit·예약/보류/claim 반환을 수용한다.
그 뒤 지원 다중노드/장애 P1, 동일 설치 P2 사용자 여정, P3 복원/고정RC·전수를 마친다.
