package main

import (
	"encoding/json"
	"errors"
	"os"
)

// Run in a diagnostic Pod with one GPU allocated through its current plugin.
// Discovery uses the driver's own NVML path without registering a kubelet
// plugin, opening a checkpoint or contacting the API server.
func discoverFullGPU() error {
	lib, err := newDeviceLib("/", "/")
	if err != nil {
		return err
	}
	devices, err := lib.GetPerGpuAllocatableDevices()
	if err != nil {
		return err
	}
	all := devices.GetAllDevices()
	if len(all) == 1 {
		for _, device := range all {
			if gpu := device.Gpu; gpu != nil {
				return json.NewEncoder(os.Stdout).Encode(gpu.GetDevice())
			}
		}
	}
	return errors.New("expected one discoverable full GPU")
}
