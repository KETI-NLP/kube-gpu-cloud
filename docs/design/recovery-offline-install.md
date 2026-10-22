# v0.829 후속 — 복구 CLI의 완전 offline 설치 검증

2026-10-23. 기준 `9518473` / schema064.
[검증](../evidence/recovery-offline-install-2026-10-23.json) ·
[기존 outbox 계약](observation-outbox-custody.md) · [archive 복구 계약](restore-observation-archive-audit.md).

## 구현과 수용 경계

archive 복구 검증의 실제 console dispatcher는 `gpu-platform-deploy`다.
기존 문서의 `gpu-platform-server verify-restored-observation-archive`는 잘못된 경로여서 수정했다.
기존 release 설치·image 검사에 아래 세 **고정 help 명령**을 추가했다.
임의 plugin/명령 탐색·새 console entrypoint·네트워크/DB/원문 읽기·회계 효과는 없다.

```bash
gpu-platform-deploy verify-restored-observation-archive --help
python -m gpu_platform_agent.observation_outbox_backup capture --help
python -m gpu_platform_agent.observation_outbox_backup verify --help
```

current import 목록은 두 복구 module을 포함한42개다. 모든 import 파일 digest를 같은 wheel과 대조한다.
과거 schema062 profile39개와 옛 wheel의 top-level CLI27 검사는 그대로 두며 새 API를 요구하지 않는다.
현재 설치만 위 명령3개가 모두 성공해야 한다. 하나라도 import/명령이 없거나 실패하면 성공 receipt가 없다.
실제 복구 데이터를 다루는 명령의 성공·현재 권한·물리 반환·정산을 help 성공에서 추정하지 않는다.

실제 offline 설치에서 uv의 Python symlink를 console regular-file 검사에 넣어 거절하는 오류가 드러났다.
Python은 이미 import/의존 검사에 사용한 동일한 새 venv interpreter로 실행하고, 생성된 console dispatcher에는
기존 NOFOLLOW/regular/owner/mode/nlink/크기 검사를 계속 적용했다. console 경계를 완화하지 않았다.
실패 설치 원문과 보정 전194통과를 남겼으며 최종195와 합산하지 않는다.

## 실제 개발 호스트의 독립 offline 설치

새 private staging에서 server/agent wheel2개만 재빌드하고 나머지5개는 기존 검증본을 byte 그대로 재사용했다.
전체877 payload·wheel RECORD/metadata/의존/entrypoints를 현재 source와 대조했고 기존 wheel7·도구161을 보존했다.
`uv.lock`·SQL001..064·원본11/동결 자료는 변경하지 않았다.

공식 `verify_release_install`에서 제품7+기존 hash-pinned 의존31을 새 venv에 offline/no-index로 설치하고
pip check·독립 import42·console27·하위 help3개를 **실행**했다. dependency-site bridge/PYTHONPATH source 연결0,
클러스터/managed DB/GPU 접촉0다. Python3.12.3/x86_64의 개발 호스트 증거이며 실제 pilot 이미지의3.12.14 수용은 아니다.
venv는 검증 뒤 기존 verifier의 임시 수명에 따라 정리됐다. wheel은 보존했으며 새 image build/import/rollout0다.
현재 배포 image85c34049는 이 두 복구 기능을 포함하지 않는다. image 검사 경로의 새 help 거절 시험은 합성 runner다.

## 시험과 증거

최종6파일 **195수집/195 call/195통과**(신규12/기존183),585phase·JUnit69.985초·
실패/오류/skip0·경고2·원래 pytest/driver exit0다.
`/tmp/gp-recovery-offline.ywl0pnRx/final-fixed/command.json`·collection/phases/JUnit·source4013 전후 동일을 대조했다.
신규12는 exact help/실패 전파·없는 dispatcher·Python symlink, image의 하위 명령3 실패,
새 복구 import 누락과 역사062 호환이다. 기존 custody의4경쟁자/실제 child exit73·archive 독립 복구/동시 읽기와
062 업그레이드를 포함했다. DB는 새 `/tmp/grot.19ik5ZD9` fixture만 쓰고 pidfile0을 확인했다.
보정 전118/194 통과는 합산0, **전체 프로젝트 수집/실행0**다.

private 감사 `/tmp/gp-recovery-offline.ywl0pnRx/audit-result.json`은 raw146/외부31,
SHA `c7d51a2f9ec1586a9f114d33d00336a0392c9a561c245997bb54191b04c9708f`다.
직전115/이전89·archive29/외부6과 도구161/원래wheel7의 hash를 재검사했다.
최종 정적 검사는 Ruff/format5파일·scoped mypy2파일·설계/원본hash/링크·OpenAPI/diff다.
첫 통합 mypy의 scripts 이중 module 이름 오류(exit2)와 `--follow-imports=skip`으로 변경 두 파일을 검사한 결과를 구별한다.

## 실제 원문 반출과 다음 개발·시험

이번 일반 진행 승인을 반출 범위 승인으로 해석해 현재 주체/권한·같은 helper·node/boot·source365 metadata를
새 시도에서 대조했고 원래 pin과 일치했다. 그러나 자동 안전 검토가 **정확한 payload/목적지에 대한 명시 승인으로
인정하지 않아 반출 명령은 실행 전에 거절**했다. 목적지는 여전히 미생성이며 우회·private key 내용 읽기0다.

미완료 이동은 source365의 registration871B와 signed raw/ACK outbox81,920B를
`/tmp/gp-pilot-backup.DvNr1xk7/current062-capture/source365-custody-cf78cd8`에0700/0600으로 보존·독립 검증하는 것이다.
workload/cluster 식별 정보가 포함될 수 있다. **이 두 파일·이 목적지**의 명시 승인이 필요하며
private key/bearer·원래 DB/GPU/Unknown 변경은 범위 밖이다.

다음은 그 범위의 현재 재검사→실제 custody와 **같은 과거235 DB/archive·epoch/철회 계보** 공동 복구다.
현재580의 관측0행·새 source/tenant·SQL 해제로 대신하지 않는다. 독립적으로 새 wheel의 검토된 image 반영/CPU 검증이 남는다.
P1 적격 원래 물리 복구 또는 구체 위험 분리→같은 LWS/GPU 비영 중앙 정산·다중노드,
P2 live 사용자 여정, P3 동시/in-flight·운영 자격/외부 key 공동 복구/custody/RPO-RTO·최종 전수/runbook/RC도 남는다.
**첫 배포판 미완료**다.
