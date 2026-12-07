// Prospective evidence from the NVIDIA DRA driver's serialized checkpoint commit.
package main

import (
	"bytes"
	"crypto/ed25519"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"os"
	"path/filepath"
	"strings"
	"time"

	"github.com/google/uuid"
	"k8s.io/klog/v2"
)

const lifecycleDomain = "gpu-platform:nvidia-dra-claim:v1\x00"

type signedTransition struct {
	Body      []byte `json:"body"`
	Signature []byte `json:"signature"`
}
type claimLifecycle struct {
	Prepared   signedTransition  `json:"prepared"`
	Unprepared *signedTransition `json:"unprepared,omitempty"`
	Reused     bool              `json:"reused,omitempty"`
}
type claimIdentity struct {
	ClaimUID   string `json:"claimUID"`
	PodUID     string `json:"podUID"`
	BootID     string `json:"bootID"`
	DeviceUUID string `json:"deviceUUID"`
	Pool       string `json:"pool"`
	Device     string `json:"device"`
}
type claimTransition struct {
	claimIdentity
	Phase                string    `json:"phase"`
	At                   time.Time `json:"at"`
	PreparedSignatureSHA string    `json:"preparedSignatureSHA,omitempty"`
}

func canonicalUID(s string) bool {
	id, err := uuid.Parse(s)
	return err == nil && id != uuid.Nil && id.String() == s
}

func allocationIdentity(cp *Checkpoint, uid string, pc PreparedClaim) (claimIdentity, error) {
	invalid := errors.New("expected one reserved Pod and one exclusive full GPU")
	if !canonicalUID(uid) || !canonicalUID(cp.GetNodeBootID()) || pc.CheckpointState != ClaimCheckpointStatePrepareCompleted ||
		len(pc.Status.ReservedFor) != 1 || pc.Status.Allocation == nil || len(pc.Status.Allocation.Devices.Results) != 1 ||
		len(pc.PreparedDevices) != 1 || pc.PreparedDevices[0] == nil || len(pc.PreparedDevices[0].Devices) != 1 {
		return claimIdentity{}, invalid
	}
	pod := pc.Status.ReservedFor[0]
	result := pc.Status.Allocation.Devices.Results[0]
	group := pc.PreparedDevices[0]
	gpu := group.Devices[0].Gpu
	if pod.APIGroup != "" || pod.Resource != "pods" || !canonicalUID(string(pod.UID)) ||
		result.Driver != DriverName || result.Pool == "" || result.Device == "" ||
		(result.AdminAccess != nil && *result.AdminAccess) || result.ShareID != nil || len(result.ConsumedCapacity) != 0 ||
		gpu == nil || gpu.Info == nil || gpu.Device == nil || gpu.Device.ShareID != nil ||
		gpu.Device.DeviceName != result.Device || gpu.Device.PoolName != result.Pool ||
		!strings.HasPrefix(gpu.Info.UUID, "GPU-") || !canonicalUID(strings.TrimPrefix(gpu.Info.UUID, "GPU-")) ||
		group.ConfigState.MpsControlDaemonID != "" || (group.ConfigState.MpsApplied != nil && *group.ConfigState.MpsApplied) ||
		(group.ConfigState.TimeSliceApplied != nil && *group.ConfigState.TimeSliceApplied) {
		return claimIdentity{}, invalid
	}
	return claimIdentity{uid, string(pod.UID), cp.GetNodeBootID(), gpu.Info.UUID, result.Pool, result.Device}, nil
}

