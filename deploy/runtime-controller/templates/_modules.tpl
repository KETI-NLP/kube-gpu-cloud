{{- define "runtimeController.moduleName" -}}
{{- $content := (.Files.Glob "modules/*.py").AsConfig -}}
{{- printf "%s-src-%s" (.Release.Name | trunc 32 | trimSuffix "-") (printf "%s%s%s" $content (.Files.Get "native-frame.sha256") (.Files.Glob "contracts/*.py").AsConfig | sha256sum | trunc 16) -}}
{{- end -}}
{{- define "runtimeController.mounts" -}}
{{- range $file, $_ := .Files.Glob "modules/*.py" }}
- name: controller-modules
  mountPath: {{ printf "/opt/runtime-controller/scripts/%s" (base $file) | quote }}
  subPath: {{ base $file | quote }}
  readOnly: true
{{- end }}
{{- range $name := list "workload_bindings" "serving_scopes" "serving_resources" }}
{{- if $.Files.Get (printf "contracts/%s.py" $name) }}
- name: controller-modules
  mountPath: {{ printf "/opt/runtime-controller/python/gpu_platform_contracts/%s.py" $name }}
  subPath: {{ printf "contract-%s.py" $name }}
  readOnly: true
{{- end }}
{{- end }}
{{- range $name := list "nri_live_registration" "nri_prospective_registration" }}
{{- if $.Files.Get (printf "contracts/%s.py" $name) }}
- name: controller-modules
  mountPath: {{ printf "/opt/runtime-controller/python/gpu_platform_agent/%s.py" $name }}
  subPath: {{ printf "contract-%s.py" $name }}
  readOnly: true
{{- end }}
{{- end }}
{{- if .Files.Get "contracts/serving_gateway.py" }}
- name: controller-modules
  mountPath: /opt/runtime-controller/python/gpu_platform_contracts/serving_gateway.py
  subPath: contract-serving_gateway.py
  readOnly: true
{{- end }}
{{- if .Files.Get "contracts/serving_metering.py" }}
- name: controller-modules
  mountPath: /opt/runtime-controller/python/gpu_platform/domain/serving_metering.py
  subPath: contract-serving_metering.py
  readOnly: true
{{- end }}
{{- if .Files.Get "contracts/serving_gateway_network.py" }}
- name: controller-modules
  mountPath: /opt/runtime-controller/python/gpu_platform/adapters/serving_gateway_network.py
  subPath: contract-serving_gateway_network.py
  readOnly: true
{{- end }}
{{- if .Files.Get "contracts/user_lws.py" }}
- name: controller-modules
  mountPath: /opt/runtime-controller/python/gpu_platform/adapters/user_lws.py
  subPath: contract-user_lws.py
  readOnly: true
{{- end }}
{{- end -}}
{{- define "runtimeController.scopeSecret" -}}
{{- printf "gp-native-scope-%s.%s" (substr 0 32 .) (substr 32 64 .) -}}
{{- end -}}
{{- define "runtimeController.managementSecret" -}}
{{- printf "gp-management-plan-%s.%s" (substr 0 32 .) (substr 32 64 .) -}}
{{- end -}}

{{- define "runtimeController.hostSecret" -}}
{{- if not (regexMatch "^[a-f0-9]{64}$" .) }}{{ fail "invalid host inputs digest" }}{{ end -}}
{{- printf "gp-host-input-%s.%s" (substr 0 32 .) (substr 32 64 .) -}}
{{- end -}}

{{- define "runtimeController.completedReview" -}}
{{- $ctx := .root -}}
{{- if and $ctx.Values.run.sealCompletedReviewEgress (eq .namespace $ctx.Values.startReview.namespace) -}}
{{- $job := lookup "batch/v1" "Job" .namespace .name -}}
{{- if and $job (eq (get $job.metadata.annotations "meta.helm.sh/release-name") $ctx.Release.Name) (eq (get $job.metadata.annotations "meta.helm.sh/release-namespace") $ctx.Release.Namespace) (eq (int (default 0 $job.status.succeeded)) 1) (not $job.status.active) (not $job.metadata.deletionTimestamp) -}}complete{{- end -}}
{{- end -}}
{{- end -}}

{{- define "runtimeController.publisherModuleName" -}}
{{- printf "%s-usage-%s" (.Release.Name | trunc 32 | trimSuffix "-") ((.Files.Glob "publisher/*.py").AsConfig | sha256sum | trunc 16) -}}
{{- end -}}

{{- define "runtimeController.publisherCode" -}}
configMap:
  name: {{ include "runtimeController.publisherModuleName" . }}
  items:
    - {key: usage_publisher.py, path: usage_publisher.py}
    {{- range $name := list "__init__.py" "client.py" "loopback_tls.py" }}
    - {key: {{ $name }}, path: gpu_platform_client/{{ $name }}}
    {{- end }}
{{- end -}}
