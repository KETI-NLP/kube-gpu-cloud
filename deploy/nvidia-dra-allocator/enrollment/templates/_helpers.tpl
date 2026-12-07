{{- define "gpu-platform.enrollment.inputName" -}}
{{- $bundle := .Files.Get "source.zip" -}}
{{- $digest := sha256sum (toJson (list (sha256sum (.Files.Get "prepare.py")) (sha256sum $bundle) .Values.request .Values.image)) | trunc 12 -}}
{{- printf "%s-%s" .Release.Name $digest -}}
{{- end -}}
