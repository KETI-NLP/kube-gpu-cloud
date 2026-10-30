//go:build linux

package imagecache

import (
	"context"
	"crypto/sha256"
	"fmt"
	"io/fs"
	"os"
	"path/filepath"
	"reflect"
	"strings"
	"testing"

	"github.com/containerd/containerd/v2/core/content"
	"github.com/containerd/containerd/v2/core/leases"
	"github.com/containerd/containerd/v2/core/metadata"
	"github.com/containerd/containerd/v2/core/snapshots"
	bolt "go.etcd.io/bbolt"
	"golang.org/x/sys/unix"
)

// Include inode/mode/mtime/bytes and directory mtimes: unchanged DB bytes alone
// would miss fs-verity constructor probes or temporary View/ingest directories.
func artifactState(t *testing.T, root string) map[string]string {
	t.Helper()
	out := map[string]string{}
	if e := filepath.WalkDir(root, func(p string, d fs.DirEntry, e error) error {
		if e != nil {
			return e
		}
		i, e := os.Lstat(p)
		if e != nil {
			return e
		}
		var q unix.Stat_t
		if e = unix.Lstat(p, &q); e != nil {
			return e
		}
		v := fmt.Sprintf("%d/%d/%d/%d/%d/%d/%d", q.Dev, q.Ino, q.Mode, q.Uid, q.Gid, q.Nlink, i.ModTime().UnixNano())
		if i.Mode().IsRegular() {
			b, e := os.ReadFile(p)
			if e != nil {
				return e
			}
			v += fmt.Sprintf("/%x", sha256.Sum256(b))
		}
		out[p] = v
		return nil
	}); e != nil {
		t.Fatal(e)
	}
	return out
}

func legacyView(t *testing.T, p Plan, v validated, name string, removeLogical bool) string {
	t.Helper()
	s, e := openStores(p, false)
	if e != nil {
		t.Fatal(e)
	}
	defer s.close()
	ctx := namespacedContext()
	if _, e = s.sn.View(ctx, name, v.ChainID); e != nil {
		t.Fatal(e)
	}
	key := ""
	if e = s.native.Walk(ctx, func(_ context.Context, i snapshots.Info) error {
		if i.Kind == snapshots.KindView {
			key = i.Name
		}
		return nil
	}); e != nil {
		t.Fatal(e)
	}
	if removeLogical {
		if e = s.sn.Remove(ctx, name); e != nil {
			t.Fatal(e)
		}
	}
	if key == "" {
		t.Fatal("fixture lacks native view")
	}
	return key
}

func TestCompletedCheckCreatesNoViewLeaseOrFileChangesEvenOnMissingACK(t *testing.T) {
	for _, badACK := range []bool{false, true} {
		t.Run(fmt.Sprint(badACK), func(t *testing.T) {
			p, _, _ := fixture(t)
			seed, e := Execute(p, strings.Repeat("a", 64), false, func(Message) error { return nil })
			if e != nil {
				t.Fatal(e)
			}
			before := artifactState(t, p.Root)
			calls := 0
			out, e := Execute(p, strings.Repeat("b", 64), true, func(m Message) error {
				calls++
				if !reflect.DeepEqual(m.Images, seed.Images) {
					t.Fatal("committed root changed")
				}
				if badACK {
					return Rejected
				}
				return nil
			})
			if calls != 1 || (e != nil) != badACK || (!badACK && out.Phase != "complete") || out.NativeAuthority {
				t.Fatalf("result %+v %v", out, e)
			}
			if !reflect.DeepEqual(before, artifactState(t, p.Root)) {
				t.Fatal("read-only recheck changed store")
			}
			q := p
			q.Profile = InventoryProfile
			q.Images = nil
			m, e := Inventory(q, strings.Repeat("c", 64))
			if e != nil || m.RetainedReadonlyViews != 0 || m.CommittedSnapshots != 1 {
				t.Fatalf("inventory %+v %v", m, e)
			}
			if !reflect.DeepEqual(before, artifactState(t, p.Root)) {
				t.Fatal("inventory changed files")
			}
			if _, e = os.Stat(seed.Images[0].Root); e != nil {
				t.Fatal(e)
			}
		})
	}
}

