// Development-only reference: use upstream types, marshaling and checksum unchanged.
package main

import (
	"bufio"
	"encoding/json"
	"fmt"
	"k8s.io/apimachinery/pkg/util/dump"
	"k8s.io/kubernetes/pkg/kubelet/cm/devicemanager/checkpoint"
	"os"
)

func main() {
	scanner := bufio.NewScanner(os.Stdin)
	scanner.Buffer(make([]byte, 4096), 1048576)
	for scanner.Scan() {
		cp := checkpoint.New(nil, nil)
		if err := cp.UnmarshalCheckpoint(scanner.Bytes()); err != nil {
			panic(err)
		}
		valid := cp.VerifyChecksum() == nil
		encoded, err := cp.MarshalCheckpoint()
		if err != nil {
			panic(err)
		}
		result := struct {
			Checkpoint         json.RawMessage `json:"checkpoint"`
			HashInput          string          `json:"hash_input"`
			InputChecksumValid bool            `json:"input_checksum_valid"`
		}{encoded, dump.ForHash(cp.(*checkpoint.Data).Data), valid}
		output, err := json.Marshal(result)
		if err != nil {
			panic(err)
		}
		fmt.Println(string(output))
	}
	if err := scanner.Err(); err != nil {
		panic(err)
	}
}
