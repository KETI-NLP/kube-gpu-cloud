{{/* A failed, unpublished preparation may be retried in its original empty workspace. */}}
{{- define "nodeIdentity.verifyExpiredPreparation" -}}
{{- $r := .root -}}
{{- $old := .old -}}
{{- $new := .request -}}
{{- $proof := required "same-scope retry needs an expired preparation receipt" .proof -}}
{{- if or (not (deepEqual (omit $old "attempts") (omit $new "attempts"))) (ne (len $old.attempts) 2) (ne (len $proof.pods) 2) (ne $proof.previousRequestSHA (sha256sum (toJson $old))) -}}
{{- fail "expired preparation identity changed" -}}
{{- end -}}
{{- $job := lookup "batch/v1" "Job" $r.Release.Namespace $proof.controllerJob -}}
{{- if not $job }}{{ fail "prior controller Job is missing" }}{{ end -}}
{{- $failed := false -}}
{{- range $condition := $job.status.conditions -}}
{{- if and (eq $condition.type "Failed") (eq $condition.status "True") }}{{- $failed = true -}}{{- end -}}
{{- end -}}
{{- if or (not $failed) $job.metadata.deletionTimestamp (ne $job.metadata.uid $proof.controllerUID) (ne (get $job.metadata.annotations "meta.helm.sh/release-name") "gp-runtime-controller") (ne (get $job.spec.template.metadata.labels "gpu-platform.dev/controller-attempt") $proof.controllerAttempt) (not $job.status.failed) $job.status.active -}}
{{- fail "prior controller has no terminal failure" -}}
{{- end -}}
{{- range $name, $node := $r.Values.nodes -}}
{{- $oldPod := lookup "v1" "Pod" $r.Release.Namespace (printf "gp-start-%s" (index $old.attempts $node.uid)) -}}
{{- if or (not $oldPod) (ne $oldPod.metadata.uid (get $proof.pods $name)) (ne $oldPod.spec.nodeName $name) (ne (get $oldPod.metadata.labels "gpu-platform.dev/original-start") $old.deployment_id) (ne $oldPod.status.phase "Failed") (ne $oldPod.status.reason "DeadlineExceeded") -}}
{{- fail "prior preparation Pod has no matching deadline termination" -}}
{{- end -}}
{{- if lookup "v1" "Pod" $r.Release.Namespace (printf "gp-start-%s" (index $new.attempts $node.uid)) -}}
{{- fail "replacement preparation Pod already exists" -}}
{{- end -}}
{{- end -}}
{{- range $resource := list (list "leaderworkerset.x-k8s.io/v1" "LeaderWorkerSet") (list "resource.k8s.io/v1" "ResourceClaim") -}}
{{- $inventory := lookup (first $resource) (last $resource) $r.Values.workloadNamespace "" -}}
{{- if or (not $inventory) (not (hasKey $inventory "items")) $inventory.items -}}
{{- fail "same-scope retry needs an empty verified workload and claim inventory" -}}
{{- end -}}
{{- end -}}
{{- end -}}