func TestLegacyCacheViewsAreReportedAndRetainedNotAdoptedOrCollected(t *testing.T) {
	p, v := cachedInventory(t)
	key := legacyView(t, p, v, "gpu-platform-image-"+strings.Repeat("d", 64)+"-0", true)
	before := artifactState(t, p.Root)
	for i := 0; i < 3; i++ {
		m, e := Inventory(p, strings.Repeat("e", 64))
		if e != nil || !m.CacheOnly || m.NativeAuthority || m.RetainedReadonlyViews != 1 {
			t.Fatalf("retained %+v %v", m, e)
		}
	}
	s, e := inspectStores(p)
	if e != nil {
		t.Fatal(e)
	}
	if _, e = s.reader.Stat(namespacedContext(), key); e != nil {
		t.Fatal("legacy view was removed")
	}
	s.close()
	if !reflect.DeepEqual(before, artifactState(t, p.Root)) {
		t.Fatal("inspection mutated legacy state")
	}
}

func TestViewClassificationDoesNotPermitUnknownOrWorkloadState(t *testing.T) {
	for _, fault := range []string{"logical-view", "foreign-name", "own-directory", "symlink-directory", "foreign-parent", "unknown-lease", "active", "extra-committed", "view-bound"} {
		t.Run(fault, func(t *testing.T) {
			p, v := cachedInventory(t)
			name := "gpu-platform-image-" + strings.Repeat("f", 64) + "-0"
			if fault == "foreign-name" {
				name = "foreign"
			}
			key := legacyView(t, p, v, name, fault != "logical-view")
			s, e := openStores(p, false)
			if e != nil {
				t.Fatal(e)
			}
			ctx := namespacedContext()
			switch fault {
			case "own-directory", "symlink-directory":
				// Read the official ID with a separate read-only handle after closing
				// the writer. Never guess a native directory from a key suffix.
				s.close()
				r, e := inspectStores(p)
				if e != nil {
					t.Fatal(e)
				}
				if _, e = r.reader.Stat(ctx, key); e != nil {
					t.Fatal(e)
				}
				path := filepath.Join(p.Root, "io.containerd.snapshotter.v1.native/snapshots", r.reader.lastID)
				r.close()
				if fault == "own-directory" {
					e = os.Mkdir(path, 0700)
				} else {
					e = os.Symlink("/TEST/foreign", path)
				}
				if e != nil {
					t.Fatal(e)
				}
				s = nil
			case "foreign-parent":
				if _, e = s.native.Prepare(ctx, "TEST-other", ""); e == nil {
					e = s.native.Commit(ctx, "TEST-parent", "TEST-other")
				}
				if e == nil {
					_, e = s.native.View(ctx, "k8s.io/987/gpu-platform-image-"+strings.Repeat("a", 64)+"-1", "TEST-parent")
				}
			case "unknown-lease":
				_, e = metadata.NewLeaseManager(s.db).Create(ctx, leases.WithID("Unknown-do-not-delete"))
			case "active":
				_, e = s.native.Prepare(ctx, "unresolved-active", "")
			case "extra-committed":
				if _, e = s.native.Prepare(ctx, "TEST-extra", ""); e == nil {
					e = s.native.Commit(ctx, "untracked-committed", "TEST-extra")
				}
			case "view-bound":
				for i := 1; i <= 256 && e == nil; i++ {
					_, e = s.native.View(ctx, fmt.Sprintf("k8s.io/%d/gpu-platform-image-%s-0", 1000+i, strings.Repeat("a", 64)), keyParent(t, s, key))
				}
			}
			if s != nil {
				s.close()
			}
			if e != nil {
				t.Fatal("fixture", e)
			}
			before := artifactState(t, p.Root)
			if out, e := Inventory(p, "reject"); e == nil || out.CacheOnly {
				t.Fatalf("accepted %s", fault)
			}
			if !reflect.DeepEqual(before, artifactState(t, p.Root)) {
				t.Fatal("rejection cleaned unknown state")
			}
		})
	}
}

func keyParent(t *testing.T, s *stores, key string) string {
	t.Helper()
	i, e := s.native.Stat(namespacedContext(), key)
	if e != nil {
		t.Fatal(e)
	}
	return i.Parent
}

