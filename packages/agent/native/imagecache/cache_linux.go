//go:build linux

// Package imagecache seeds only an installer-owned offline image cache before
// the daemon starts. Official containerd stores/native snapshots, no alternate
// snapshotter, task API, workload owner, grant, fence or accounting authority.
package imagecache

import (
	"bufio"
	"bytes"
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"os"
	"path/filepath"
	"regexp"
	"runtime"
	"strconv"
	"strings"
	"time"

	"github.com/containerd/containerd/v2/core/content"
	"github.com/containerd/containerd/v2/core/images"
	"github.com/containerd/containerd/v2/core/images/usage"
	"github.com/containerd/containerd/v2/core/leases"
	"github.com/containerd/containerd/v2/core/metadata"
	"github.com/containerd/containerd/v2/core/mount"
	"github.com/containerd/containerd/v2/core/snapshots"
	"github.com/containerd/containerd/v2/core/snapshots/storage"
	"github.com/containerd/containerd/v2/pkg/namespaces"
	"github.com/containerd/containerd/v2/plugins/content/local"
	"github.com/containerd/containerd/v2/plugins/snapshots/native"
	"github.com/containerd/log"
	"github.com/containerd/platforms"
	digest "github.com/opencontainers/go-digest"
	"github.com/opencontainers/image-spec/identity"
	specs "github.com/opencontainers/image-spec/specs-go/v1"
	bolt "go.etcd.io/bbolt"
	"golang.org/x/sys/unix"
)

const Profile = "gpu-platform-offline-final-image-cache/v1"
const Namespace = "k8s.io"
const InventoryProfile = "gpu-platform-offline-image-store-inventory/v2"

var Rejected = errors.New("RuntimeOfflineImageCacheRejected")
var hashPattern = regexp.MustCompile(`^sha256:[0-9a-f]{64}$`)
var leafPattern = regexp.MustCompile(`^[0-9]+$`)

type Pin struct {
	Device uint64 `json:"device"`
	Inode  uint64 `json:"inode"`
	Owner  uint32 `json:"owner"`
	Group  uint32 `json:"group"`
	Mode   uint32 `json:"mode"`
}

func pin(s *unix.Stat_t) Pin { return Pin{s.Dev, s.Ino, s.Uid, s.Gid, s.Mode} }
func fdPin(fd int) (Pin, error) {
	var s unix.Stat_t
	if unix.Fstat(fd, &s) != nil {
		return Pin{}, Rejected
	}
	return pin(&s), nil
}
func leaf(name string) bool {
	return name != "" && name != "." && name != ".." && len(name) <= 255 && !strings.ContainsAny(name, "/\x00")
}
func same(fd int, expected Pin) error {
	p, e := fdPin(fd)
	if e != nil || p != expected {
		return Rejected
	}
	return nil
}

// Match the original inherited directory, walking ALL names without symlinks.
func named(path string, expected Pin) error {
	if path == "/" || !filepath.IsAbs(path) || filepath.Clean(path) != path || strings.ContainsRune(path, 0) {
		return Rejected
	}
	fd, e := unix.Open("/", unix.O_RDONLY|unix.O_DIRECTORY|unix.O_CLOEXEC, 0)
	if e != nil {
		return Rejected
	}
	defer func() { unix.Close(fd) }()
	parts := strings.Split(path[1:], "/")
	for i, part := range parts {
		next, e := unix.Openat(fd, part, unix.O_RDONLY|unix.O_DIRECTORY|unix.O_NOFOLLOW|unix.O_CLOEXEC, 0)
		if e != nil {
			return Rejected
		}
		unix.Close(fd)
		fd = next
		p, e := fdPin(fd)
		if e != nil {
			return e
		}
		sticky := i == 0 && part == "tmp" && p.Mode&07777 == 01777
		if (!sticky && p.Owner != 0 && p.Owner != uint32(os.Geteuid())) || (!sticky && p.Mode&0022 != 0) {
			return Rejected
		}
	}
	return same(fd, expected)
}

type Blob struct {
	MediaType string        `json:"media_type"`
	Digest    digest.Digest `json:"digest"`
	Data      []byte        `json:"data"`
}

func (b Blob) descriptor() specs.Descriptor {
	return specs.Descriptor{MediaType: b.MediaType, Digest: b.Digest, Size: int64(len(b.Data))}
}

type Request struct {
	Reference      string        `json:"reference"`
	Architecture   string        `json:"architecture"`
	ParentFD       int           `json:"parent_fd"`
	Name           string        `json:"name"`
	RootPin        Pin           `json:"root_pin"`
	TreeSHA256     string        `json:"tree_sha256"`
	ManifestDigest digest.Digest `json:"manifest_digest"`
	ConfigDigest   digest.Digest `json:"config_digest"`
	Blobs          []Blob        `json:"blobs"`
}
type Plan struct {
	Profile string    `json:"profile"`
	Root    string    `json:"root"`
	RootFD  int       `json:"root_fd"`
	RootPin Pin       `json:"root_pin"`
	Images  []Request `json:"images"`
}
type validated struct {
	Request
	Target  specs.Descriptor
	ChainID string
	Config  specs.Image
}

