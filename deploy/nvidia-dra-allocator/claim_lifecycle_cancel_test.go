package main

import (
	"os"
	"path/filepath"
	"testing"
)

func TestCancelledUIDIsFencedAfterRestart(t *testing.T) {
	root := t.TempDir()
	uid := "16f23692-d152-4f81-a2eb-ed189b4c63b2"
	other := "19f01f92-86c6-4edb-9318-83e00c11c71c"
	if err := rejectCancelledClaim(root, uid); err != nil {
		t.Fatal(err)
	}
	dir, err := privateOriginalsDirectory(root)
	if err != nil {
		t.Fatal(err)
	}
	file := uid + ".cancelled.json"
	for i := 0; i < 2; i++ {
		if err := publishClaimOriginal(dir, file, []byte("signed original")); err != nil {
			t.Fatal(err)
		}
	}
	if err := rejectCancelledClaim(root, uid); err == nil {
		t.Fatal("late preparation admitted")
	}
	if err := rejectCancelledClaim(root, other); err != nil {
		t.Fatal(err)
	}
	if err := publishClaimOriginal(dir, file, []byte("replacement")); err == nil {
		t.Fatal("changed receipt accepted")
	}
	// An unreadable or corrupt marker is still a fence.
	if err := os.Chmod(filepath.Join(dir, file), 0); err != nil {
		t.Fatal(err)
	}
	if err := rejectCancelledClaim(root, uid); err == nil {
		t.Fatal("invalid marker reopened claim")
	}
}