func TestInspectionInterfacesCannotMutateOrCommitTheirStores(t *testing.T) {
	p, _ := cachedInventory(t)
	before := artifactState(t, p.Root)
	r, e := inspectStores(p)
	if e != nil {
		t.Fatal(e)
	}
	ctx := namespacedContext()
	if e = r.bolt.Update(func(*bolt.Tx) error { t.Fatal("writable metadata transaction"); return nil }); e != bolt.ErrDatabaseReadOnly {
		t.Fatal(e)
	}
	if e = r.reader.store.WithTransaction(ctx, true, func(context.Context) error { t.Fatal("writable native transaction"); return nil }); e == nil {
		t.Fatal("native writer allowed")
	}
	if _, e = r.reader.Prepare(ctx, "x", ""); e == nil {
		t.Fatal("Prepare")
	}
	if _, e = r.reader.View(ctx, "x", ""); e == nil {
		t.Fatal("View")
	}
	if _, e = r.reader.Update(ctx, snapshots.Info{}); e == nil {
		t.Fatal("Update")
	}
	if _, e = r.reader.Mounts(ctx, "x"); e == nil {
		t.Fatal("Mounts")
	}
	if r.reader.Commit(ctx, "x", "y") == nil || r.reader.Remove(ctx, "x") == nil {
		t.Fatal("snapshot mutation")
	}
	c := &contentInspection{root: filepath.Join(p.Root, "io.containerd.content.v1.content")}
	if _, e = c.Writer(ctx); e == nil {
		t.Fatal("Writer")
	}
	if _, e = c.Update(ctx, content.Info{}); e == nil {
		t.Fatal("content Update")
	}
	if c.Delete(ctx, "") == nil || c.Abort(ctx, "") == nil {
		t.Fatal("content mutation")
	}
	r.close()
	if !reflect.DeepEqual(before, artifactState(t, p.Root)) {
		t.Fatal("readonly interface modified files")
	}
}

func TestReadOnlyCheckRefusesUnknownLeaseAndRetainsIt(t *testing.T) {
	p, _, _ := fixture(t)
	if _, e := Execute(p, strings.Repeat("1", 64), false, func(Message) error { return nil }); e != nil {
		t.Fatal(e)
	}
	s, e := openStores(p, false)
	if e != nil {
		t.Fatal(e)
	}
	if _, e = metadata.NewLeaseManager(s.db).Create(namespacedContext(), leases.WithID("unknown")); e != nil {
		t.Fatal(e)
	}
	s.close()
	before := artifactState(t, p.Root)
	if _, e = Execute(p, strings.Repeat("2", 64), true, func(Message) error { t.Fatal("must not ACK unknown state"); return nil }); e == nil {
		t.Fatal("unknown lease accepted")
	}
	if !reflect.DeepEqual(before, artifactState(t, p.Root)) {
		t.Fatal("unknown data changed")
	}
}

func TestReadOnlyContentRejectsUnsafeOrInterruptedBackendWithoutCleanup(t *testing.T) {
	for _, fault := range []string{"symlink-blob", "hardlink-blob", "changed-blob", "ingest", "symlink-ingest", "symlink-blobs"} {
		t.Run(fault, func(t *testing.T) {
			p, _, _ := fixture(t)
			if _, e := Execute(p, strings.Repeat("3", 64), false, func(Message) error { return nil }); e != nil {
				t.Fatal(e)
			}
			base := filepath.Join(p.Root, "io.containerd.content.v1.content")
			blobs := filepath.Join(base, "blobs", "sha256")
			rows, e := os.ReadDir(blobs)
			if e != nil || len(rows) == 0 {
				t.Fatal("fixture blobs", e)
			}
			blob := filepath.Join(blobs, rows[0].Name())
			switch fault {
			case "symlink-blob":
				original := filepath.Join(t.TempDir(), "blob")
				if e = os.Rename(blob, original); e == nil {
					e = os.Symlink(original, blob)
				}
			case "hardlink-blob":
				e = os.Link(blob, filepath.Join(t.TempDir(), "blob"))
			case "changed-blob":
				if e = os.Chmod(blob, 0600); e == nil {
					e = os.WriteFile(blob, []byte("TEST-corruption"), 0600)
				}
			case "ingest":
				e = os.MkdirAll(filepath.Join(base, "ingest", "unresolved"), 0700)
			case "symlink-ingest":
				// The seed may leave an empty ingest directory; preserve it in
				// the fixture, then replace only its name for this negative test.
				ingest := filepath.Join(base, "ingest")
				if _, q := os.Lstat(ingest); q == nil {
					e = os.Rename(ingest, filepath.Join(t.TempDir(), "ingest"))
				}
				if e == nil {
					e = os.Symlink(t.TempDir(), ingest)
				}
			case "symlink-blobs":
				original := filepath.Join(t.TempDir(), "blobs")
				if e = os.Rename(filepath.Join(base, "blobs"), original); e == nil {
					e = os.Symlink(original, filepath.Join(base, "blobs"))
				}
			}
			if e != nil {
				t.Fatal("fixture", e)
			}
			before := artifactState(t, p.Root)
			if _, e = Execute(p, strings.Repeat("4", 64), true, func(Message) error { t.Fatal("must not ACK unsafe content"); return nil }); e == nil {
				t.Fatal("unsafe content accepted")
			}
			if !reflect.DeepEqual(before, artifactState(t, p.Root)) {
				t.Fatal("rejection changed unresolved backend")
			}
		})
	}
}
