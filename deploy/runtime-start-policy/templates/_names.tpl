{{- define "runtimeStart.podName" -}}
{{- $name := .templateName -}}
{{- $found := false -}}
{{- range (first .spec.containers).env -}}
  {{- if eq .name "GP_START_ATTEMPT" -}}
    {{- if or $found (not (regexMatch "^[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}$" (default "" .value))) -}}
      {{- fail "expected one start attempt UUID" -}}
    {{- end -}}
    {{- $found = true -}}
    {{- $name = printf "gp-start-%s" .value -}}
  {{- end -}}
{{- end -}}
{{- $name -}}
{{- end -}}
