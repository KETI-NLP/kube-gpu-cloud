package main

import (
	"bytes"
	"context"
	"crypto/ed25519"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"k8s.io/kubernetes/pkg/kubelet/checkpointmanager"
	"os"
	"path/filepath"
	"sigs.k8s.io/dra-driver-nvidia-gpu/pkg/flock"
	"testing"
	"time"

	"github.com/google/uuid"
	"github.com/stretchr/testify/require"
	resourceapi "k8s.io/api/resource/v1"
	"k8s.io/apimachinery/pkg/types"
	"k8s.io/dynamic-resource-allocation/kubeletplugin"
)

func lifecycleFixture() (*Checkpoint, string, PreparedClaim, []byte) {
	uid := uuid.NewString()
	cp := &Checkpoint{V2: &CheckpointV2{NodeBootID: uuid.NewString(), PreparedClaims: make(PreparedClaimsByUID)}}
	status, devs := nonEmptyClaimPayload()
	devs[0].ConfigState = DeviceConfigState{}
	devs[0].Devices[0].Gpu.Info = &GpuInfo{UUID: "GPU-" + uuid.NewString()}
	status.ReservedFor[0].UID = types.UID(uuid.NewString())
	status.Allocation = &resourceapi.AllocationResult{Devices: resourceapi.DeviceAllocationResult{Results: []resourceapi.DeviceRequestAllocationResult{{Driver: DriverName, Pool: "pool0", Device: "gpu-0"}}}}
	pc := PreparedClaim{Status: status, PreparedDevices: devs, CheckpointState: ClaimCheckpointStatePrepareCompleted}
	return cp, uid, pc, bytes.Repeat([]byte{3}, ed25519.SeedSize)
}
func TestSignedClaimCheckpoint(t *testing.T) {
	cp, uid, pc, seed := lifecycleFixture()
	now := time.Now().UTC()
	require.Error(t, transition(cp, uid, pc, false, seed, now))
	cp.V2.PreparedClaims[uid] = pc
	require.NoError(t, transition(cp, uid, pc, true, seed, now))
	first := cp.Lifecycles[uid].Prepared
	checkpoint, err := cp.MarshalCheckpoint()
	require.NoError(t, err)
	// Stock readers ignore the extension and retain their original checksums.
	var stock Checkpoint
	require.NoError(t, json.Unmarshal(checkpoint, &stock))
	require.NoError(t, stock.VerifyChecksum())
	require.Empty(t, stock.Lifecycles)
	restored := &Checkpoint{}
	require.NoError(t, restored.UnmarshalCheckpoint(checkpoint))
	require.NoError(t, restored.VerifyChecksum())
	require.Error(t, transition(restored, uid, pc, true, seed, now.Add(time.Second)))
	require.Error(t, transition(restored, uid, pc, false, bytes.Repeat([]byte{4}, 32), now))
	require.Error(t, transition(restored, uid, pc, false, seed, now.Add(-time.Second)))
	require.Nil(t, restored.Lifecycles[uid].Unprepared)
	require.NoError(t, transition(restored, uid, pc, false, seed, now.Add(time.Second)))
	delete(restored.V2.PreparedClaims, uid)
	checkpoint, err = restored.MarshalCheckpoint()
	require.NoError(t, err)
	final := &Checkpoint{}
	require.NoError(t, final.UnmarshalCheckpoint(checkpoint))
	require.NoError(t, final.VerifyChecksum())
	require.Empty(t, final.V2.PreparedClaims)
	require.Equal(t, first, final.Lifecycles[uid].Prepared)
	closed := final.Lifecycles[uid].Unprepared
	public := ed25519.NewKeyFromSeed(seed).Public().(ed25519.PublicKey)
	require.True(t, ed25519.Verify(public, append([]byte(lifecycleDomain), closed.Body...), closed.Signature))
	var event claimTransition
	require.NoError(t, json.Unmarshal(closed.Body, &event))
	hash := sha256.Sum256(first.Signature)
	require.Equal(t, hex.EncodeToString(hash[:]), event.PreparedSignatureSHA)
	require.Equal(t, "Unprepared", event.Phase)
	require.True(t, event.At.Equal(now.Add(time.Second)))
	require.Error(t, transition(final, uid, pc, false, seed, now.Add(2*time.Second)))
	_, err = prepareSigningSeed(final, uid, nil, t.TempDir())
	require.Error(t, err)
}
func TestIneligibleClaimGetsNoSignedEvent(t *testing.T) {
	for name, alter := range map[string]func(*PreparedClaim){
		"partial":          func(pc *PreparedClaim) { pc.CheckpointState = ClaimCheckpointStatePrepareStarted },
		"missing consumer": func(pc *PreparedClaim) { pc.Status.ReservedFor = nil },
		"foreign driver":   func(pc *PreparedClaim) { pc.Status.Allocation.Devices.Results[0].Driver = "other.example" },
		"admin":            func(pc *PreparedClaim) { yes := true; pc.Status.Allocation.Devices.Results[0].AdminAccess = &yes },
		"shared": func(pc *PreparedClaim) {
			id := types.UID(uuid.NewString())
			pc.Status.Allocation.Devices.Results[0].ShareID = &id
		},
		"mixed devices": func(pc *PreparedClaim) { pc.PreparedDevices = append(pc.PreparedDevices, pc.PreparedDevices[0]) },
	} {
		t.Run(name, func(t *testing.T) {
			cp, uid, pc, seed := lifecycleFixture()
			alter(&pc)
			require.Error(t, transition(cp, uid, pc, true, seed, time.Now()))
			require.Empty(t, cp.Lifecycles)
		})
	}
}

