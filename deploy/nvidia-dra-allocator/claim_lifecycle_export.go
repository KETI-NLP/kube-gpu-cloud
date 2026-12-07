// Publish only the enrolled claim's committed originals to the node collector.
package main

import (
	"bytes"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"os"
	"path/filepath"
	"syscall"

	"k8s.io/klog/v2"
)

const claimOriginalsDirectory = "gpu-platform-claim-originals"

func syncDirectory(path string) error {
	f, err := os.Open(path)
	if err != nil {
		return err
	}
	defer f.Close()
	return f.Sync()
}

// The directory is under the driver's existing persistent plugin directory.
func privateOriginalsDirectory(pluginDir string) (string, error) {
	dir := filepath.Join(pluginDir, claimOriginalsDirectory)
	if err := os.Mkdir(dir, 0700); err != nil && !errors.Is(err, os.ErrExist) {
		return "", err
	}
	info, err := os.Lstat(dir)
	if err != nil {
		return "", err
	}
	if !info.IsDir() || info.Mode().Perm()&0077 != 0 || info.Sys().(*syscall.Stat_t).Uid != uint32(os.Geteuid()) {
		return "", errors.New("expected a private driver-owned originals directory")
	}
	return dir, syncDirectory(pluginDir)
}

func compareClaimOriginal(path string, expected []byte) error {
	f, err := os.OpenFile(path, os.O_RDONLY|syscall.O_NOFOLLOW|syscall.O_NONBLOCK, 0)
	if err != nil {
		return err
	}
	defer f.Close()
	info, err := f.Stat()
	if err != nil {
		return err
	}
	if !info.Mode().IsRegular() || info.Mode().Perm()&0077 != 0 || info.Sys().(*syscall.Stat_t).Uid != uint32(os.Geteuid()) {
		return errors.New("expected a private driver-owned original")
	}
	actual, err := io.ReadAll(io.LimitReader(f, int64(len(expected))+1))
	if err != nil {
		return err
	}
	if !bytes.Equal(actual, expected) {
		return errors.New("retained DRA original differs from checkpoint")
	}
	return nil
}

func publishClaimOriginal(dir, name string, data []byte) error {
	path := filepath.Join(dir, name)
	if err := compareClaimOriginal(path, data); !errors.Is(err, os.ErrNotExist) {
		if err != nil {
			return err
		}
		return syncDirectory(dir)
	}
	f, err := os.CreateTemp(dir, ".claim-original-*")
	if err != nil {
		return err
	}
	defer os.Remove(f.Name())
	if _, err = f.Write(data); err == nil {
		err = f.Sync()
	}
	closeErr := f.Close()
	if err != nil || closeErr != nil {
		return errors.Join(err, closeErr)
	}
	if err := os.Link(f.Name(), path); err != nil {
		if !errors.Is(err, os.ErrExist) {
			return err
		}
		if err := compareClaimOriginal(path, data); err != nil {
			return err
		}
	}
	return syncDirectory(dir)
}

// Call only after checkpoint commit, while the caller still owns the device state lock.
func retainClaimOriginal(pluginDir string, cp *Checkpoint, uid string, prepared bool) error {
	h := cp.Lifecycles[uid]
	if h == nil {
		return nil
	}
	if !canonicalUID(uid) || h.Reused {
		return errors.New("invalid DRA original identity")
	}
	var opened claimTransition
	if err := json.Unmarshal(h.Prepared.Body, &opened); err != nil {
		return err
	}
	if opened.Phase != "Prepared" || opened.ClaimUID != uid || opened.BootID != cp.GetNodeBootID() {
		return errors.New("original does not match the committed claim")
	}
	pc, present := cp.V2.PreparedClaims[uid]
	if prepared {
		who, err := allocationIdentity(cp, uid, pc)
		if err != nil || !present || h.Unprepared != nil || who != opened.claimIdentity {
			return errors.New("expected committed exclusive prepared device")
		}
	} else if present || h.Unprepared == nil {
		return errors.New("no signed completed DRA return")
	}
	// Keep the same deterministic per-claim JSON accepted by the Python source.
	identity := map[string]string{"claimUID": uid, "podUID": opened.PodUID, "bootID": opened.BootID,
		"pool": opened.Pool, "device": opened.Device, "deviceUUID": opened.DeviceUUID}
	events := map[string]signedTransition{"prepared": h.Prepared}
	proof := map[string]any{"events": events, "identity": identity}
	raw, err := json.Marshal(proof)
	if err != nil {
		return err
	}
	dir, err := privateOriginalsDirectory(pluginDir)
	if err != nil {
		return err
	}
	first := uid + ".prepared.json"
	if prepared {
		return publishClaimOriginal(dir, first, raw)
	}
	if err := compareClaimOriginal(filepath.Join(dir, first), raw); err != nil {
		// Preparation may have committed and then failed before delivery to kubelet.
		// Preserve the evidence gap without stranding an already-cleaned device.
		if errors.Is(err, os.ErrNotExist) {
			klog.Warningf("DRA opening was not retained for claim %s; skipping terminal export", uid)
			return nil
		}
		return fmt.Errorf("original opening required for DRA return: %w", err)
	}
	events["unprepared"] = *h.Unprepared
	raw, err = json.Marshal(proof)
	if err != nil {
		return err
	}
	return publishClaimOriginal(dir, uid+".unprepared.json", raw)
}
