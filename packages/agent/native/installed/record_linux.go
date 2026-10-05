// Package installed connects only creator-installed launch endpoints. Records
// are routing/transport custody, NOT allocation, fence or release authority.
package installed

import (
	"bytes"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"io"
	"os"
	"path/filepath"
	"regexp"

	"golang.org/x/sys/unix"
)

const Root = "/var/lib/gpu-platform/runtime-custody/native-launch"
const Profile = "gpu-platform-runtime-cri-launch-client/v1"

var rejected = errors.New("RuntimeInstalledLaunchRejected")
var cidPattern = regexp.MustCompile(`^[0-9a-f]{64}$`)
var namespacePattern = regexp.MustCompile(`^[a-zA-Z0-9][a-zA-Z0-9_.-]{0,127}$`)

type Pin struct {
	Device uint64 `json:"device"`
	Inode  uint64 `json:"inode"`
	Owner  uint32 `json:"owner"`
	Group  uint32 `json:"group"`
	Mode   uint32 `json:"mode"`
}

type SocketPin struct {
	Pin
	ChangedNS int64 `json:"changed_ns"` // detect inode reuse after unlink/rebind
}

// Record is installed BEFORE incoming Task.Create, by the same original
// creator. No approved request, bearer credential or positive policy lives here.
type Record struct {
	Profile              string    `json:"profile"`
	Namespace            string    `json:"namespace"`
	ContainerID          string    `json:"container_id"`
	Bundle               string    `json:"bundle"`
	Endpoint             string    `json:"endpoint"`
	Parent               Pin       `json:"parent"`
	Socket               SocketPin `json:"socket"`
	PeerPID              int       `json:"peer_pid"`
	PeerStartTicks       uint64    `json:"peer_start_ticks"`
	PeerBootID           string    `json:"peer_boot_id"`
	PeerExecutableSHA256 string    `json:"peer_executable_sha256"`
	PeerNamespaces       [3]Pin    `json:"peer_namespaces"` // mnt, pid, user
}

type stamp struct {
	Pin
	Links             uint64
	Size              int64
	Modified, Changed unix.Timespec
}

func pin(s *unix.Stat_t) Pin        { return Pin{s.Dev, s.Ino, s.Uid, s.Gid, s.Mode} }
func identity(s *unix.Stat_t) stamp { return stamp{pin(s), uint64(s.Nlink), s.Size, s.Mtim, s.Ctim} }
func absolute(path string) bool {
	return path != "/" && filepath.IsAbs(path) && filepath.Clean(path) == path && !bytes.ContainsRune([]byte(path), 0)
}

// Open EVERY path component without symlinks. Only conventional sticky /tmp
// is allowed as a writable ancestor for isolated LOCAL fixtures.
func openPath(path string, directory bool) (int, []Pin, error) {
	if !absolute(path) {
		return -1, nil, rejected
	}
	fd, err := unix.Open("/", unix.O_RDONLY|unix.O_DIRECTORY|unix.O_CLOEXEC, 0)
	if err != nil {
		return -1, nil, rejected
	}
	parts := bytes.Split([]byte(path[1:]), []byte("/"))
	pins := make([]Pin, 0, len(parts))
	for index, part := range parts {
		flags := unix.O_RDONLY | unix.O_NOFOLLOW | unix.O_CLOEXEC | unix.O_NONBLOCK
		if index < len(parts)-1 || directory {
			flags |= unix.O_DIRECTORY
		}
		next, e := unix.Openat(fd, string(part), flags, 0)
		unix.Close(fd)
		if e != nil {
			return -1, nil, rejected
		}
		fd = next
		var s unix.Stat_t
		if unix.Fstat(fd, &s) != nil {
			unix.Close(fd)
			return -1, nil, rejected
		}
		if index < len(parts)-1 || directory {
			tmp := index == 0 && string(part) == "tmp" && s.Mode&07777 == 01777
			if !tmp && ((s.Uid != 0 && int(s.Uid) != os.Geteuid()) || s.Mode&0022 != 0) {
				unix.Close(fd)
				return -1, nil, rejected
			}
		}
		pins = append(pins, pin(&s))
	}
	return fd, pins, nil
}

func noNull(v interface{}) bool {
	switch value := v.(type) {
	case nil:
		return false
	case map[string]interface{}:
		for _, child := range value {
			if !noNull(child) {
				return false
			}
		}
	case []interface{}:
		for _, child := range value {
			if !noNull(child) {
				return false
			}
		}
	}
	return true
}

