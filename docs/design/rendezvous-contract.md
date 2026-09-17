# v0.21 연결 주소 게시 지연·template v5

2026-09-17. G-03d의 v4 실측 미완료를 이어간다. 과거 v4 실패/원장과 프로그램을 보존한다.

## 관측과 결정

GPU0 별도 namespace에서 headless Service를 만들고 두 node가 endpoint 생성 전에 조회하도록 재현했다. 첫 NXDOMAIN은14:06:20Z, endpoint 관측은14:06:24.797Z, DNS 정상 응답은14:06:50.508Z였다. 실제 CoreDNS `ttl 30`/`cache 30`과 음수 응답의 SOA TTL 감소를 기록했다. endpoint가 생긴 뒤 약26초간 두 DNS Pod에서 NXDOMAIN이 남았다. 이전 GPU 실패와 일치하는 지연 경로를 재현한 것이며 과거 모든 timeout의 유일한 원인으로 소급 단정하지 않는다.

대조 namespace에서는 일반 ClusterIP Service를 사용했다. 두node 각각50표본에서 Service DNS/시스템 resolver가 endpoint 생성 전에 주소를 반환했고 생성 뒤 TCP가 연결됐다. 직접 DNS Pod 한곳의 UDP 조회1건은500ms timeout이었지만 동시 Service DNS/시스템 resolver/TCP는 성공했다. 네트워크 무손실/운영 가용성 시험은 아니다.

[Kubernetes Service 문서](https://kubernetes.io/docs/concepts/services-networking/service/)는 headless의 주소가 backing Pod endpoint에서 만들어짐을 설명한다. [CoreDNS cache 문서](https://coredns.io/plugins/cache/)는 음수 응답의 캐시 정책을 설명한다. 공용 DNS TTL·CoreDNS/노드 설정은 변경하지 않는다.

## 구현 계약

- 새 **template5**는 `rendezvous_profile=cluster-ip-v1`의 일반 내부 ClusterIP Service를 쓴다. selector는 기존 attempt UUID/rank0, port29500, publishNotReadyAddresses=true다. 외부 노출/NodePort/LoadBalancer는 없다. 최초 Service의 UID·실행별 selector/spec과 유효한 IP를 검증한다.
- 새 agent identity만 profile을 광고한다. migration018은 nullable field를 추가하고 기존 agent를 승격하지 않는다. 현재 등록/Authorize·agent grant·manifest·중앙 group pin·독립 observer에서 같은 profile을 검사한다. profile downgrade/교체/잘못된 Service IP는 거절한다.
- v1~v4 manifest/program 동작과 migration001~017은 유지한다. v5의 학습/보고 bytes와 rank Job hash는 같은 입력의v4와 동일하고 **Service manifest/profile만 다르다**. v4 보고 wire/marker와 rank-PVC checkpoint 형식도 그대로 재사용한다.
- GPU2/CPU4/RAM8Gi·원래60초/복원잔여시간·실측 사용량/Credit·표본 부족시 ETA null 보장은 유지한다. DNS 대기/실패 비용을 원장에서 제거하거나 시간 한도를 늘리지 않는다.
- 시험 도구 `diagnose_rendezvous_live.py`는 새 namespace에 GPU0/CPU750m/RAM384Mi·최대3Job·각150초·기존image cache만 사용한다. Service/PodUID/IP/EndpointSlice/DNS wire와 시각을 보존하고 namespace UID 전제조건으로 정리한다. 관리자 credential은 Pod와 증거에 포함하지 않는다.

## 수용 순서

1. v5 admission/구형 agent 거절·scope 위조·Service 검증, v4/v5 checkpoint보고·lineage·016/017 history upgrade·독립observer 회귀.
2. 새DB018/새namespace/PVC/단기SA에서 기준6step→저장2step→복원2→6step. GPU Job최대6개/자동retry0/지급1,000,000μC. 원래상한60초와 source잔여시간을 유지한다.
3. 복원 중 API/worker 단절·collector 중앙commit 직후exit73→재전송·보고10건/철회·모델/RNG 일치·API/CLI lineage/Credit·checkpoint artifact보관을 함께 검증한다.
4. 실패는 증거/실제차감을 보존하며 임의 반복하지 않는다. 모든 전용자원/token정리·GPUprocess0·과거9DB미개방/전체DB중지, 진척문서 갱신으로 마무리한다.

실제 결과는 [개발 증거](development-evidence.md)와 [인계](status.md)에 기록한다. 이 결정은 범용 gang scheduler·node/API partition·독립deadline·자동선점·운영수용을 대체하지 않는다.

## 실제 결과

[DNS 증거](../evidence/rendezvous-dns-2026-09-17.json)와 [GPU 통합 증거](../evidence/checkpoint-clusterip-2026-09-17.json)를 보존했다. v5 기준/저장/복원3group 모두Succeeded, source21초→child39초한도/26초사용, RNG정확일치·model/momentum/lr오차1e-6, API단절시4보고보류·collector commit뒤exit73→총30보고/6철회를검증했다. 원장148,000μC·잔여852,000μC/모든holdReleased다. 전용자원·token정리·GPUprocess0·10DB중지를기록했다. 이번실측ETA는null/이유이며일반예측정확도주장은하지않는다.