func validate(r Request) (validated, error) {
	v := validated{Request: r}
	if r.Architecture != runtime.GOARCH || !leaf(r.Name) || !hashPattern.MatchString("sha256:"+r.TreeSHA256) || len(r.Blobs) < 2 || len(r.Blobs) > 3 {
		return v, Rejected
	}
	suffix := strings.LastIndex(r.Reference, "@")
	if suffix < 1 || !hashPattern.MatchString(r.Reference[suffix+1:]) || strings.ContainsAny(r.Reference, " \t\r\n\x00") {
		return v, Rejected
	}
	docs := map[digest.Digest]Blob{}
	for _, b := range r.Blobs {
		if len(b.Data) == 0 || len(b.Data) > 1048576 || !hashPattern.MatchString(b.Digest.String()) || digest.FromBytes(b.Data) != b.Digest {
			return v, Rejected
		}
		if _, ok := docs[b.Digest]; ok {
			return v, Rejected
		}
		docs[b.Digest] = b
	}
	target, ok := docs[digest.Digest(r.Reference[suffix+1:])]
	if !ok {
		return v, Rejected
	}
	v.Target = target.descriptor()
	manifest := target
	used := map[digest.Digest]bool{target.Digest: true}
	switch target.MediaType {
	case specs.MediaTypeImageIndex, "application/vnd.docker.distribution.manifest.list.v2+json":
		var idx specs.Index
		if json.Unmarshal(target.Data, &idx) != nil || idx.SchemaVersion != 2 {
			return v, Rejected
		}
		count := 0
		for _, d := range idx.Manifests {
			if d.Platform != nil && d.Platform.OS == "linux" && d.Platform.Architecture == r.Architecture {
				count++
				b, ok := docs[d.Digest]
				if !ok || b.descriptor().Size != d.Size || b.MediaType != d.MediaType {
					return v, Rejected
				}
				manifest = b
			}
		}
		if count != 1 {
			return v, Rejected
		}
		used[manifest.Digest] = true
	case specs.MediaTypeImageManifest, "application/vnd.docker.distribution.manifest.v2+json":
	default:
		return v, Rejected
	}
	if manifest.Digest != r.ManifestDigest {
		return v, Rejected
	}
	if manifest.MediaType != specs.MediaTypeImageManifest && manifest.MediaType != "application/vnd.docker.distribution.manifest.v2+json" {
		return v, Rejected
	}
	var m specs.Manifest
	if json.Unmarshal(manifest.Data, &m) != nil || m.SchemaVersion != 2 || m.Config.Digest != r.ConfigDigest {
		return v, Rejected
	}
	cfg, ok := docs[m.Config.Digest]
	if !ok || cfg.MediaType != m.Config.MediaType || int64(len(cfg.Data)) != m.Config.Size {
		return v, Rejected
	}
	if cfg.MediaType != specs.MediaTypeImageConfig && cfg.MediaType != "application/vnd.docker.container.image.v1+json" {
		return v, Rejected
	}
	if json.Unmarshal(cfg.Data, &v.Config) != nil || v.Config.OS != "linux" || v.Config.Architecture != r.Architecture || v.Config.RootFS.Type != "layers" || len(v.Config.RootFS.DiffIDs) == 0 || len(v.Config.RootFS.DiffIDs) > 256 || len(v.Config.RootFS.DiffIDs) != len(m.Layers) {
		return v, Rejected
	}
	for _, d := range v.Config.RootFS.DiffIDs {
		if !hashPattern.MatchString(d.String()) {
			return v, Rejected
		}
	}
	used[cfg.Digest] = true
	if len(used) != len(docs) {
		return v, Rejected
	}
	v.ChainID = identity.ChainID(v.Config.RootFS.DiffIDs).String()
	return v, nil
}

type stores struct {
	db     *metadata.DB
	bolt   *bolt.DB
	native snapshots.Snapshotter
	sn     snapshots.Snapshotter
}

