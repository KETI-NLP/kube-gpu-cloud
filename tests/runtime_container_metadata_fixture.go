// TEST reference of Kubernetes v1.35.5 HashContainer; no kubelet/RPC/GPU authority.
package main

import (
	"encoding/json"
	"fmt"
	"hash/fnv"
	"os"

	"github.com/davecgh/go-spew/spew"
)

type row struct{ Name, Image, Hash string }

func main() {
	var rows []row
	if err := json.NewDecoder(os.Stdin).Decode(&rows); err != nil {
		panic(err)
	}
	dump := spew.ConfigState{Indent: " ", SortKeys: true, DisableMethods: true, SpewKeys: true, DisablePointerAddresses: true, DisableCapacities: true}
	for _, r := range rows {
		b, err := json.Marshal(map[string]string{"name": r.Name, "image": r.Image})
		if err != nil {
			panic(err)
		}
		h := fnv.New32a()
		fmt.Fprintf(h, "%v", dump.Sprintf("%#v", b))
		if fmt.Sprintf("%x", h.Sum32()) != r.Hash {
			panic("TEST independent hash mismatch")
		}
	}
	if err := json.NewEncoder(os.Stdout).Encode(map[string]int{"verified": len(rows), "native_effects": 0}); err != nil {
		panic(err)
	}
}