func decode(raw []byte, record *Record) error {
	var object map[string]interface{}
	d := json.NewDecoder(bytes.NewReader(raw))
	d.UseNumber()
	if d.Decode(&object) != nil || len(object) != 12 || !noNull(object) {
		return rejected
	}
	completePin := func(v interface{}) bool {
		p, ok := v.(map[string]interface{})
		return ok && len(p) == 5 && p["device"] != nil && p["inode"] != nil && p["owner"] != nil && p["group"] != nil && p["mode"] != nil
	}
	namespaces, ok := object["peer_namespaces"].([]interface{})
	socket, socketOK := object["socket"].(map[string]interface{})
	if socketOK {
		socketCopy := make(map[string]interface{})
		for k, v := range socket {
			if k != "changed_ns" {
				socketCopy[k] = v
			}
		}
		socketOK = len(socket) == 6 && socket["changed_ns"] != nil && completePin(socketCopy)
	}
	if !ok || len(namespaces) != 3 || !completePin(object["parent"]) || !socketOK {
		return rejected
	}
	for _, ns := range namespaces {
		if !completePin(ns) {
			return rejected
		}
	}
	canonical, err := json.Marshal(object)
	if err != nil || !bytes.Equal(raw, canonical) {
		return rejected
	} // duplicates, trailing data, whitespace
	d = json.NewDecoder(bytes.NewReader(raw))
	d.DisallowUnknownFields()
	if d.Decode(record) != nil {
		return rejected
	}
	return nil
}

type retainedRecord struct {
	Record
	path  string
	stamp stamp
	pins  []Pin
	hash  [32]byte
}

func readRecord(path string) ([]byte, stamp, []Pin, error) {
	fd, pins, err := openPath(path, false)
	if err != nil {
		return nil, stamp{}, nil, rejected
	}
	f := os.NewFile(uintptr(fd), "installed-launch")
	defer f.Close()
	var before, after unix.Stat_t
	if unix.Fstat(fd, &before) != nil || before.Mode != unix.S_IFREG|0600 || int(before.Uid) != os.Geteuid() || before.Nlink != 1 || before.Size <= 0 || before.Size > 65536 {
		return nil, stamp{}, nil, rejected
	}
	raw, err := io.ReadAll(io.LimitReader(f, 65537))
	if err != nil || int64(len(raw)) != before.Size || unix.Fstat(fd, &after) != nil || identity(&before) != identity(&after) {
		return nil, stamp{}, nil, rejected
	}
	// Root and namespace leaf directories are private installer custody.
	if len(pins) < 3 {
		return nil, stamp{}, nil, rejected
	}
	for _, p := range pins[len(pins)-3 : len(pins)-1] {
		if int(p.Owner) != os.Geteuid() || p.Mode&07777 != 0700 {
			return nil, stamp{}, nil, rejected
		}
	}
	return raw, identity(&before), pins, nil
}

func load(root, namespace, id string) (*retainedRecord, error) {
	if !absolute(root) || !namespacePattern.MatchString(namespace) || !cidPattern.MatchString(id) {
		return nil, rejected
	}
	path := filepath.Join(root, namespace, id+".json")
	raw, s, pins, err := readRecord(path)
	if err != nil {
		return nil, rejected
	}
	var r Record
	if decode(raw, &r) != nil || r.Profile != Profile || r.Namespace != namespace || r.ContainerID != id || !absolute(r.Bundle) || filepath.Base(r.Bundle) != id || !absolute(r.Endpoint) || len(r.Endpoint) > 107 || r.PeerPID <= 0 || r.PeerStartTicks == 0 || len(r.PeerBootID) != 36 || !cidPattern.MatchString(r.PeerExecutableSHA256) || r.Parent.Mode != unix.S_IFDIR|0700 || r.Socket.Mode != unix.S_IFSOCK|0600 || int(r.Parent.Owner) != os.Geteuid() || int(r.Socket.Owner) != os.Geteuid() {
		return nil, rejected
	}
	for _, p := range r.PeerNamespaces {
		if p.Inode == 0 {
			return nil, rejected
		}
	}
	return &retainedRecord{r, path, s, pins, sha256.Sum256(raw)}, nil
}

func (r *retainedRecord) current() error {
	raw, s, pins, err := readRecord(r.path)
	if err != nil || s != r.stamp || sha256.Sum256(raw) != r.hash || len(pins) != len(r.pins) {
		return rejected
	}
	for i := range pins {
		if pins[i] != r.pins[i] {
			return rejected
		}
	}
	fd, _, err := openPath(filepath.Dir(r.Endpoint), true)
	if err != nil {
		return rejected
	}
	defer unix.Close(fd)
	var parent, socket unix.Stat_t
	if unix.Fstat(fd, &parent) != nil || pin(&parent) != r.Parent || unix.Fstatat(fd, filepath.Base(r.Endpoint), &socket, unix.AT_SYMLINK_NOFOLLOW) != nil || (SocketPin{pin(&socket), socket.Ctim.Nano()}) != r.Socket {
		return rejected
	}
	return nil
}

func digest(data []byte) string { hash := sha256.Sum256(data); return hex.EncodeToString(hash[:]) }