func (s *stores) close() { s.native.Close(); s.bolt.Close() }
func openStores(p Plan, fresh bool) (*stores, error) {
	if same(p.RootFD, p.RootPin) != nil || named(p.Root, p.RootPin) != nil || p.RootPin.Owner != uint32(os.Geteuid()) || p.RootPin.Mode != unix.S_IFDIR|0700 {
		return nil, Rejected
	}
	if e := unix.Flock(p.RootFD, unix.LOCK_EX|unix.LOCK_NB); e != nil {
		return nil, Rejected
	}
	names, e := os.ReadDir(p.Root)
	if e != nil || (fresh && len(names) != 0) {
		return nil, Rejected
	}
	dirs := []string{"io.containerd.content.v1.content", "io.containerd.snapshotter.v1.native", "io.containerd.metadata.v1.bolt"}
	for _, n := range dirs {
		if fresh {
			if e := unix.Mkdirat(p.RootFD, n, 0700); e != nil {
				return nil, Rejected
			}
		}
		fd, e := unix.Openat(p.RootFD, n, unix.O_RDONLY|unix.O_DIRECTORY|unix.O_NOFOLLOW|unix.O_CLOEXEC, 0)
		if e != nil {
			return nil, Rejected
		}
		q, e := fdPin(fd)
		unix.Close(fd)
		if e != nil || q.Owner != uint32(os.Geteuid()) || q.Mode&0077 != 0 {
			return nil, Rejected
		}
	}
	if !fresh {
		fd, e := unix.Openat(p.RootFD, dirs[1]+"/snapshots", unix.O_RDONLY|unix.O_DIRECTORY|unix.O_NOFOLLOW|unix.O_CLOEXEC, 0)
		if e != nil {
			return nil, Rejected
		}
		q, e := fdPin(fd)
		unix.Close(fd)
		if e != nil || q.Owner != uint32(os.Geteuid()) || q.Mode != unix.S_IFDIR|0700 {
			return nil, Rejected
		}
		for _, n := range []string{dirs[1] + "/metadata.db", dirs[2] + "/meta.db"} {
			fd, e := unix.Openat(p.RootFD, n, unix.O_RDONLY|unix.O_NOFOLLOW|unix.O_CLOEXEC, 0)
			if e != nil {
				return nil, Rejected
			}
			var info unix.Stat_t
			bad := unix.Fstat(fd, &info) != nil || info.Mode&unix.S_IFMT != unix.S_IFREG || info.Uid != uint32(os.Geteuid()) || info.Nlink != 1 || info.Mode&0077 != 0
			unix.Close(fd)
			if bad {
				return nil, Rejected
			}
		}
	}
	cs, e := local.NewStore(filepath.Join(p.Root, dirs[0]))
	if e != nil {
		return nil, Rejected
	}
	ns, e := native.NewSnapshotter(filepath.Join(p.Root, dirs[1]))
	if e != nil {
		return nil, Rejected
	}
	b, e := bolt.Open(filepath.Join(p.Root, dirs[2], "meta.db"), 0600, &bolt.Options{Timeout: time.Millisecond, NoFreelistSync: true})
	if e != nil {
		ns.Close()
		return nil, Rejected
	}
	db := metadata.NewDB(b, cs, map[string]snapshots.Snapshotter{"native": ns})
	if fresh {
		if e := db.Init(context.Background()); e != nil {
			ns.Close()
			b.Close()
			return nil, Rejected
		}
	}
	return &stores{db: db, bolt: b, native: ns, sn: db.Snapshotter("native")}, nil
}

type Moved struct {
	Reference string `json:"reference"`
	Root      string `json:"root"`
	Pin       Pin    `json:"pin"`
	ChainID   string `json:"chain_id"`
}
type Message struct {
	Profile           string  `json:"profile"`
	Phase             string  `json:"phase"`
	PlanSHA256        string  `json:"plan_sha256"`
	Images            []Moved `json:"images"`
	LayerContentBytes int     `json:"layer_content_bytes"`
	NativeAuthority   bool    `json:"native_authority"`
}

func mountPath(p Plan, mounts []mount.Mount, ro bool) (string, error) {
	if len(mounts) != 1 || mounts[0].Type != "bind" {
		return "", Rejected
	}
	root := filepath.Join(p.Root, "io.containerd.snapshotter.v1.native", "snapshots")
	source := mounts[0].Source
	if filepath.Dir(source) != root || !leafPattern.MatchString(filepath.Base(source)) {
		return "", Rejected
	}
	want := "rw"
	if ro {
		want = "ro"
	}
	found := false
	for _, o := range mounts[0].Options {
		if o == want {
			found = true
		}
	}
	if !found {
		return "", Rejected
	}
	return source, nil
}
func move(p Plan, v validated, path string) error {
	if v.RootPin.Device != p.RootPin.Device || v.RootPin.Owner != uint32(os.Geteuid()) || v.RootPin.Mode != unix.S_IFDIR|0755 {
		return Rejected
	}
	parent, e := fdPin(v.ParentFD)
	if e != nil || parent.Owner != uint32(os.Geteuid()) || parent.Mode != unix.S_IFDIR|0700 {
		return Rejected
	}
	src, e := unix.Openat(v.ParentFD, v.Name, unix.O_RDONLY|unix.O_DIRECTORY|unix.O_NOFOLLOW|unix.O_CLOEXEC, 0)
	if e != nil {
		return Rejected
	}
	defer unix.Close(src)
	if same(src, v.RootPin) != nil || named(p.Root, p.RootPin) != nil {
		return Rejected
	}
	dir, e := unix.Open(filepath.Dir(path), unix.O_RDONLY|unix.O_DIRECTORY|unix.O_NOFOLLOW|unix.O_CLOEXEC, 0)
	if e != nil {
		return Rejected
	}
	defer unix.Close(dir)
	dst, e := unix.Openat(dir, filepath.Base(path), unix.O_RDONLY|unix.O_DIRECTORY|unix.O_NOFOLLOW|unix.O_CLOEXEC, 0)
	if e != nil {
		return Rejected
	}
	defer unix.Close(dst)
	old, e := fdPin(dst)
	if e != nil || old.Device != p.RootPin.Device || old.Owner != uint32(os.Geteuid()) || old.Mode != unix.S_IFDIR|0755 {
		return Rejected
	}
	names, e := os.ReadDir(path)
	if e != nil || len(names) != 0 {
		return Rejected
	}
	if e := unix.Renameat2(v.ParentFD, v.Name, dir, filepath.Base(path), unix.RENAME_EXCHANGE); e != nil {
		return Rejected
	}
	// Keep the original empty directory at the old staging name. No deletion.
	if named(path, v.RootPin) != nil {
		return Rejected
	}
	var swapped unix.Stat_t
	if unix.Fstatat(v.ParentFD, v.Name, &swapped, unix.AT_SYMLINK_NOFOLLOW) != nil || pin(&swapped) != old {
		return Rejected
	}
	if unix.Fsync(v.ParentFD) != nil || unix.Fsync(dir) != nil {
		return Rejected
	}
	return nil
}