func TestMeteredPrepareRequiresSelectionKeyAndRetainedOriginal(t *testing.T) {
	cp, uid, pc, seed := lifecycleFixture()
	dir := t.TempDir()
	marked := map[string]string{lifecycleAnnotation: "v1"}
	untracked, err := prepareSigningSeed(cp, uid, nil, dir)
	require.NoError(t, err)
	require.Nil(t, untracked)
	_, err = prepareSigningSeed(cp, uid, marked, dir)
	require.Error(t, err)
	require.NoError(t, os.WriteFile(filepath.Join(dir, "claim-uid"), []byte(uid), 0600))
	_, err = prepareSigningSeed(cp, uid, marked, dir)
	require.Error(t, err)
	require.NoError(t, os.WriteFile(filepath.Join(dir, "seed.hex"), []byte(hex.EncodeToString(seed)), 0600))
	actual, err := prepareSigningSeed(cp, uid, marked, dir)
	require.NoError(t, err)
	require.Equal(t, seed, actual)
	now := time.Now()
	cp.V2.PreparedClaims[uid] = pc
	who, err := allocationIdentity(cp, uid, pc)
	require.NoError(t, err)
	key := ed25519.NewKeyFromSeed(seed)
	require.Error(t, verifyPrepared(cp.Lifecycles[uid], who, key, now))
	require.NoError(t, transition(cp, uid, pc, true, seed, now))
	before := cp.Lifecycles[uid].Prepared
	require.NoError(t, os.Remove(filepath.Join(dir, "claim-uid")))
	actual, err = prepareSigningSeed(cp, uid, marked, dir)
	require.NoError(t, err)
	require.NoError(t, verifyPrepared(cp.Lifecycles[uid], who, ed25519.NewKeyFromSeed(actual), now))
	require.Equal(t, before, cp.Lifecycles[uid].Prepared)
	who.PodUID = uuid.NewString()
	require.Error(t, verifyPrepared(cp.Lifecycles[uid], who, key, now))
}

func TestPrepareRPCRejectsUnsignedGrantAndReplaysOriginal(t *testing.T) {
	cp, uid, pc, seed := lifecycleFixture()
	dir := t.TempDir()
	manager, err := checkpointmanager.NewCheckpointManager(dir)
	require.NoError(t, err)
	flags := &Flags{kubeletPluginsDirectoryPath: t.TempDir()}
	state := &DeviceState{checkpointManager: manager, cplock: flock.NewFlock(filepath.Join(dir, "lock")), config: &Config{flags: flags}}
	require.NoError(t, os.Mkdir(state.config.DriverPluginPath(), 0700))
	cp.V2.PreparedClaims[uid] = pc
	require.NoError(t, manager.CreateCheckpoint(DriverPluginCheckpointFileBasename, cp))
	ctx := context.Background()
	claim := &resourceapi.ResourceClaim{Status: pc.Status}
	claim.UID = types.UID(uid)
	claim.Annotations = map[string]string{lifecycleAnnotation: "v1"}
	assertBlocked := func(reason string) {
		t.Helper()
		devices, err := state.prepareClaim(ctx, claim, dir)
		require.ErrorContains(t, err, reason)
		require.Empty(t, devices)
	}
	assertBlocked("selection not projected")
	require.NoError(t, os.WriteFile(filepath.Join(dir, "claim-uid"), []byte(uid), 0600))
	assertBlocked("seed.hex")
	require.NoError(t, os.WriteFile(filepath.Join(dir, "seed.hex"), []byte(hex.EncodeToString(seed)), 0600))
	assertBlocked("missing unique open")
	stored, err := state.getCheckpoint(ctx)
	require.NoError(t, err)
	require.Empty(t, stored.Lifecycles)

	require.NoError(t, transition(cp, uid, pc, true, seed, time.Now()))
	require.NoError(t, manager.CreateCheckpoint(DriverPluginCheckpointFileBasename, cp))
	require.NoError(t, os.Remove(filepath.Join(dir, "claim-uid")))
	for range 2 {
		devices, err := state.prepareClaim(ctx, claim, dir)
		require.NoError(t, err)
		require.Len(t, devices, 1)
	}
	claim.Status.ReservedFor[0].UID = types.UID(uuid.NewString())
	assertBlocked("current allocation differs")
	stored, err = state.getCheckpoint(ctx)
	require.NoError(t, err)
	require.Equal(t, cp.Lifecycles[uid].Prepared, stored.Lifecycles[uid].Prepared)
	require.Error(t, state.updateCheckpointChecked(ctx, func(candidate *Checkpoint) error {
		delete(candidate.V2.PreparedClaims, uid)
		return os.ErrInvalid
	}))
	stored, err = state.getCheckpoint(ctx)
	require.NoError(t, err)
	require.Contains(t, stored.V2.PreparedClaims, uid)
}

