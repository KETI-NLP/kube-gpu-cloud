//go:build linux

package imagecache

import (
	"context"
	"encoding/json"
	"os"
	"path/filepath"
	"runtime"
	"strings"
	"testing"

	"github.com/containerd/containerd/v2/core/metadata"
	"github.com/containerd/containerd/v2/core/snapshots"
	"github.com/containerd/containerd/v2/pkg/namespaces"
	digest "github.com/opencontainers/go-digest"
	specsgo "github.com/opencontainers/image-spec/specs-go"
	specs "github.com/opencontainers/image-spec/specs-go/v1"
	"golang.org/x/sys/unix"
)

// Go tests exercise the REAL cache API, not a full OCI filesystem verifier or
// native/GPU fixture authority. Python integration verifies the original OCI.
func fixture(t *testing.T) (Plan, validated, string) {
	t.Helper()
	base := t.TempDir()
	if e := os.Chmod(base, 0700); e != nil {
		t.Fatal(e)
	}
	root, stage := filepath.Join(base, "cache"), filepath.Join(base, "stage")
	for _, p := range []string{root, stage} {
		if e := os.Mkdir(p, 0700); e != nil {
			t.Fatal(e)
		}
	}
	prepared := filepath.Join(stage, "image")
	if e := os.Mkdir(prepared, 0755); e != nil {
		t.Fatal(e)
	}
	if e := os.Chmod(prepared, 0755); e != nil {
		t.Fatal(e)
	}
	if e := os.WriteFile(filepath.Join(prepared, "program"), []byte("original"), 0640); e != nil {
		t.Fatal(e)
	}
	open := func(p string) int {
		f, e := unix.Open(p, unix.O_RDONLY|unix.O_DIRECTORY|unix.O_NOFOLLOW, 0)
		if e != nil {
			t.Fatal(e)
		}
		t.Cleanup(func() { unix.Close(f) })
		return f
	}
	rfd, sfd, ifd := open(root), open(stage), open(prepared)
	rp, _ := fdPin(rfd)
	ip, _ := fdPin(ifd)
	cfg := specs.Image{Platform: specs.Platform{OS: "linux", Architecture: runtime.GOARCH}, RootFS: specs.RootFS{Type: "layers", DiffIDs: []digest.Digest{digest.FromString("original layer")}}}
	cfgraw, _ := json.Marshal(cfg)
	config := Blob{specs.MediaTypeImageConfig, digest.FromBytes(cfgraw), cfgraw}
	manifest := specs.Manifest{Versioned: specsgo.Versioned{SchemaVersion: 2}, MediaType: specs.MediaTypeImageManifest,
		Config: config.descriptor(), Layers: []specs.Descriptor{{MediaType: specs.MediaTypeImageLayerGzip, Digest: digest.FromString("compressed original"), Size: 1234}}}
	raw, _ := json.Marshal(manifest)
	mb := Blob{specs.MediaTypeImageManifest, digest.FromBytes(raw), raw}
	req := Request{Reference: "registry.example/program@" + mb.Digest.String(), Architecture: runtime.GOARCH, ParentFD: sfd, Name: "image", RootPin: ip,
		TreeSHA256: strings.Repeat("a", 64), ManifestDigest: mb.Digest, ConfigDigest: config.Digest, Blobs: []Blob{config, mb}}
	v, e := validate(req)
	if e != nil {
		t.Fatal(e)
	}
	if e := named(root, rp); e != nil {
		t.Fatal("fixture private root path", e)
	}
	if e := named(prepared, ip); e != nil {
		t.Fatalf("fixture image path: %s pin=%+v uid=%d", prepared, ip, os.Geteuid())
	}
	return Plan{Profile, root, rfd, rp, []Request{req}}, v, prepared
}

