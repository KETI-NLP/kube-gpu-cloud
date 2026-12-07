# 배치 1f2b89c1 GPU 할당 취소 인계

2026-12-05 17:27 KST 기준. **workstation1과 Spark의 미실행 GPU 할당 두 건은 취소됐다. 원장은 4,080 microcredits 보류, 실제 차감 0이다.** 이번 사고는 계측기 준비 Job이 HTTP 422로 거절돼 사용자 GPU 호출을 보내기 전에 중단된 실행이다.

| 식별 대상 | 값 |
|---|---|
| 배치 | `1f2b89c1-9a01-4bd3-b0f4-3934a7d2b3c5` |
| 실행 시도 | `a190b5ab-3a57-4b14-bc64-ebe4afdb8793` |
| LWS UID | `243cfc30-9eac-4e8e-80ae-38d9c9605732` |
| 중앙 사고 | `6ebc157f-43a5-4414-a72e-0b094d7b71ac` · `AwaitingFencing` |
| workstation1 ResourceClaim UID | `b32755f7-6bfc-4e47-8d59-6e7e785bc3d5` |
| Spark ResourceClaim UID | `8e73521f-ab5a-4c34-a26c-372d033d752c` |

## 무엇을 확인했나

1. 공식 사고 API가 이번 시도의 영구 재실행 금지와 두 노드의 신규 배정 제한을 기록했다. [접수 결과](../../.local/regression-evidence/lws-1f2b-cancel-dec05/registered-incident.json)
2. 두 노드의 기존 할당기가 원래 장치·Pod·청구 UID와 최초 배정 영수증에 결속된 취소에 각각 서명했다. 배치 전용 writer가 두 청구의 상태 변경에 서명했다. 두 노드 서명과 두 writer 서명을 기존 공개키로 검증하고, 원래 두 청구를 Kubernetes API에서 각각 다시 조회해 소멸을 확인했다. [취소 검증 요약](../../.local/regression-evidence/lws-1f2b-cancel-dec05/verified-cancellations.json)
3. 중앙 원장을 재조회했다. `db5774bb`, `312c9ed2`, `2809c9ab`, `1f2b89c1`은 각각 1,020 보류, 확정 차감 0이다. 사고의 마지막 조회 상태는 `AwaitingFencing`이며 신규 배정 제한은 유지 중이다. [최종 원장 조회](../../.local/regression-evidence/lws-1f2b-cancel-dec05/final-ledger.json)
4. 취소 Job 권한을 회수하고 두 할당기를 원래 Helm manifest로 복원했다. 두 노드 모두 Ready였고 복원된 각 할당기에서 같은 취소 서명 기록을 재확인했다. [원복 검증](../../.local/regression-evidence/lws-1f2b-cancel-dec05/restored-drivers.json)

## 이어받을 지점

- **사고 복구.** 중앙의 독립 재배정 심사에 제출할 두 노드의 증거 묶음은 개발 호스트의 `platform/.local/regression-evidence/lws-1f2b-cancel-dec05/verified-cancellation-bundle.json`에 있다. 기존 묶음을 검증해 사용한다. 정상 측정·차감 기록은 별도의 성공 실행에서 확보해야 한다.
- **제품 개발.** 다음 수정 대상은 계측기 준비 Job의 422다. 승인된 설치 계정으로 실패를 재현한 로그를 보존했다. 매개변수 조회 실패의 원인은 아직 확정되지 않았다. 이전 배치 접수와 할당기 취소를 반복할 필요가 없다. [재현 로그](../../.local/regression-evidence/lws-1f2b-measured-dec05/stage-dryrun.log) · [제품 인계](team-release-2026-12-05.md) · [Gemini Neon용 프롬프트](gemini-neon-release-prompt.md)
- **취소 과정의 배포 메모.** 과거 Job과 새 Job의 코드 아카이브를 한 Helm 릴리스에 함께 넣으니 릴리스 Secret 저장에서 HTTP 413이 발생했다. 완료된 Job 기록과 서명 원본을 보존하고 현재 취소 Job의 코드만 패키징해 처리했다. 이 413과 GPU 실측을 중단시킨 422는 다른 단계의 오류다.