func validatePlan(p Plan) ([]validated, error) {
	if p.Profile != Profile || len(p.Images) == 0 || len(p.Images) > 16 {
		return nil, Rejected
	}
	result := make([]validated, 0, len(p.Images))
	refs, configs, chains := map[string]bool{}, map[string]bool{}, map[string]bool{}
	for _, r := range p.Images {
		v, e := validate(r)
		if e != nil || refs[r.Reference] || configs[r.ConfigDigest.String()] || chains[v.ChainID] {
			return nil, Rejected
		}
		refs[r.Reference] = true
		configs[r.ConfigDigest.String()] = true
		chains[v.ChainID] = true
		result = append(result, v)
	}
	return result, nil
}
func checkImage(ctx context.Context, s *stores, v validated) error {
	for _, b := range v.Blobs {
		raw, e := content.ReadBlob(ctx, s.db.ContentStore(), b.descriptor())
		if e != nil || !bytes.Equal(raw, b.Data) || digest.FromBytes(raw) != b.Digest {
			return Rejected
		}
		if b.Digest == v.ConfigDigest {
			info, e := s.db.ContentStore().Info(ctx, b.Digest)
			if e != nil || info.Labels["containerd.io/gc.ref.snapshot.native"] != v.ChainID {
				return Rejected
			}
		}
	}
	for _, name := range []string{v.Reference, v.ConfigDigest.String()} {
		img, e := metadata.NewImageStore(s.db).Get(ctx, name)
		if e != nil || img.Target.Digest != v.Target.Digest || img.Target.Size != v.Target.Size || img.Target.MediaType != v.Target.MediaType || img.Labels["io.cri-containerd.image"] != "managed" {
			return Rejected
		}
		ids, e := img.RootFS(ctx, s.db.ContentStore(), platforms.OnlyStrict(specs.Platform{OS: "linux", Architecture: v.Architecture}))
		if e != nil || identity.ChainID(ids).String() != v.ChainID {
			return Rejected
		}
		if _, e := usage.CalculateImageUsage(ctx, img, s.db.ContentStore(), usage.WithManifestLimit(platforms.OnlyStrict(specs.Platform{OS: "linux", Architecture: v.Architecture}), 1), usage.WithManifestUsage()); e != nil {
			return Rejected
		}
	}
	info, e := s.sn.Stat(ctx, v.ChainID)
	if e != nil || info.Kind != snapshots.KindCommitted || info.Parent != "" {
		return Rejected
	}
	return nil
}

// Execute holds both official stores until Python re-verifies the moved rootfs.
// A missing/bad seed ACK retains its unknown preparation and non-expiring
// cache lease. Completed-cache checks are strictly read-only: no View/lease,
// cleanup, workload/Unknown/Credit release, even on ACK loss.
func Execute(p Plan, planSHA string, checkOnly bool, ack func(Message) error) (Message, error) {
	out := Message{Profile: Profile, Phase: "prepared", PlanSHA256: planSHA}
	vv, e := validatePlan(p)
	if e != nil {
		return out, e
	}
	if checkOnly {
		return inspectCompleted(p, planSHA, vv, ack)
	}
	s, e := openStores(p, true)
	if e != nil {
		return out, e
	}
	defer s.close()
	ctx := namespaces.WithNamespace(context.Background(), Namespace)
	manager := metadata.NewLeaseManager(s.db)
	lease, e := manager.Create(ctx, leases.WithID("gpu-platform-image-"+planSHA))
	if e != nil {
		return out, Rejected
	}
	ctx = leases.WithLease(ctx, lease.ID)
	keys := []string{}
	for i, v := range vv {
		if same(p.RootFD, p.RootPin) != nil || named(p.Root, p.RootPin) != nil {
			return out, Rejected
		}
		key := fmt.Sprintf("gpu-platform-image-%s-%d", planSHA, i)
		keys = append(keys, key)
		mounts, e := s.sn.Prepare(ctx, key, "")
		if e != nil {
			return out, Rejected
		}
		path, e := mountPath(p, mounts, false)
		if e != nil {
			return out, e
		}
		if move(p, v, path) != nil {
			return out, Rejected
		}
		actual := v.RootPin
		if named(path, actual) != nil {
			return out, Rejected
		}
		out.Images = append(out.Images, Moved{v.Reference, path, actual, v.ChainID})
	}
	if ack(out) != nil {
		return out, Rejected
	}
	for i, v := range vv {
		if named(p.Root, p.RootPin) != nil || named(out.Images[i].Root, out.Images[i].Pin) != nil {
			return out, Rejected
		}
		if s.sn.Commit(ctx, v.ChainID, keys[i]) != nil {
			return out, Rejected
		}
		for _, b := range v.Blobs {
			labels := map[string]string{}
			switch b.MediaType {
			case specs.MediaTypeImageConfig, "application/vnd.docker.container.image.v1+json":
				labels["containerd.io/gc.ref.snapshot.native"] = v.ChainID
			case specs.MediaTypeImageManifest, "application/vnd.docker.distribution.manifest.v2+json":
				labels["containerd.io/gc.ref.content.0"] = v.ConfigDigest.String()
			default:
				labels["containerd.io/gc.ref.content.0"] = v.ManifestDigest.String()
			}
			if content.WriteBlob(ctx, s.db.ContentStore(), "gpu-platform-json-"+b.Digest.String(), bytes.NewReader(b.Data), b.descriptor(), content.WithLabels(labels)) != nil {
				return out, Rejected
			}
		}
		for _, name := range []string{v.Reference, v.ConfigDigest.String()} {
			if _, e := metadata.NewImageStore(s.db).Create(ctx, images.Image{Name: name, Target: v.Target, Labels: map[string]string{"io.cri-containerd.image": "managed"}}); e != nil {
				return out, Rejected
			}
		}
		if checkImage(ctx, s, v) != nil {
			return out, Rejected
		}
	}
	if manager.Delete(ctx, lease) != nil {
		return out, Rejected
	}
	if unix.Fsync(p.RootFD) != nil {
		return out, Rejected
	}
	out.Phase = "complete"
	return out, nil
}

