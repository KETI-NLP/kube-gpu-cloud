package ociproducer

import (
	"encoding/json"
	"reflect"
	"regexp"
	"strconv"
	"strings"

	"github.com/opencontainers/runtime-spec/specs-go"
)

const originalUserProfile = "gpu-platform-original-sandbox-user/v1"
const maxOriginalUserID = 2147483647

var originalNumericPair = regexp.MustCompile(`^(0|[1-9][0-9]{0,9}):(0|[1-9][0-9]{0,9})$`)

// Read only ORIGINAL SandboxStore.Config.Linux.SecurityContext. No OCI/task
// annotation, passwd/group lookup, host UID switch or authority inference.
func originalUserIdentity(imageUser string, raw json.RawMessage) (map[string]interface{}, *specs.User, error) {
	var security struct {
		RunAsUser *struct {
			Value int64 `json:"value"`
		} `json:"run_as_user"`
		RunAsGroup *struct {
			Value int64 `json:"value"`
		} `json:"run_as_group"`
		SupplementalGroups []int64 `json:"supplemental_groups"`
	}
	if len(imageUser) > 256 || strings.ContainsRune(imageUser, 0) || (len(raw) > 0 && json.Unmarshal(raw, &security) != nil) || len(security.SupplementalGroups) > 32 || (security.RunAsUser == nil) != (security.RunAsGroup == nil) {
		return nil, nil, rejected
	}
	valid := func(id int64) bool { return id >= 0 && id <= maxOriginalUserID }
	var uid, gid int64
	var runAsUser, runAsGroup interface{}
	if security.RunAsUser != nil {
		uid, gid = security.RunAsUser.Value, security.RunAsGroup.Value
		runAsUser, runAsGroup = uid, gid
	} else if imageUser != "" && imageUser != "0" && imageUser != "0:0" {
		parts := originalNumericPair.FindStringSubmatch(imageUser)
		if len(parts) != 3 {
			return nil, nil, rejected
		}
		var err error
		uid, err = strconv.ParseInt(parts[1], 10, 64)
		if err != nil {
			return nil, nil, rejected
		}
		gid, err = strconv.ParseInt(parts[2], 10, 64)
		if err != nil {
			return nil, nil, rejected
		}
	}
	if !valid(uid) || !valid(gid) {
		return nil, nil, rejected
	}
	groups := make([]int64, 0, len(security.SupplementalGroups))
	additional := []uint32{uint32(gid)}
	seen := map[int64]bool{}
	for _, group := range security.SupplementalGroups {
		if !valid(group) || seen[group] {
			return nil, nil, rejected
		}
		seen[group] = true
		groups = append(groups, group)
		if group != gid {
			additional = append(additional, uint32(group))
		}
	}
	if security.RunAsUser == nil && len(groups) == 0 && (imageUser == "" || imageUser == "0" || imageUser == "0:0") {
		return nil, nil, nil // Preserve legacy UID0 wire/Spec bytes exactly.
	}
	frame := map[string]interface{}{"profile": originalUserProfile, "image_user": imageUser, "run_as_user": runAsUser, "run_as_group": runAsGroup, "supplemental_groups": groups}
	return frame, &specs.User{UID: uint32(uid), GID: uint32(gid), AdditionalGids: additional}, nil
}

func matchOriginalUser(raw []byte, expected *specs.User) error {
	if expected == nil {
		return nil
	}
	var spec specs.Spec
	if json.Unmarshal(raw, &spec) != nil || spec.Process == nil || !reflect.DeepEqual(spec.Process.User, *expected) {
		return rejected
	}
	return nil
}
