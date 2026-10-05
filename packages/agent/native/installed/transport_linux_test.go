package installed

import (
	"context"
	"encoding/json"
	"os"
	"testing"
)

func TestPinnedMetadataConnectionUsesOriginalRecordAndClosesOwnedHandles(t *testing.T) {
	for _, bad := range []string{"valid", "record-replaced", "canceled", "closed"} {
		t.Run(bad, func(t *testing.T) {
			f := setup(t)
			before, _ := os.ReadFile(f.path)
			conn, err := OpenPinned(context.Background(), f.root, "k8s.io", testID)
			if err != nil || conn.Bundle() != f.r.Bundle {
				t.Fatal("original pinned connection", err)
			}
			defer conn.Close()
			server, err := f.listener.AcceptUnix()
			if err != nil {
				t.Fatal(err)
			}
			defer server.Close()
			ctx := context.Background()
			if bad == "record-replaced" {
				os.WriteFile(f.path, before, 0600)
			}
			if bad == "canceled" {
				var cancel context.CancelFunc
				ctx, cancel = context.WithCancel(ctx)
				cancel()
			}
			if bad == "closed" {
				conn.Close()
			}
			done := make(chan struct{})
			if bad == "valid" {
				go func() {
					defer close(done)
					buffer := make([]byte, 1024)
					n, _ := server.Read(buffer)
					var q map[string]interface{}
					json.Unmarshal(buffer[:n], &q)
					if q["operation"] != "current" {
						t.Error("wrong query")
					}
					server.Write([]byte(`{"state":"current"}`))
				}()
			}
			reply, err := conn.Exchange(ctx, map[string]interface{}{"operation": "current"}, 1024)
			if (err == nil) != (bad == "valid") {
				t.Fatal("invalid transport accepted")
			}
			if bad == "valid" {
				<-done
				if reply["state"] != "current" {
					t.Fatal("reply")
				}
			}
			conn.Close()
			conn.Close()
			if bad != "record-replaced" {
				after, _ := os.ReadFile(f.path)
				if string(after) != string(before) {
					t.Fatal("original record changed")
				}
			}
		})
	}
}