func message(reader *bufio.Reader, maximum int, out any) ([]byte, error) {
	raw := []byte{}
	for {
		part, e := reader.ReadSlice('\n')
		if len(raw)+len(part) > maximum {
			return nil, Rejected
		}
		raw = append(raw, part...)
		if e == nil {
			break
		}
		if e != bufio.ErrBufferFull {
			return nil, Rejected
		}
	}
	decoder := json.NewDecoder(bytes.NewReader(raw))
	decoder.DisallowUnknownFields()
	if decoder.Decode(out) != nil {
		return nil, Rejected
	}
	var extra any
	if decoder.Decode(&extra) != io.EOF {
		return nil, Rejected
	}
	return raw, nil
}
func Serve(input io.Reader, output io.Writer, checkOnly bool) error {
	reader := bufio.NewReaderSize(input, 65536)
	var p Plan
	raw, e := message(reader, 64*1024*1024, &p)
	if e != nil {
		return e
	}
	h := sha256.Sum256(raw)
	planSHA := hex.EncodeToString(h[:])
	encoder := json.NewEncoder(output)
	out, e := Execute(p, planSHA, checkOnly, func(m Message) error {
		if encoder.Encode(m) != nil {
			return Rejected
		}
		var ack struct {
			Commit     bool   `json:"commit"`
			PlanSHA256 string `json:"plan_sha256"`
		}
		if _, e := message(reader, 1024, &ack); e != nil || !ack.Commit || ack.PlanSHA256 != planSHA {
			return Rejected
		}
		return nil
	})
	if e != nil {
		return Rejected
	}
	return encoder.Encode(out)
}

func Main(checkOnly bool) (status int) {
	// No original image config/environment or private filesystem error text.
	log.L.Logger.SetOutput(io.Discard)
	status = 1
	defer func() {
		if recover() != nil || status != 0 {
			fmt.Fprintln(os.Stderr, Rejected.Error())
			status = 1
		}
	}()
	if Serve(os.Stdin, os.Stdout, checkOnly) != nil {
		return 1
	}
	return 0
}

// Inventory is a DENY-only check before opening an explicitly selected old
// image store with a new daemon. Never recover/adopt its containers, tasks,
// active snapshots or unresolved leases. Classified, unreferenced read-only
// cache aliases are retained, not adopted. No cleanup, GC or native execution.
type InventoryMessage struct {
	Profile               string `json:"profile"`
	PlanSHA256            string `json:"plan_sha256"`
	CacheOnly             bool   `json:"cache_only"`
	Namespace             string `json:"namespace"`
	Images                int    `json:"images"`
	CommittedSnapshots    int    `json:"committed_snapshots"`
	RetainedReadonlyViews int    `json:"retained_readonly_views"`
	NativeAuthority       bool   `json:"native_authority"`
}

func Inventory(p Plan, planSHA string) (InventoryMessage, error) {
	out := InventoryMessage{Profile: InventoryProfile, PlanSHA256: planSHA, Namespace: Namespace}
	if p.Profile != InventoryProfile || len(p.Images) != 0 || same(p.RootFD, p.RootPin) != nil || named(p.Root, p.RootPin) != nil {
		return out, Rejected
	}
	s, e := inspectStores(p)
	if e != nil {
		return out, Rejected
	}
	defer s.close()
	committed, images, retained, e := imageArtifacts(namespacedContext(), s)
	if e != nil || same(p.RootFD, p.RootPin) != nil || named(p.Root, p.RootPin) != nil {
		return out, Rejected
	}
	out.Images, out.CommittedSnapshots, out.RetainedReadonlyViews = images, committed, retained
	out.CacheOnly = true
	return out, nil
}

func ServeInventory(input io.Reader, output io.Writer) error {
	var p struct {
		Profile string `json:"profile"`
		Root    string `json:"root"`
		RootFD  int    `json:"root_fd"`
		RootPin Pin    `json:"root_pin"`
	}
	raw, e := message(bufio.NewReaderSize(input, 65536), 16384, &p)
	if e != nil {
		return Rejected
	}
	h := sha256.Sum256(raw)
	out, e := Inventory(Plan{Profile: p.Profile, Root: p.Root, RootFD: p.RootFD, RootPin: p.RootPin}, hex.EncodeToString(h[:]))
	if e != nil {
		return Rejected
	}
	return json.NewEncoder(output).Encode(out)
}

func MainInventory() (status int) {
	log.L.Logger.SetOutput(io.Discard)
	status = 1
	defer func() {
		if recover() != nil || status != 0 {
			fmt.Fprintln(os.Stderr, Rejected.Error())
			status = 1
		}
	}()
	if ServeInventory(os.Stdin, os.Stdout) != nil {
		return 1
	}
	return 0
}

