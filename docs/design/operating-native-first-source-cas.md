# 두 노드 FIRST 입력과 원래 source의 새 build CAS 실제 수용

2026-11-02 · 기반 `cdd85166` · v0.829 후속 / schema066.
[검증](../evidence/operating-native-first-source-cas-2026-11-02.json) ·
[완료한 설치](operating-native-capsule-install.md).

## 실제로 이어진 경로

이미 설치한 W1/Spark의933/`45e866c0`를 그대로 사용했다. capsule 공급/노드 설치·이전 gateway/RBAC
철회를 반복하지 않았다. 제품·공개 script·TEST·SQL 변경0이며 기존 공식 CLI로 다음을 수행했다.

1. 노드별 FIRST layout29개·빈 `state/native-runc`·독립 native journal seed2개·원래 Canal CNI6파일·
   공개 도구8개를 새 prefix 안에 배타 준비했다. 별도 기존 RO helper가29디렉터리 pin·빈 root·
   seed/파일의 원래 inode/모드/SHA·45artifact/933제품 파일을 독립 대조했다.
2. 현재 R2 source4의 등록/revision1·세션/retained/ACK0과 진행 중 명령0을 독립 확인했다.
   **원래 source ID4개를 유지**하고 같은 새 설치 manifest/build용 epoch·공개 키·authority binding을
   기존 material v2·expected-revision CAS로1→2 연결했다. 새 tenant/project/physical ID나 DB를 만들지 않았다.
3. source당 공식 prepare→register→정확 register replay→FIRST, 총16 CLI exit0을 수용했다.
   정리 뒤 별도 helper의 새 source 현재 등록4·옛 자격401거절4·새82파일 해시와 중앙 API 역할의
   verify-full TLS READ ONLY 조회에서 같은 ID/본문/revision2·미철회·진행 중 명령0을 대조했다.

공통 prefix는 `/var/lib/gpu-platform/runtime-pilot-45e866c02fae97e62b37179c5f3256af`,
새 source parent는 그 안의 `prospective-sources`, 공개 도구는 `tools`다.
두 노드의 원래 source 이력123/124파일, 합계247파일은 CAS 뒤에도 원래 SHA와 같았다.
새 source는 노드당41파일씩, 총82파일이다. 이전 키/epoch/원문/Gap은 보존했고 과거 원문을 재서명하지 않았다.

## 입력과 권위의 구분

| 현재 대상 | 실제 수용 수준 |
| --- | --- |
| 새 host 설치933/45e866c0 | 양 노드 설치 및 이번 FIRST 파일 준비 완료; 비활성 |
| allocation/운영 반환 source4 | 같은 ID/revision2·새 build binding·인증·빈 FIRST 확인 |
| 중앙 image933/3ab4e174 | 기존 설치 유지, 새 image rollout0 |
| native/root/GPU 수명 | 원래 live FD custody·prospective 제어 인계·GPU 실행·반환/정산 미수용 |

네 새 source 모두 central session0·retained0·ACK0·quarantine false다. **현재 등록 확인은 양성 head
확인이 아니다.** register replay는 원문 재전송 수용이 아니며 빈 outbox/native root·키·경로 pin은
실제 GPU allocation/fence/반환·소유권이나 이전 Unknown의 복구 증거가 아니다.
새 source는 다음 적격 실행 전에 연결한 사전 선언이다. 과거 누락을 새 epoch로 소급 증명하지 않는다.

source4의 정상 등록·CAS·감사 DB 쓰기는 실제 발생했다. DB 쓰기0으로 기록하지 않는다.
중앙 usage/release·원장·Credit 경로는 그대로이며 회계 쓰기·Unknown/보류·quota 해제0이다.
ExecutionUnknown revision6/예약 활성·Credit 보류180/청구0·각 quota GPU예약2를 공식 GET4/4로 확인했다.

## 실제 영향과 정리

