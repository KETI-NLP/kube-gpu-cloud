// Fence a retired claim under the same node lock as Prepare and Unprepare.
package main

import (
	"bytes"
	"context"
	"crypto/ed25519"
	"encoding/hex"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"os"
	"path/filepath"
	"strings"
	"time"

	metav1 "k8s.io/apimachinery/pkg/apis/meta/v1"
	"sigs.k8s.io/dra-driver-nvidia-gpu/pkg/flock"
	cdiapi "tags.cncf.io/container-device-interface/pkg/cdi"
)

const cancellationDomain = "gpu-platform:nvidia-dra-cancellation:v1\x00"

type cancellationRequest struct {
	claimIdentity
	IncidentID   string `json:"incident_id"`
	DeploymentID string `json:"deployment_id"`
	LWSUID       string `json:"lws_uid"`
	Namespace    string `json:"namespace"`
	NamespaceUID string `json:"namespace_uid"`
	ClaimName    string `json:"claim_name"`
	NodeUID      string `json:"node_uid"`
	GrantSHA     string `json:"grant_sha256"`
	PublicKey    string `json:"public_key"`
}

func (r cancellationRequest) validate() error {
	for _, uid := range []string{r.ClaimUID, r.PodUID, r.IncidentID, r.DeploymentID, r.LWSUID, r.NamespaceUID, r.BootID, r.NodeUID} {
		if !canonicalUID(uid) {
			return errors.New("invalid cancellation UID")
		}
	}
	for _, v := range []string{r.GrantSHA, r.PublicKey} {
		if b, e := hex.DecodeString(v); e != nil || len(b) != 32 || hex.EncodeToString(b) != v {
			return errors.New("invalid cancellation digest")
		}
	}
	if r.Namespace == "" || r.ClaimName == "" || r.Pool == "" || r.Device != "gpu-0" || !strings.HasPrefix(r.DeviceUUID, "GPU-") || !canonicalUID(strings.TrimPrefix(r.DeviceUUID, "GPU-")) {
		return errors.New("invalid cancellation target")
	}
	return nil
}
func rejectCancelledClaim(pluginDir, uid string) error {
	if !canonicalUID(uid) {
		return errors.New("invalid claim UID")
	}
	path := filepath.Join(pluginDir, claimOriginalsDirectory, uid+".cancelled.json")
	_, err := os.Lstat(path)
	if errors.Is(err, os.ErrNotExist) {
		return nil
	}
	if err != nil {
		return err
	}
	return fmt.Errorf("GPU reservation cancelled for claim %s", uid)
}

// Called before registering the kubelet plugin. The optional intent can be
// removed after collection. The retained marker is checked on every Prepare.
func (d *driver) cancelAtStartup(ctx context.Context) error {
	raw, present := os.LookupEnv("GPU_PLATFORM_CANCEL_CLAIM")
	if !present {
		return nil
	}
	var r cancellationRequest
	decoder := json.NewDecoder(strings.NewReader(raw))
	decoder.DisallowUnknownFields()
	if e := decoder.Decode(&r); e != nil {
		return e
	}
	if decoder.Decode(&struct{}{}) != io.EOF {
		return errors.New("trailing cancellation input")
	}
	if e := r.validate(); e != nil {
		return e
	}
	lock, e := d.pulock.Acquire(ctx, flock.WithTimeout(10*time.Second))
	if e != nil {
		return e
	}
	defer lock()
	s := d.state
	cp, e := s.getCheckpoint(ctx)
	if e != nil {
		return e
	}
	boot, e := os.ReadFile("/proc/sys/kernel/random/boot_id")
	if e != nil {
		return e
	}
	dev := s.perGPUAllocatable.GetAllocatableDevice(r.Device)
	if r.Pool != s.config.flags.nodeName || string(bytes.TrimSpace(boot)) != r.BootID || cp.GetNodeBootID() != r.BootID || dev == nil || dev.Gpu == nil || dev.Gpu.UUID != r.DeviceUUID {
		return errors.New("cancellation node or device mismatch")
	}
	// Refuse an opened, partial or already returned claim. Its original
	// lifecycle must be recovered on the normal signed return path.
	if _, ok := cp.V2.PreparedClaims[r.ClaimUID]; ok {
		return errors.New("claim has a preparation checkpoint")
	}
	if _, ok := cp.Lifecycles[r.ClaimUID]; ok {
		return errors.New("claim has lifecycle history")
	}
	pluginDir := s.config.DriverPluginPath()
	dir, e := privateOriginalsDirectory(pluginDir)
	if e != nil {
		return e
	}
	cdiName := cdiapi.GenerateTransientSpecName(cdiVendor, cdiClaimClass, r.ClaimUID)
	for _, p := range []string{filepath.Join(s.cdi.cdiRoot, cdiName+".yaml"), filepath.Join(s.cdi.cdiRoot, cdiName+".json"), filepath.Join(dir, r.ClaimUID+".prepared.json"), filepath.Join(dir, r.ClaimUID+".unprepared.json")} {
		if _, e := os.Lstat(p); !errors.Is(e, os.ErrNotExist) {
			return fmt.Errorf("cannot exclude original claim material at %s", p)
		}
	}
	seed, e := readSigningSeed(lifecycleDirectory)
	if e != nil {
		return e
	}
	key := ed25519.NewKeyFromSeed(seed)
	if hex.EncodeToString(key.Public().(ed25519.PublicKey)) != r.PublicKey {
		return errors.New("cancellation signer changed")
	}
	body, e := json.Marshal(r)
	if e != nil {
		return e
	}
	receipt, e := json.Marshal(signedTransition{Body: body, Signature: ed25519.Sign(key, append([]byte(cancellationDomain), body...))})
	if e != nil {
		return e
	}
	name := r.ClaimUID + ".cancelled.json"
	if e = compareClaimOriginal(filepath.Join(dir, name), receipt); e == nil {
		return syncDirectory(dir)
	} else if !errors.Is(e, os.ErrNotExist) {
		return e
	}
	claim, e := d.client.ResourceV1().ResourceClaims(r.Namespace).Get(ctx, r.ClaimName, metav1.GetOptions{})
	if e != nil {
		return e
	}
	owner := metav1.GetControllerOf(claim)
	if string(claim.UID) != r.ClaimUID || claim.DeletionTimestamp == nil || owner == nil || owner.Kind != "Pod" || owner.APIVersion != "v1" || string(owner.UID) != r.PodUID || claim.Annotations[lifecycleAnnotation] != "v1" || len(claim.Status.ReservedFor) != 1 || string(claim.Status.ReservedFor[0].UID) != r.PodUID || claim.Status.Allocation == nil || len(claim.Status.Allocation.Devices.Results) != 1 {
		return errors.New("original deleting reservation changed")
	}
	device := claim.Status.Allocation.Devices.Results[0]
	if device.Request != "gpu" || device.Driver != DriverName || device.Pool != r.Pool || device.Device != r.Device || device.ShareID != nil || len(device.ConsumedCapacity) != 0 || (device.AdminAccess != nil && *device.AdminAccess) {
		return errors.New("original allocation changed")
	}
	if e = syncDirectory(pluginDir); e != nil {
		return e
	}
	return publishClaimOriginal(dir, name, receipt)
}