func TestUnprepareReplaysCommittedReturnToOriginalSpool(t *testing.T) {
	ctx := context.Background()
	config := &Config{flags: &Flags{kubeletPluginsDirectoryPath: t.TempDir()}}
	root := config.DriverPluginPath()
	require.NoError(t, os.Mkdir(root, 0700))
	manager, err := checkpointmanager.NewCheckpointManager(root)
	require.NoError(t, err)
	state := &DeviceState{checkpointManager: manager, cplock: flock.NewFlock(filepath.Join(root, "lock")), config: config}
	cp, uid, pc, seed := lifecycleFixture()
	now := time.Now()
	cp.V2.PreparedClaims[uid] = pc
	require.NoError(t, transition(cp, uid, pc, true, seed, now))
	require.NoError(t, manager.CreateCheckpoint(DriverPluginCheckpointFileBasename, cp))
	claim := &resourceapi.ResourceClaim{Status: pc.Status}
	claim.UID = types.UID(uid)
	secretDir := t.TempDir()
	require.NoError(t, os.WriteFile(filepath.Join(secretDir, "seed.hex"), []byte(hex.EncodeToString(seed)), 0600))
	devices, err := state.prepareClaim(ctx, claim, secretDir)
	require.NoError(t, err)
	require.Len(t, devices, 1)
	spool := filepath.Join(root, claimOriginalsDirectory)
	preparedPath := filepath.Join(spool, uid+".prepared.json")
	original, err := os.ReadFile(preparedPath)
	require.NoError(t, err)
	// Fail publication after physical cleanup and a successful terminal commit.
	ref := kubeletplugin.NamespacedObject{UID: types.UID(uid)}
	terminal := filepath.Join(spool, uid+".unprepared.json")
	require.NoError(t, os.WriteFile(terminal, []byte("conflict"), 0600))
	require.ErrorContains(t, state.deleteClaimFromCheckpoint(ctx, ref, true, secretDir), "differs")
	cp, err = state.getCheckpoint(ctx)
	require.NoError(t, err)
	require.NotContains(t, cp.V2.PreparedClaims, uid)
	require.NotNil(t, cp.Lifecycles[uid].Unprepared)
	require.NoError(t, os.Remove(terminal))
	require.NoError(t, state.Unprepare(ctx, ref))
	before, err := os.Stat(terminal)
	require.NoError(t, err)
	require.NoError(t, state.Unprepare(ctx, ref))
	after, err := os.Stat(terminal)
	require.NoError(t, err)
	require.True(t, os.SameFile(before, after))
	var proof struct {
		Identity claimIdentity
		Events   claimLifecycle
	}
	closed, err := os.ReadFile(terminal)
	require.NoError(t, err)
	require.NoError(t, json.Unmarshal(closed, &proof))
	require.Equal(t, uid, proof.Identity.ClaimUID)
	require.Equal(t, *cp.Lifecycles[uid], proof.Events)
	// Losing an opening cannot fabricate it from the terminal checkpoint.
	require.NoError(t, os.Remove(terminal))
	require.NoError(t, os.Remove(preparedPath))
	require.NoError(t, state.Unprepare(ctx, ref))
	require.NoFileExists(t, preparedPath)
	require.NoFileExists(t, terminal)
	require.NoError(t, os.WriteFile(preparedPath, append(original, 'x'), 0600))
	require.ErrorContains(t, state.Unprepare(ctx, ref), "original differs")
	require.NoFileExists(t, terminal)
}