효과 전 현재 사용자·cluster/namespace/node/helper UID·boot·Ready·원래 설치 bytes·빈 FIRST 경로·
system quota0을 확인했다. 같은 승인 범위에서 hostPID는 false, capability는 SYS_CHROOT 하나로 줄이고
RW mount도 새 prefix 하나로 좁혔다. RO host root·GPU0·SA token 비장착·Never pull/restart를 유지했다.
FIRST 준비 Pod의 egress는0, source CAS Pod만 같은 API Pod/Service IP의8443에 한정했다.
노드별 순차 실행으로 기존 CPU2/2Gi 한도를 지켰다. RBAC·node/driver·상주 서비스 변경0이다.

FIRST 준비의 임시4객체와 source 연결의 임시4객체, 총8객체를 원래 UID/RV 조건으로만 정리했다.
서버 dry-run8·CREATE8·DELETE8·최종 system quota 사용0이다. 응답 유실 재전송/재생성은 없다.
준비 파일/키/새 source parent·원장은 보존한다. Pod404/정리로 물리 반환을 추정하지 않는다.
임시 기존 issuer의600초 operator JWT는 job 메모리/자기 emptyDir에서만 사용 후 제거했다.
source private key/token과 native seed는 host 원래 새 private 경로 밖으로 반출하지 않았다.
원래 CNI credential은 host 내부 hash/pin만 검사하고 복사/출력하지 않았다. 자기 emptyDir만1777로
준비했으며 host `/tmp`는 바꾸지 않았다. GPU/BPF/CNI 실행·새 daemon/unit·reset·driver 변경0이다.

첫 RO 사전 조회는 wrapper의 `opened(directory=...)` 인자 누락으로 읽기 단계에서 중단됐다.
원문은 보존하고 wrapper 인자만 보정해 별도 qualified 출력에서 동일 검사를 완료했다.
제품 guard/권한/보호 조건은 바꾸지 않았고 layout/key/CNI/CAS 효과는 각각 첫 원래 시도에서 완료했다.
최종 제품 API/scope-worker/DB/PVC·central user-worker replica0·gateway0/catalog10부재·가드2와
원래92파일을 보존했다. 더 높은 kubeconfig나 추가 GPU를 요구하지 않았다.

## 시험·보존·다음 필수 티켓

고정4760 source SHA의 겹치지 않는5파일122 +5파일333, 합계 **10전체파일455수집/455실행/455통과**다.
신규0·실패/오류/skip/중복/잔여 임시PG0이다. layout/root/seed/CNI의 변조·경쟁·partial·유실/재시작
거절과 기존 material v2/CAS/원래 source binding/FIRST·인증·정리 검사를 포함한다.
별도 collect-only455/실행0·Ruff check/format12·mypy2(import 추적 제외) 통과다.
외부 양성은 TEST이며 실제 source CLI16/등록·키·파일 준비와 pytest 수를 합산하지 않는다.
직전84/516도 가산하지 않는다. 현재 프로젝트 전체 수집/전수0·첫 배포판 미완료다.

비공개 audit157참조 SHA `ea855de622e4b02c4deeda5c278f3c3609c5519b8f29051c046b65ba41cb7fbf`와
직전86참조·SQL001..066·uv.lock·원본11·동결45·보존35DB·`pilot_gateway_cpu.py`를 대조했다.
보존35DB 기동/migrate0·새/tmp 시험만 사용했다. 공개 기록에 자격/개인 키/관측 원문은 없다.

**다음 P1-O3/R2:** 완료 설치·FIRST 파일 준비·source4 CAS를 반복하지 않는다. 같은 새 prefix와
revision2/원래 키를 원래 `OriginalInstallerStartup`/Go child/`FirstPilotDriver`의 실제 live FD 수명에
연결한다. 현재 boot/인프라 소유권·source 현재성과 원래 native prospective 제어 인계/실패·경쟁·
재시작을 검증하고, 정상 적격 수용 세대의 실제 GPU/LWS/NRI/raw/archive/headACK/current·유실/재전송/
재시작·독립 allocation/반환 심사·기존 비영 원자 usage/release/원장/Credit/claim·다중노드를 수용한다.
중앙 image도 같은 새 payload로 일치시킨다. 이후 **동일 설치** P2 공식 API/CLI/worker 여정→
P3 장애/upgrade/backup·restore/RPO·RTO/runbook/고정RC전수다. 옛 Unknown 임의 해제/별칭 우회0이다.