func TestOfficialStoresReopenGCAndOneActiveCopy(t *testing.T) {
	p, v, stage := fixture(t)
	var prepared Message
	out, e := Execute(p, strings.Repeat("1", 64), false, func(m Message) error { prepared = m; return nil })
	if e != nil || out.Phase != "complete" || out.NativeAuthority || out.LayerContentBytes != 0 {
		t.Fatalf("seed: %v", e)
	}
	if p.Images[0].RootPin != prepared.Images[0].Pin {
		t.Fatal("replaced original image inode")
	}
	if names, e := os.ReadDir(stage); e != nil || len(names) != 0 {
		t.Fatal("empty original snapshot directory was not preserved")
	}
	s, e := openStores(p, false)
	if e != nil {
		t.Fatal(e)
	}
	defer s.close()
	ctx := namespaces.WithNamespace(context.Background(), Namespace)
	if checkImage(ctx, s, v) != nil {
		t.Fatal("original image/config/chain identity lost")
	}
	for i := 0; i < 2; i++ {
		if _, e := s.db.GarbageCollect(ctx); e != nil {
			t.Fatal(e)
		}
	}
	if checkImage(ctx, s, v) != nil {
		t.Fatal("GC collected referenced metadata or final snapshot")
	}
	var count int
	if e := s.sn.Walk(ctx, func(_ context.Context, i snapshots.Info) error {
		count++
		if i.Name != v.ChainID || i.Parent != "" || i.Kind != snapshots.KindCommitted {
			t.Fatal("not exactly the full final root")
		}
		return nil
	}); e != nil {
		t.Fatal(e)
	}
	if count != 1 {
		t.Fatalf("intermediate copies: %d", count)
	}
	mounts, e := s.sn.Prepare(ctx, "own-active-test", v.ChainID)
	if e != nil {
		t.Fatal(e)
	}
	active, e := mountPath(p, mounts, false)
	if e != nil {
		t.Fatal(e)
	}
	raw, e := os.ReadFile(filepath.Join(active, "program"))
	if e != nil || string(raw) != "original" {
		t.Fatal("official active snapshot copy failed")
	}
	old, e := os.Stat(filepath.Join(prepared.Images[0].Root, "program"))
	if e != nil {
		t.Fatal(e)
	}
	copied, e := os.Stat(filepath.Join(active, "program"))
	if e != nil || os.SameFile(old, copied) {
		t.Fatal("active must be its own copy")
	}
	// Only the exact own effects-free test snapshot, never the image parent.
	if s.sn.Remove(ctx, "own-active-test") != nil {
		t.Fatal("own active test cleanup")
	}
	if _, e := os.Stat(filepath.Join(prepared.Images[0].Root, "program")); e != nil {
		t.Fatal("parent data removed")
	}
}

func TestMissingACKKeepsActiveDataAndNonExpiringCacheLease(t *testing.T) {
	p, _, _ := fixture(t)
	var prepared Message
	_, e := Execute(p, strings.Repeat("2", 64), false, func(m Message) error { prepared = m; return Rejected })
	if e == nil || len(prepared.Images) != 1 {
		t.Fatal("missing ACK accepted")
	}
	s, e := openStores(p, false)
	if e != nil {
		t.Fatal(e)
	}
	defer s.close()
	ctx := namespaces.WithNamespace(context.Background(), Namespace)
	ll, e := metadata.NewLeaseManager(s.db).List(ctx)
	if e != nil || len(ll) != 1 || ll[0].Labels["containerd.io/gc.expire"] != "" {
		t.Fatal("retained lease expired or missing")
	}
	imgs, e := metadata.NewImageStore(s.db).List(ctx)
	if e != nil || len(imgs) != 0 {
		t.Fatal("unverified image published")
	}
	if _, e := s.db.GarbageCollect(ctx); e != nil {
		t.Fatal(e)
	}
	raw, e := os.ReadFile(filepath.Join(prepared.Images[0].Root, "program"))
	if e != nil || string(raw) != "original" {
		t.Fatal("unacknowledged original data lost")
	}
}

func TestCheckViewsCleanOnlyOwnKeysAndLeaveCommittedInode(t *testing.T) {
	p, v, _ := fixture(t)
	seed, e := Execute(p, strings.Repeat("3", 64), false, func(Message) error { return nil })
	if e != nil {
		t.Fatal(e)
	}
	out, e := Execute(p, strings.Repeat("4", 64), true, func(m Message) error {
		if len(m.Images) != 1 || m.Images[0] != seed.Images[0] {
			t.Fatal("query adopted another root")
		}
		return nil
	})
	if e != nil || out.Phase != "complete" {
		t.Fatal(e)
	}
	s, e := openStores(p, false)
	if e != nil {
		t.Fatal(e)
	}
	defer s.close()
	ctx := namespaces.WithNamespace(context.Background(), Namespace)
	var count int
	s.sn.Walk(ctx, func(_ context.Context, i snapshots.Info) error {
		count++
		if i.Kind != snapshots.KindCommitted || i.Name != v.ChainID {
			t.Fatal("own temporary view left")
		}
		return nil
	})
	if count != 1 {
		t.Fatal("snapshot set changed")
	}
	ll, e := metadata.NewLeaseManager(s.db).List(ctx)
	if e != nil || len(ll) != 0 {
		t.Fatal("successful own cache lease retained")
	}
}

func TestRunningMetadataLockRefusedWithoutReopeningOrRepair(t *testing.T) {
	p, _, _ := fixture(t)
	if _, e := Execute(p, strings.Repeat("5", 64), false, func(Message) error { return nil }); e != nil {
		t.Fatal(e)
	}
	s, e := openStores(p, false)
	if e != nil {
		t.Fatal(e)
	}
	defer s.close()
	// A daemon has the official metadata DB lock, not our installer flock.
	if unix.Flock(p.RootFD, unix.LOCK_UN) != nil {
		t.Fatal("unlock own fixture")
	}
	fd, e := unix.Open(p.Root, unix.O_RDONLY|unix.O_DIRECTORY|unix.O_NOFOLLOW, 0)
	if e != nil {
		t.Fatal(e)
	}
	defer unix.Close(fd)
	other := p
	other.RootFD = fd
	if opened, e := openStores(other, false); e == nil {
		opened.close()
		t.Fatal("concurrent official metadata lock accepted")
	}
}
