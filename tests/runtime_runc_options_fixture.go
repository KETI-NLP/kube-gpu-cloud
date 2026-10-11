// Offline generated-upstream reference only. No RPC/daemon/native effect.
package main

import (
	"encoding/base64"
	"encoding/json"
	"os"

	"github.com/containerd/containerd/api/types/runc/options"
	"google.golang.org/protobuf/proto"
	"gpu-platform-runtime-native/crihook"
)

func main() {
	var rows []struct {
		Raw, Binary, Root     string
		NoPivot, NoNewKeyring bool
	}
	if json.NewDecoder(os.Stdin).Decode(&rows) != nil {
		panic("reference input rejected")
	}
	for _, row := range rows {
		raw, err := base64.StdEncoding.Strict().DecodeString(row.Raw)
		if err != nil {
			panic("reference base64 rejected")
		}
		actual := new(options.Options)
		if proto.Unmarshal(raw, actual) != nil {
			panic("reference wire rejected")
		}
		expected := &options.Options{BinaryName: row.Binary, Root: row.Root, NoPivotRoot: row.NoPivot, NoNewKeyring: row.NoNewKeyring}
		encoded, err := (proto.MarshalOptions{Deterministic: true}).Marshal(expected)
		if err != nil || !proto.Equal(actual, expected) || string(encoded) != string(raw) {
			panic("reference mismatch")
		}
		for _, role := range []string{crihook.CPUSandbox, crihook.GPUApplication} {
			if crihook.ValidateOriginalPolicy(crihook.OriginalCreatePolicy{Role: role, Options: actual}) != nil {
				panic("existing policy rejected")
			}
		}
	}
	if json.NewEncoder(os.Stdout).Encode(map[string]interface{}{"verified": len(rows), "native_effects": 0}) != nil {
		panic("reference output rejected")
	}
}
