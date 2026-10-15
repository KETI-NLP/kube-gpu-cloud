# v0.635 — metadata 최신 안내와 실제 firmware 후보 구분

기준 `4237007` / schema062. [실제 조회 증거](../evidence/spark-firmware-target-review-v0635-2026-10-15.json). 사용자의 `sudo fwupdmgr refresh && fwupdmgr get-updates`는 `Metadata is up to date; use --force to refresh again.`만 출력했다. 이것은 **metadata가 최근 갱신됐다는 뜻이지 설치된 firmware가 최신이라는 뜻은 아니다**.

실제 client/daemon은 fwupd2.0.20이다. [동일 버전 upstream 구현](https://github.com/fwupd/fwupd/blob/2.0.20/src/fu-util.c)은 refresh할 remote가 없으면 NOTHING_TO_DO를 반환·CLI는 nonzero로 종료한다. 따라서 앞서 안내한 `&&`는 이 정상적인 no-op에서 뒤의 조회를 건너뛴다. 사용자가 잘못 입력한 것이 아니다. sudo로 refresh를 재실행하거나 `--force`를 추가할 필요 없이 GET을 별도로 실행해 확인했다. 사용자 원래 `$?`를 수집한 것은 아니며 같은 버전의 구현과 출력에 근거한 설명이다.

## 현재 실제 후보

agent의 별도 `get-updates`와 JSON 재조회 모두 exit0이며 NVIDIA 장치3개가 있다. LVFS stable enabled/testing disabled·trusted-metadata/is-upgrade·signed-payload/require-ac/needs-reboot 표시를 확인했다. 이것은 runtime의 metadata/장치 판정이며 CAB 다운로드·실제 서명 payload 설치 성공을 미리 주장하지 않는다.

| 대상 | 현재 | 최상위 후보 |
| --- | --- | --- |
| Embedded Controller | `0x02004203` | `0x03000508` |
| SoC(UEFI/GPU 포함) | `0x02008433` | `0x02009b0b` |
| USB-C PD controller | `0x00000500` | `0x00000516` |

각 원래 device ID·후보 release ID/SHA256은 증거에 고정했다. v634의 cached 업데이트 없음은 당시 조회 결과일 뿐 이번 최신 후보로 덮어쓰지 않는다. 그 사이 metadata 제공 상태가 달라진 정확한 원인은 조사하지 않았으며 특정 작업의 원인으로 단정하지 않는다. 여전히 기존 boot/실행 kernel6.11, RKE2 active다. 이번 새 cluster GET·DB/API balance 수용은 없으며 v634 관리/저장소 상태는 과거 관찰이다.

## 승인된 공식 다음 단계

기존 Spark OS/firmware/reboot 유지보수 승인과 현장 console 복구 대응 안에서 [NVIDIA 공식 CLI 단계](https://docs.nvidia.com/dgx/dgx-spark/os-and-component-update.html)를 진행한다. 새 GPU/host 권한·credential·저장소 추가가 아니다. 이전 deb 원복 자료는 OS용이며 firmware 자체의 downgrade/복구 검증은 아니므로 이를 완전 원복 보장으로 쓰지 않는다.

사용자 Spark SSH/tmux 터미널에서 다음 **한 명령**을 실행한다. agent는 root 자격을 받거나 기존 RO helper를 우회하지 않는다.

```bash
sudo fwupdmgr upgrade
```

위 NVIDIA 장치3개의 update 질문은 Y로 진행한다. 자동 `-y`·`--force`·`--allow-older`·서명/TLS/안전 검사 우회·testing remote 활성화는 하지 않는다. 실제 다른 장치/상충 요구/오류가 나오면 내용을 확인한다. 진단 보고 업로드 질문은 N이다. 이 명령은 실제 firmware를 변경/다음 boot 적용 예약할 수 있다. 전원을 끄거나 강제 종료하지 않는다.

업데이트 절차가 정상 완료된 뒤 재부팅 질문은 Y로 진행할 수 있다. 별도 재부팅이 요구되고 정상 완료했으나 자동 재부팅하지 않았다면 `sudo reboot`를 실행한다. 실패 상태에서 임의 재실행·강제 reboot하지 않고 출력을 확인한다. 재부팅 도중 SSH 단절/잠시 복귀하지 않는 것만으로 실패 판정하지 않는다. 필요 시 사용자의 현장 console 복구로 연결한다. 실제 적용/새boot 결과는 아직 미입력이다.

## 검증과 다음 필수 티켓

새pytest 수집/실행/통과0/0/0·전체0다. 실제 JSON GET/host read와 shell 구문 검사·정적 검사이며 pytest/GPU 수용으로 합산하지 않는다. source1589/SQL001..062/uv.lock/원본11/동결/native/서명/과거 증거/기존 DB dump SHA 보존·35DB 접촉0·agent 실제 firmware/host/cluster/DB/회계 쓰기0·Unknown 해제0이다.

다음 **P1-O3/R2:** 사용자 actual firmware 결과/새boot→각 장치 적용 상태·kernel/driver/API/ABI/ALL/runtime·현재 관리/storage·적격 독립 recovery다. Spark cordon은 current 검증 전 유지·기존 receipt 재사용/자동 uncordon하지 않는다. 이어 실제P1 NRI/raw/headACK/재전송/current/GPU/적격 반환·기존 중앙 비영 정산/다중노드→동일P2/P3/RC·고정 source 전수이며 첫 배포판은 미완료다.