// Offline inspection adapter, NEVER a runtime snapshotter. Every mutation is
// rejected; both official Bolt handles are read-only. In particular a cache
// recheck must not create a temporary View/lease just to locate committed data.
type snapshotInspection struct {
	store           *storage.MetaStore
	lastID, lastKey string
}

func (s *snapshotInspection) Stat(ctx context.Context, key string) (out snapshots.Info, err error) {
	err = s.store.WithTransaction(ctx, false, func(c context.Context) error {
		id, info, _, e := storage.GetInfo(c, key)
		if e == nil {
			s.lastID, s.lastKey, out = id, key, info
		}
		return e
	})
	return
}
func (s *snapshotInspection) Usage(ctx context.Context, key string) (out snapshots.Usage, err error) {
	err = s.store.WithTransaction(ctx, false, func(c context.Context) error { _, _, u, e := storage.GetInfo(c, key); out = u; return e })
	return
}
func (s *snapshotInspection) Walk(ctx context.Context, fn snapshots.WalkFunc, filters ...string) error {
	return s.store.WithTransaction(ctx, false, func(c context.Context) error { return storage.WalkInfo(c, fn, filters...) })
}
func (s *snapshotInspection) Close() error { return s.store.Close() }
func (*snapshotInspection) Update(context.Context, snapshots.Info, ...string) (snapshots.Info, error) {
	return snapshots.Info{}, Rejected
}
func (*snapshotInspection) Mounts(context.Context, string) ([]mount.Mount, error) {
	return nil, Rejected
}
func (*snapshotInspection) Prepare(context.Context, string, string, ...snapshots.Opt) ([]mount.Mount, error) {
	return nil, Rejected
}
func (*snapshotInspection) View(context.Context, string, string, ...snapshots.Opt) ([]mount.Mount, error) {
	return nil, Rejected
}
func (*snapshotInspection) Commit(context.Context, string, string, ...snapshots.Opt) error {
	return Rejected
}
func (*snapshotInspection) Remove(context.Context, string) error { return Rejected }

type inspection struct {
	*stores
	reader *snapshotInspection
	root   string
}

var positiveID = regexp.MustCompile(`^[1-9][0-9]*$`)

// A name is only an artifact classification, NEVER custody or authority.
var cacheViewName = regexp.MustCompile(`^k8s[.]io/[1-9][0-9]*/gpu-platform-image-[0-9a-f]{64}-([0-9]|1[0-5])$`)

func namespacedContext() context.Context {
	return namespaces.WithNamespace(context.Background(), Namespace)
}
func quiescent(ctx context.Context, s *stores) error {
	var ns []string
	if e := s.bolt.View(func(tx *bolt.Tx) error { var err error; ns, err = metadata.NewNamespaceStore(tx).List(ctx); return err }); e != nil || len(ns) != 1 || ns[0] != Namespace {
		return Rejected
	}
	if c, e := metadata.NewContainerStore(s.db).List(ctx); e != nil || len(c) != 0 {
		return Rejected
	}
	if c, e := metadata.NewSandboxStore(s.db).List(ctx); e != nil || len(c) != 0 {
		return Rejected
	}
	if c, e := metadata.NewLeaseManager(s.db).List(ctx); e != nil || len(c) != 0 {
		return Rejected
	}
	return nil
}

func imageArtifacts(ctx context.Context, s *inspection) (int, int, int, error) {
	if quiescent(ctx, s.stores) != nil {
		return 0, 0, 0, Rejected
	}
	committed := map[string]bool{}
	if e := s.sn.Walk(ctx, func(c context.Context, i snapshots.Info) error {
		if i.Kind != snapshots.KindCommitted || i.Parent != "" || !hashPattern.MatchString(i.Name) {
			return Rejected
		}
		_, key, e := s.committed(c, i.Name)
		if e != nil || committed[key] {
			return Rejected
		}
		committed[key] = true
		return nil
	}); e != nil || len(committed) == 0 || len(committed) > 16 {
		return 0, 0, 0, Rejected
	}
	views, e := s.backendArtifacts(ctx, committed)
	if e != nil {
		return 0, 0, 0, Rejected
	}
	images, e := metadata.NewImageStore(s.db).List(ctx)
	if e != nil || len(images) != 2*len(committed) {
		return 0, 0, 0, Rejected
	}
	for _, i := range images {
		if i.Labels["io.cri-containerd.image"] != "managed" {
			return 0, 0, 0, Rejected
		}
	}
	if statuses, e := s.db.ContentStore().ListStatuses(ctx); e != nil || len(statuses) != 0 {
		return 0, 0, 0, Rejected
	}
	// Logical metadata alone cannot exclude an interrupted backend ingest.
	if _, e := (&contentInspection{root: filepath.Join(s.root, "io.containerd.content.v1.content")}).ListStatuses(ctx); e != nil {
		return 0, 0, 0, Rejected
	}
	return len(committed), len(images), views, nil
}

