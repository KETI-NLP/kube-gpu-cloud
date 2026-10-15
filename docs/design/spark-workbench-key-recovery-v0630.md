# v0.630 — Spark 저장소 만료 키 복구와 갱신된 유지보수 계획

기준 `9505d1f` / schema062. [검증 기록](../evidence/spark-workbench-key-recovery-v0630-2026-10-15.json). 사용자가 Spark에서 실제 `sudo apt update`와 `sudo apt-get -s dist-upgrade` 출력을 제공했다. agent는 기존 SSH alias의 비권한 읽기/모의 계산으로 같은 boot와 후보를 재확인했다. **실제 드라이버 설치·firmware·재부팅은 아직 수행하지 않았다.** 이 단계는 P1-O3 유지보수 준비이며 GPU/물리 반환/비영 정산 또는 첫 배포판 수용이 아니다.

## 확인된 원인과 최신 계획

사용자 update의 `EXPKEYSIG CD63F8B21266DE3C`는 AI Workbench 저장소 공개 키 만료다. 현재 설치 키의 전체 지문은 `52ECDF6597CFBD86D5BF4DB3CD63F8B21266DE3C`, 만료 epoch1765582848이며 Spark의 NTP 동기화는 yes다. 현재 source의 Signed-By는 `/usr/share/keyrings/ai-workbench-desktop-key.gpg`다. 이는 기존 NVML ALL 오류와 별도 문제이며 GPU 고장이나 AMD/ARM 결함의 증거가 아니다. 일부 저장소 갱신 성공과 전체 목록 갱신 성공을 구분한다.

