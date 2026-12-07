{{- define "gpu-platform-runtime-image-cache.podSpec" -}}
{{- if .persistent }}
nodeSelector:
  kubernetes.io/hostname: {{ .name | quote }}
containers:
  - name: hold-cache-volume
    image: {{ .image | quote }}
    command: ["/bin/sh", "-ec", "exec sleep 86400"]
    securityContext:
      runAsNonRoot: true
      runAsUser: 10001
      runAsGroup: 10001
      allowPrivilegeEscalation: false
      readOnlyRootFilesystem: true
      capabilities: {drop: ["ALL"]}
    resources:
      requests: {cpu: "10m", memory: "16Mi"}
      limits: {cpu: "50m", memory: "32Mi"}
    volumeMounts:
      - {name: cache, mountPath: /cache}
initContainers:
{{- else }}
nodeName: {{ .name | quote }}
containers:
{{- end }}
  - name: prepare
    image: {{ .image | quote }}
    command: ["/bin/sh", "-ec"]
    args:
      - |
        exec chroot /host {{ printf "%s/python/bin/python" .node.prefix | quote }} -I -B - "$(cat /artifacts/input.json)" < /artifacts/prepare.py
    securityContext:
      runAsUser: 0
      runAsGroup: 0
      readOnlyRootFilesystem: true
      allowPrivilegeEscalation: false
      capabilities:
        drop: ["ALL"]
        add: ["SYS_CHROOT", "CHOWN", "DAC_OVERRIDE", "FOWNER", "FSETID", "SETFCAP"]
    resources:
      {{- toYaml .root.Values.resources | nindent 6 }}
    volumeMounts:
      - {name: artifacts, mountPath: /artifacts, readOnly: true}
      - {name: root, mountPath: /host, readOnly: true}
      - {name: proc, mountPath: /host/proc, readOnly: true}
      - {name: cache, mountPath: {{ printf "/host%s/tmp" .node.prefix | quote }}}
automountServiceAccountToken: false
restartPolicy: Never
securityContext:
  seccompProfile: {type: RuntimeDefault}
volumes:
  - name: artifacts
    configMap:
      name: {{ .job }}
  - name: root
    hostPath: {path: /, type: Directory}
  - name: proc
    hostPath: {path: /proc, type: Directory}
  - name: cache
    {{- if .persistent }}
    persistentVolumeClaim:
      claimName: {{ .job }}
    {{- else }}
    hostPath: {path: {{ printf "%s/tmp" .node.prefix | quote }}, type: Directory}
    {{- end }}
{{- end }}