func inspectStores(p Plan) (*inspection, error) {
	if same(p.RootFD, p.RootPin) != nil || named(p.Root, p.RootPin) != nil || p.RootPin.Owner != uint32(os.Geteuid()) || p.RootPin.Mode != unix.S_IFDIR|0700 {
		return nil, Rejected
	}
	if unix.Flock(p.RootFD, unix.LOCK_EX|unix.LOCK_NB) != nil {
		return nil, Rejected
	}
	names, e := os.ReadDir(p.Root)
	if e != nil || len(names) != 3 {
		return nil, Rejected
	}
	want := map[string]bool{"io.containerd.content.v1.content": true, "io.containerd.snapshotter.v1.native": true, "io.containerd.metadata.v1.bolt": true}
	for _, n := range names {
		if !want[n.Name()] {
			return nil, Rejected
		}
	}
	for n := range want {
		fd, e := unix.Openat(p.RootFD, n, unix.O_RDONLY|unix.O_DIRECTORY|unix.O_NOFOLLOW|unix.O_CLOEXEC, 0)
		if e != nil {
			return nil, Rejected
		}
		q, e := fdPin(fd)
		unix.Close(fd)
		if e != nil || q.Owner != p.RootPin.Owner || q.Mode&0077 != 0 {
			return nil, Rejected
		}
	}
	for _, path := range []string{"io.containerd.snapshotter.v1.native/snapshots", "io.containerd.snapshotter.v1.native/metadata.db", "io.containerd.metadata.v1.bolt/meta.db"} {
		fd, e := unix.Openat(p.RootFD, path, unix.O_RDONLY|unix.O_NOFOLLOW|unix.O_CLOEXEC, 0)
		if e != nil {
			return nil, Rejected
		}
		var q unix.Stat_t
		e = unix.Fstat(fd, &q)
		unix.Close(fd)
		if e != nil || q.Uid != p.RootPin.Owner || q.Mode&0077 != 0 {
			return nil, Rejected
		}
		if path == "io.containerd.snapshotter.v1.native/snapshots" {
			if q.Mode != unix.S_IFDIR|0700 {
				return nil, Rejected
			}
		} else if q.Mode&unix.S_IFMT != unix.S_IFREG || q.Nlink != 1 {
			return nil, Rejected
		}
	}
	cs := &contentInspection{root: filepath.Join(p.Root, "io.containerd.content.v1.content")}
	b, e := bolt.Open(filepath.Join(p.Root, "io.containerd.metadata.v1.bolt/meta.db"), 0600, &bolt.Options{ReadOnly: true, Timeout: time.Millisecond})
	if e != nil {
		return nil, Rejected
	}
	ms, e := storage.NewMetaStore(filepath.Join(p.Root, "io.containerd.snapshotter.v1.native/metadata.db"), func(o *bolt.Options) error { o.ReadOnly = true; o.Timeout = time.Millisecond; return nil })
	if e != nil {
		b.Close()
		return nil, Rejected
	}
	r := &snapshotInspection{store: ms}
	db := metadata.NewDB(b, cs, map[string]snapshots.Snapshotter{"native": r})
	return &inspection{stores: &stores{db: db, bolt: b, native: r, sn: db.Snapshotter("native")}, reader: r, root: p.Root}, nil
}

// The official metadata wrapper resolves its own backing key and calls the
// read-only Stat adapter. GetInfo supplies the original native ID; no alias
// scan, caller-selected backend key, temporary View, adoption or path rebase.
func (s *inspection) committed(ctx context.Context, chain string) (string, string, error) {
	s.reader.lastID, s.reader.lastKey = "", ""
	i, e := s.sn.Stat(ctx, chain)
	if e != nil || i.Kind != snapshots.KindCommitted || i.Parent != "" || !positiveID.MatchString(s.reader.lastID) || s.reader.lastKey == "" {
		return "", "", Rejected
	}
	return filepath.Join(s.root, "io.containerd.snapshotter.v1.native/snapshots", s.reader.lastID), s.reader.lastKey, nil
}

// Retain ONLY bounded, unreferenced, canonical read-only cache aliases whose
// parent is one of the original committed image backends and which have NO
// own rootfs directory. No View is adopted/removed, even if its producer ACK
// is unavailable. These facts never attest native cleanup or GPU return.
func (s *inspection) backendArtifacts(ctx context.Context, committed map[string]bool) (int, error) {
	actual := map[string]bool{}
	views := 0
	e := s.reader.Walk(ctx, func(c context.Context, i snapshots.Info) error {
		switch i.Kind {
		case snapshots.KindCommitted:
			if i.Parent != "" || !committed[i.Name] {
				return Rejected
			}
			actual[i.Name] = true
		case snapshots.KindView:
			if !cacheViewName.MatchString(i.Name) || !committed[i.Parent] {
				return Rejected
			}
			if _, e := s.reader.Stat(c, i.Name); e != nil || !positiveID.MatchString(s.reader.lastID) {
				return Rejected
			}
			path := filepath.Join(s.root, "io.containerd.snapshotter.v1.native/snapshots", s.reader.lastID)
			if _, e := os.Lstat(path); !os.IsNotExist(e) {
				return Rejected
			}
			views++
			if views > 256 {
				return Rejected
			}
		default:
			return Rejected
		}
		return nil
	})
	if e != nil || len(actual) != len(committed) {
		return 0, Rejected
	}
	return views, nil
}