[NVIDIA 공식 오류 공지](https://forums.developer.nvidia.com/t/dgx-spark-apt-update-failure-expkeysig/354539)는 정확히 같은 오류와 공식 HTTPS 공개 키 갱신 방법을 안내한다. 해당 URL에서 받은 키의 전체 지문은 기존과 같고 새 공개 키 자료에는 만료가 설정돼 있지 않다. 개발 호스트의 격리 GPG 디렉터리에서 실제 Workbench InRelease를 `gpgv`로 검사해 해당 전체 지문의 VALIDSIG와 exit0를 확인했다. 이것은 공개 저장소 키 검증이며 제품 source signing private key/epoch 변경이나 allocation/fence 권위가 아니다. 서명 검증 성공만으로 원격 최신성·미러의 모든 메타데이터 무결성/유효기간 수용을 대신하지 않으며 실제 apt update의 성공을 따로 요구한다.

키 패키지 두 개만 지정한 모의 계획도 실제로는 `nvidia-repo-keys`, `ai-workbench-desktop-repo`, `cuda-compute-repo-lowpri`, `dgx-repo`, `hpc-sdk-repo`의 **5개 갱신**을 선택한다. 키 복구를 위해 이 저장소 설정 묶음이나 전체 OS를 먼저 바꾸지 않는다. 공식 공개 키 한 파일만 백업/교체하는 좁은 방법을 사용자 sudo 터미널에 제공했다. 실행 결과는 아직 입력되지 않았다.

갱신된 캐시의 전체 모의 계산은 사용자 출력과 agent 관찰이 일치한다.

| 항목 | 실제 관찰된 모의 계획 |
| --- | --- |
| 패키지 요약 | 745 갱신 / 48 신규 / 2 제거 / 6 보류 |
| 작업 수 | Inst793 / Remv2 / Conf793 (고유 패키지 수와 구분) |
| DGX OS | 7.2.3 → 7.6.0 |
| Ubuntu NVIDIA driver | 580.95.05 → 580.178.04-0ubuntu0.24.04.1 |
| NVIDIA HWE kernel meta | 6.11.0-1016.16 → 7.0.0-1019.19~24.04.2 |
| 제거 | 현재 factory6.11 NVIDIA module 패키지, nvidia-disable-bt-profiles |

컨테이너 도구/containerd.io·Docker·systemd·SSH·network/iscsi 등도 바뀐다. 단순 libnvidia 파일 한 개 교체가 아니다. CUDA 저장소의 다른 driver 후보에 적용된 priority -1을 해제하거나 610을 강제로 선택하지 않는다. `autoremove`는 실행하지 않는다.

[DGX OS7 공식 release notes](https://docs.nvidia.com/dgx/dgx-os-7-user-guide/release_notes.html)는7.6.0과 Spark ISO 기준580.173.02/kernel7.0.0-1018을 명시하며, 저장소 패키지가 ISO 기준보다 새로울 수 있다고 설명한다. 따라서 v629가 읽은 Spark 페이지의7.5/580.159를 최신 적용 대상으로 고정하지 않는다. 현재 APT 후보와 ISO 기준을 혼동하거나 이번 모의 계획만으로 새 조합의 부팅/GPU 성공을 주장하지 않는다. 공식 [Spark 업데이트 절차](https://docs.nvidia.com/dgx/dgx-spark/os-and-component-update.html)는 유지하며 새580에서도 ALL이 해결된다는 보장은 없다.

## 지금 사용자 터미널에서 실행할 좁은 복구

아래는 기존 공개 키를 고유 `/tmp` 디렉터리에 보존하고 공식 키의 전체 지문을 확인한 다음 그 공개 키만 교체한다. 다운로드/지문 실패 시 교체 전에 중단한다. 새 키 수용은 HTTPS의 공식 배포 출처와 동일 전체 지문을 사용하며 짧은 key ID만 비교하지 않는다. 백업은 삭제하지 않는다. 실제 driver/firmware/reboot 명령은 포함하지 않는다. source 설정이나 공개 키가 이 기록과 달라졌으면 적용 전에 다시 확인한다.

```bash
bash <<'SPARK_KEY_REPAIR'
set -euo pipefail
key_stage=$(mktemp -d /tmp/gp-workbench-key.XXXXXXXX)
curl -fsSL --connect-timeout 10 --max-time 60 https://workbench.download.nvidia.com/stable/linux/gpgkey -o "$key_stage/key.asc"
gpg --batch --dearmor --output "$key_stage/key.gpg" "$key_stage/key.asc"
test "$(gpg --batch --show-keys --with-colons "$key_stage/key.gpg" | awk -F: '$1 == "fpr" {print $10}')" = '52ECDF6597CFBD86D5BF4DB3CD63F8B21266DE3C'
sudo cp --no-clobber /usr/share/keyrings/ai-workbench-desktop-key.gpg "$key_stage/key.before.gpg"
sudo install -o root -g root -m 0644 "$key_stage/key.gpg" /usr/share/keyrings/ai-workbench-desktop-key.gpg
sudo apt-get -o APT::Update::Error-Mode=any update
apt-get -s dist-upgrade | sed -n '/^[0-9][0-9]* upgraded,/p; /^Remv /p; /^Inst nvidia-driver-580-open /p; /^Inst linux-image-nvidia-hwe-24.04 /p; /^Inst dgx-release /p'
printf '공개 키 백업 위치: %s/key.before.gpg\n' "$key_stage"
SPARK_KEY_REPAIR
```

`trusted=yes`/`--allow-unauthenticated`/키 검증 생략/시간 되돌리기·임의 keyserver는 사용하지 않는다. 오류가 나면 실제 설치로 넘어가지 않고 오류를 확인한다. 이전 만료 키는 감사/비교용이며 복사해 되돌려도 현재 저장소 인증 복구가 되는 것은 아니다. agent SSH와 사용자 sudo cache를 공유하거나 root 비밀번호/새 NOPASSWD를 요청하지 않는다. 기존 RO helper remount/우회도 없다.

## 다음 필수 개발·시험과 수용 수준

1. 사용자 키 복구/strict apt update 결과와 새 모의 요약을 확인한다. 원래 factory module의 실제 root/dpkg/boot 원복, 원문/key 보존·quarantine, 현재 Rancher/Longhorn과 부팅 실패 현장 대응을 적용 직전에 연결한다. v629의 degraded volume6 및 Spark replica6을 정상으로 가정하지 않는다. 이미 검증한 DB dump/격리 복원을 반복할 필요는 없으나 과거 dump를 새 RPO 증거로도 쓰지 않는다.
2. 같은 승인 범위의 공식 유지보수에서 실제 설치·firmware 대상·필요 reboot를 단계별 수행하고 새 boot의 driver/kernel/NVML/API/ABI/ALL·컨테이너 런타임/제품/저장소를 검증한다. 목록 성공/모의 계산/공개 키 검증을 실제 설치 성공으로 표시하지 않는다. ALL이 계속 불가하면 generic610 강제가 아니라 적격 독립 관측/복구 계약을 검토한다.
3. P1-O3/R2 실제 original/독립 recovery·NRI/raw/headACK/재전송/current·GPU/적격 반환·기존 중앙 비영 usage/원장/Credit·다중노드 → 동일 설치 P2 offline/TLS/분리 DB 역할/사용자·worker·복구 여정 → P3 운영/RC/고정 source 전체 회귀다. 새 회계기/예산 우회·과거 Unknown180 해제·선택 기능 추가는 없다.

이번 실제 진단6개(SSH metadata, 전체/키 패키지 모의 계산, 키 parse, InRelease signature, 보존 대조)는 통과했다. pytest 수집/실행/통과0/0/0·이번 전체 회귀0이며 이전159pass를 합산하지 않는다. 기존 source1589·과거 증거99·직전 private51 및 기존 dump SHA를 대조했다. 새 cluster/API/DB/GPU/OS 변경은 없으며 현재 제품 Ready/Unknown은 이번 새 GET으로 재수용했다고 주장하지 않는다. SQL001..062/uv.lock/원본11/동결/native/서명/보존35DB는 유지한다. 첫 배포판 미완료다.
