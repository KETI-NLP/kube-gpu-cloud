# S1 대상 신원 읽기 전용 재확인 — v0.131

2026-09-22 KST. 지정된 첨부 kubeconfig의 `local` context에 한정한다. `current-context`는 신뢰하지
않고 전역 설정을 바꾸지 않는다. 첨부의 `local`은 Rancher bootstrap 경유 주소
`https://rancher.10.1.92.12.sslip.io/k8s/clusters/local`와 그 CA SHA256
`72bdf0d8d933bd9e07df69b3399ff589b0c133c47a23df21c58a1045e86b23e3`을 쓴다.
과거 직접 API `https://10.1.92.12:6443`/CA SHA256
`9ec55674a2fd95cd13d891b6d19679e6f9dcc80c136076fbc8ab192297b44a86`는 **다른 TLS 경로**다.
둘을 같은 pin으로 간주하거나 bootstrap kubeconfig를 제품의 NRI Pod에 전달하지 않는다.

`scripts/probe_nri_s1_target.py`는 명시한 일반 파일의 owner·link 수를 확인하고, `kubectl config view
--raw`를 메모리에서만 파싱한다. `local`의 정확한 server·CA를 먼저 대조한 다음, 명시 kubeconfig/context로
`kube-system` namespace와 `workstation1` Node를 각각 한 번만 GET한다. 응답은 4 MiB/15초로 제한하고,
stderr·token·원본 객체를 출력/저장하지 않는다. UID·삭제 시각·Ready·boot/runtime을 축약 보고하되
`install_authorized=false`를 고정한다. endpoint/CA 변경, 응답 실패에서는 설치나 다른 endpoint로
자동 전환하지 않는다. 입력 kubeconfig mode가 owner-only인지 보고하지만 이 읽기 도구가 권한을 수정하지
않는다. 생성·수정·삭제·dry-run·host socket 접속은 없다.

실제 읽기에서 cluster UID `6ed4093c-ef08-4bab-947c-d60283ac91d1`와 workstation1 UID
`cc37d04e-4cc6-4613-b278-7b1f5ee6bea2`가 과거 기준과 일치했다. Ready=true, amd64,
containerd `2.2.3-k3s1`, boot ID `b75565e4-29cf-4559-a17b-90371d0f177d`를 확인했다.
이는 2026-09-22 시점 읽기 snapshot이지 지속적인 현재성 보증이 아니다. kubeconfig는 `0664`여서
owner-only가 아니었다. credential subject/CREATE 권한·PSA/RBAC·다른 workload 영향·host socket/journal·
pullable image digest/전체 SBOM은 미검증이며 S1 `NotReadyForApproval`이다. 특히 Node Ready/API GET이나
404만으로 NRI 등록·allocation/fence·GPU 물리 반환·중앙 사용량/원장/Credit 정산을 추정하지 않는다.

[검증 JSON](../evidence/nri-s1-target-identity-2026-09-22.json)은 로컬 fake 시험과 실제 GET을
별도 기록한다. 다음은 현재 자격 노출 범위와 S1 10객체의 RBAC/PSA·image pull/SBOM·host 영향 검토다.
실제 server dry-run은 CREATE 권한을 사용하는 POST이므로 이 GET 승인 범위에 포함되지 않는다.