func transition(cp *Checkpoint, uid string, pc PreparedClaim, prepare bool, seed []byte, now time.Time) error {
	who, err := allocationIdentity(cp, uid, pc)
	if err != nil {
		return err
	}
	if len(seed) != ed25519.SeedSize {
		return errors.New("invalid DRA signing seed")
	}
	key := ed25519.NewKeyFromSeed(seed)
	event := claimTransition{claimIdentity: who, At: now.UTC()}
	if prepare {
		if len(cp.Lifecycles) >= 128 {
			return errors.New("DRA evidence checkpoint full")
		}
		if cp.Lifecycles[uid] != nil {
			return errors.New("lifecycle slot already occupied")
		}
		event.Phase = "Prepared"
	} else {
		if err := verifyPrepared(cp.Lifecycles[uid], who, key, now); err != nil {
			return err
		}
		hash := sha256.Sum256(cp.Lifecycles[uid].Prepared.Signature)
		event.Phase, event.PreparedSignatureSHA = "Unprepared", hex.EncodeToString(hash[:])
	}
	body, err := json.Marshal(event)
	if err != nil {
		return err
	}
	signed := signedTransition{body, ed25519.Sign(key, append([]byte(lifecycleDomain), body...))}
	if prepare {
		if cp.Lifecycles == nil {
			cp.Lifecycles = make(map[string]*claimLifecycle)
		}
		cp.Lifecycles[uid] = &claimLifecycle{Prepared: signed}
	} else {
		cp.Lifecycles[uid].Unprepared = &signed
	}
	return nil
}

const lifecycleDirectory = "/run/gpu-platform-dra"
const lifecycleAnnotation = "gpu-platform.io/claim-lifecycle"

func verifyPrepared(history *claimLifecycle, who claimIdentity, key ed25519.PrivateKey, now time.Time) error {
	if history == nil || history.Unprepared != nil || history.Reused {
		return errors.New("missing unique open prepared event")
	}
	opened := history.Prepared
	var event claimTransition
	if !ed25519.Verify(key.Public().(ed25519.PublicKey), append([]byte(lifecycleDomain), opened.Body...), opened.Signature) ||
		json.Unmarshal(opened.Body, &event) != nil || event.Phase != "Prepared" || event.claimIdentity != who ||
		event.At.IsZero() || event.PreparedSignatureSHA != "" || now.Before(event.At) {
		return errors.New("original prepared event differs")
	}
	return nil
}

func readSigningSeed(directory string) ([]byte, error) {
	raw, err := os.ReadFile(filepath.Join(directory, "seed.hex"))
	if err != nil {
		return nil, err
	}
	seed, err := hex.DecodeString(string(bytes.TrimSpace(raw)))
	if err != nil || len(seed) != ed25519.SeedSize {
		return nil, errors.New("invalid DRA signing seed")
	}
	return seed, nil
}

// A retained open can be retried even after the controller selects the next claim.
func prepareSigningSeed(cp *Checkpoint, uid string, annotations map[string]string, directory string) ([]byte, error) {
	mode, required := annotations[lifecycleAnnotation]
	if required && mode != "v1" {
		return nil, errors.New("unsupported claim lifecycle version")
	}
	history, retained := cp.Lifecycles[uid]
	if retained {
		if history == nil || history.Unprepared != nil || history.Reused ||
			cp.V2.PreparedClaims[uid].CheckpointState != ClaimCheckpointStatePrepareCompleted {
			return nil, errors.New("claim lifecycle already consumed or incomplete")
		}
	} else {
		selected, err := os.ReadFile(filepath.Join(directory, "claim-uid"))
		if err != nil && !os.IsNotExist(err) {
			return nil, err
		}
		if uid == "" || string(bytes.TrimSpace(selected)) != uid {
			if required {
				return nil, errors.New("metered claim selection not projected")
			}
			return nil, nil
		}
		if !canonicalUID(uid) || len(cp.Lifecycles) >= 128 {
			return nil, errors.New("invalid or unavailable claim lifecycle slot")
		}
	}
	return readSigningSeed(directory)
}

// Physical cleanup must still proceed if terminal evidence cannot be signed.
func recordClaimReturn(cp *Checkpoint, uid string, pc PreparedClaim, signingDirectory string) {
	if cp.Lifecycles[uid] == nil {
		return
	}
	seed, err := readSigningSeed(signingDirectory)
	if err == nil {
		err = transition(cp, uid, pc, false, seed, time.Now())
	}
	if err != nil {
		klog.Errorf("DRA return evidence unavailable for claim %s: %v", uid, err)
	}
}
