# v0.83 CPU 저장소 재검증 범위

사용자의 test cluster 계속 개발 지시에 따른 제한 시험이다. 개발 호스트와 실행 노드는
분리한다. cluster UID `6ed4093c-ef08-4bab-947c-d60283ac91d1`, 기존 설치 record의
Volcano/LWS controller UID 및 workstation1/spark-6bd6 node UID를 실행 직전에 확인한다.

현재 GET8회 조사에서 두 워커 Ready/pressure 없음, Longhorn disk Ready/Schedulable,
storageScheduled0을 확인했다. workstation1 Longhorn 보고 여유98,671,001,600bytes다.
package/kernel/NFS/multipath 경고는 그대로 남는다. 이 값은 filesystem 수리 완료나
신규 CSI 쓰기 성공의 증거가 아니며, 실제 쓰기 시험 결과와 분리한다.

`validate_volcano_checkpoint_live.py --cpu-storage-only`로 기존 검증기의 CPU 부분만
실행한다. 계획 파일의 GPU 최대 수는0이고, 다른 모드로 실행하면 계획 비교에서 거절된다.

- scope tag `8321a012ab`, namespace `gpu-platform-dev-p-voltrain-8321a012ab`.
- 전용 StorageClass1·RWO1Gi PVC2, replica2. 기존 기본 StorageClass는 수정하지 않는다.
- 기존 제한 bootstrap15 + storage3 + 관측 PV 이름에 한정된 RBAC4 = 직접 생성22객체.
- 각 worker에서 CPU100m/128Mi Job의 write→read를 순서대로4회, 각120초 상한.
  고정 digest의 기존 캐시 이미지만 사용하고 GPU 요청·신규 DB·API/worker 프로세스는0이다.
- 작업 Pod는 비root, 권한 상승 금지, token mount 없음, read probe는 volume readOnly다.
- fsync/read-back 내용·hash·rank/node UID와 새 Pod UID를 대조한다.
- 완료 후 소유 UID 조건부 Job/Pod/PVC/StorageClass/RBAC/namespace/Queue 회수,
  PV/Longhorn volume 부재와 SA 폐기를 확인한다. 기존 controller/기존 DB는 보존한다.
- 실패하면 원시 상태/로그/UID를 먼저 보존한다. 타 자원이나 finalizer를 강제로 지우지 않는다.

실제 GPU 학습, 사용자 checkpoint SDK, CSI HA·node loss 및 호스트 I/O 복구 수용과는
별개다. 원시 자료는 `.local/workloads-v083/storage/`에 보존하고 최종 수치는 증거 문서에 기록한다.

## CPU 통과 후 사용자 checkpoint 후속 범위

첫 scope에서4probe와22bootstrap 회수/SA401을 확인했다. 새 tag `8321b012ab`의
별도 namespace·2PVC·bootstrap21객체에서 같은4probe를 먼저 실행한다.
`validate_user_checkpoint_live.py`의 정확한 plan SHA를 전달해야 실제 실행한다.

새 DB1개와 API/worker/agent를 열어 사용자 제출 CPU/Gloo 학습3attempt/6rank Job을
최대60초씩 실행한다. baseline4step, save2step, 명시 restore2→4step을 비교한다.
원본과 복원은60초 계보 예산을 공유하며 복원도 현재 권한/quota/Credit admission을 거친다.
SDK 코드도 제출 argv의 실제 소스로 전달하며 이미지 설치나 외부 dataset 다운로드는 없다.
양 rank의 JSON model state·보고 ACK/retirement·checkpoint rank barrier·새 Pod UID·
최종 weights1.875/1.875·Credit3hold 정산을 확인한다. 저장파일은 사용자 코드가 해석하고
플랫폼은 opaque bytes/hash만 취급한다. 실제 GPU나 복잡한 optimizer/RNG 수용은 아니다.
전용 scope를 UID 조건부 정리하고 새 DB를 정지·보존한다. 이전32개 DB는 열지 않는다.

첫 사용자 scope의 baseline은 통과했으나 save는 rendezvous 조회 지연을 동반해 중앙
TimedOut/ReleaseVerified로 끝났다. 결과를 바꾸지 않고 양 rank 원본/Expired report와
2hold119,000μC를 보존했고21bootstrap/PVC/PV/Longhorn volume을 회수했다. 이 새 DB의
API만 사후 retirement/회계 검증을 위해 재개한 뒤 다시 정지했다.

새 tag `8321c012ab`·별도 DB에서 같은 상한으로 재시험한다. 새 사용자 training manifest는
Pod endpoint 유무와 독립적인 ClusterIP Service를 쓰고 API가 배정한 주소를 journal에
고정한다. UID/IP 변경은 거절하고 예전 headless journal의 검증/정리는 유지한다.
현재 근거는 DNS 조회 경고와 시간초과이며 단일 원인을 확정하지 않는다. timeout이나
quota/Credit 상한을 늘리지 않는다. 이 재시험도 GPU 요청0이다.