func inspectCompleted(p Plan, planSHA string, vv []validated, ack func(Message) error) (Message, error) {
	out := Message{Profile: Profile, Phase: "prepared", PlanSHA256: planSHA}
	s, e := inspectStores(p)
	if e != nil {
		return out, e
	}
	defer s.close()
	ctx := namespacedContext()
	if _, _, _, e := imageArtifacts(ctx, s); e != nil {
		return out, Rejected
	}
	for _, v := range vv {
		if checkImage(ctx, s.stores, v) != nil {
			return out, Rejected
		}
		path, _, e := s.committed(ctx, v.ChainID)
		if e != nil {
			return out, e
		}
		actual := v.RootPin
		fd, e := unix.Open(path, unix.O_RDONLY|unix.O_DIRECTORY|unix.O_NOFOLLOW|unix.O_CLOEXEC, 0)
		if e != nil {
			return out, Rejected
		}
		q, e := fdPin(fd)
		unix.Close(fd)
		if e != nil {
			return out, Rejected
		}
		if actual.Inode == 0 {
			actual = q
		}
		if q != actual || q.Device != p.RootPin.Device || q.Owner != p.RootPin.Owner || q.Mode != unix.S_IFDIR|0755 || named(path, actual) != nil {
			return out, Rejected
		}
		out.Images = append(out.Images, Moved{v.Reference, path, actual, v.ChainID})
	}
	if same(p.RootFD, p.RootPin) != nil || named(p.Root, p.RootPin) != nil || ack(out) != nil {
		return out, Rejected
	}
	for _, r := range out.Images {
		if named(r.Root, r.Pin) != nil {
			return out, Rejected
		}
	}
	if quiescent(ctx, s.stores) != nil || same(p.RootFD, p.RootPin) != nil || named(p.Root, p.RootPin) != nil {
		return out, Rejected
	}
	out.Phase = "complete"
	return out, nil
}

// local.NewStore probes fs-verity by creating/removing files. Offline GET-only
// inspection must not call that constructor, even with read-only Bolt handles.
// Use the official local.OpenReader on an original O_RDONLY/no-follow FD.
// This adapter is not a new content writer/store or an execution authority.
type contentInspection struct{ root string }

func (s *contentInspection) directory(name string) (int, error) {
	fd, e := unix.Open(s.root, unix.O_RDONLY|unix.O_DIRECTORY|unix.O_NOFOLLOW|unix.O_CLOEXEC, 0)
	if e != nil {
		return -1, Rejected
	}
	if name == "" {
		return fd, nil
	}
	for _, part := range []string{"blobs", "sha256"} {
		n, e := unix.Openat(fd, part, unix.O_RDONLY|unix.O_DIRECTORY|unix.O_NOFOLLOW|unix.O_CLOEXEC, 0)
		unix.Close(fd)
		if e != nil {
			return -1, Rejected
		}
		fd = n
	}
	return fd, nil
}
func (s *contentInspection) ReaderAt(_ context.Context, d specs.Descriptor) (content.ReaderAt, error) {
	if !hashPattern.MatchString(d.Digest.String()) {
		return nil, Rejected
	}
	parent, e := s.directory("blob")
	if e != nil {
		return nil, e
	}
	defer unix.Close(parent)
	fd, e := unix.Openat(parent, d.Digest.Encoded(), unix.O_RDONLY|unix.O_NOFOLLOW|unix.O_CLOEXEC, 0)
	if e != nil {
		return nil, Rejected
	}
	defer unix.Close(fd)
	var q unix.Stat_t
	if unix.Fstat(fd, &q) != nil || q.Mode&unix.S_IFMT != unix.S_IFREG || q.Uid != uint32(os.Geteuid()) || q.Nlink != 1 {
		return nil, Rejected
	}
	return local.OpenReader("/proc/self/fd/" + strconv.Itoa(fd))
}
func (s *contentInspection) Info(ctx context.Context, d digest.Digest) (content.Info, error) {
	r, e := s.ReaderAt(ctx, specs.Descriptor{Digest: d})
	if e != nil {
		return content.Info{}, e
	}
	defer r.Close()
	return content.Info{Digest: d, Size: r.Size()}, nil
}
func (s *contentInspection) ListStatuses(context.Context, ...string) ([]content.Status, error) {
	parent, e := s.directory("")
	if e != nil {
		return nil, e
	}
	defer unix.Close(parent)
	fd, e := unix.Openat(parent, "ingest", unix.O_RDONLY|unix.O_DIRECTORY|unix.O_NOFOLLOW|unix.O_CLOEXEC, 0)
	if os.IsNotExist(e) {
		return nil, nil
	}
	if e != nil {
		return nil, Rejected
	}
	f := os.NewFile(uintptr(fd), filepath.Join(s.root, "ingest"))
	defer f.Close()
	rows, e := f.ReadDir(1)
	if len(rows) != 0 || (e != nil && e != io.EOF) {
		return nil, Rejected
	}
	return nil, nil
}
func (*contentInspection) Status(context.Context, string) (content.Status, error) {
	return content.Status{}, Rejected
}
func (*contentInspection) Update(context.Context, content.Info, ...string) (content.Info, error) {
	return content.Info{}, Rejected
}
func (*contentInspection) Walk(context.Context, content.WalkFunc, ...string) error { return Rejected }
func (*contentInspection) Delete(context.Context, digest.Digest) error             { return Rejected }
func (*contentInspection) Abort(context.Context, string) error                     { return Rejected }
func (*contentInspection) Writer(context.Context, ...content.WriterOpt) (content.Writer, error) {
	return nil, Rejected
}
