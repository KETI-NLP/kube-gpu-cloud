package daemonport

import (
	"context"
	"strings"
	"sync"
	"testing"

	"gpu-platform-runtime-native/crihook"
)

func TestOriginalRoleSelectedFromBothStoresNotCreateParent(t *testing.T) {
	for _, role := range []string{crihook.GPUApplication, crihook.CPUSandbox} {
		t.Run(role, func(t *testing.T) {
			var cs *containerStoreFixture
			var ss *sandboxStoreFixture
			parent := strings.Repeat("b", 64)
			if role == crihook.CPUSandbox {
				_, cs, ss = sandboxContextFixture(t)
				parent = ""
			} else {
				_, cs, ss = memberContextFixture(t)
			}
			ctx, err := WithOriginalMember(context.Background(), cs, ss, scope(), parent)
			if err != nil {
				t.Fatal(err)
			}
			r, err := readOriginalMember(ctx)
			if err != nil || r.role != role || r.id != scope().ID {
				t.Fatal("original role lost")
			}
			if role == crihook.CPUSandbox && (len(r.record) != 9 || r.record["sandbox_id"] != nil || r.record["container_name"] != nil || r.record["allocation_id"] != nil) {
				t.Fatal("GPU identity injected into pause")
			}
			if _, err := WithOriginalMember(context.Background(), cs, ss, scope(), "not-original"); err != Rejected {
				t.Fatal("parent adoption")
			}
			if _, err := WithOriginalMember(ctx, cs, ss, scope(), parent); err != Rejected {
				t.Fatal("nested re-enrollment")
			}
		})
	}
}

func TestOriginalRoleNeverFallsBackAfterInvalidOrAmbiguousStore(t *testing.T) {
	for _, bad := range []string{"parent", "kind", "runtime", "cid", "namespace", "both-contexts", "changed-after-route"} {
		t.Run(bad, func(t *testing.T) {
			original, cs, ss := sandboxContextFixture(t)
			ref := scope()
			parent := ""
			switch bad {
			case "parent":
				parent = strings.Repeat("b", 64)
			case "kind":
				cs.value.Labels["io.cri-containerd.kind"] = "incoming-pause"
			case "runtime":
				cs.value.Runtime.Name = "io.containerd.runc.v2"
			case "cid":
				cs.value.ID = strings.Repeat("b", 64)
			case "namespace":
				ref.Namespace = "other"
			case "both-contexts":
				app, _, _ := memberContextFixture(t)
				ctx := context.WithValue(original, originalContainerKey{}, app.Value(originalContainerKey{}))
				if _, err := readOriginalMember(ctx); err != Rejected {
					t.Fatal("ambiguous role")
				}
				return
			case "changed-after-route":
				ctx, err := WithOriginalMember(context.Background(), cs, ss, ref, "")
				if err != nil {
					t.Fatal(err)
				}
				cs.value.Image = "replaced"
				if _, err := readOriginalMember(ctx); err != Rejected {
					t.Fatal("changed original accepted")
				}
				return
			}
			if _, err := WithOriginalMember(context.Background(), cs, ss, ref, parent); err != Rejected {
				t.Fatal("invalid role accepted")
			}
		})
	}
}

func TestPauseOriginalPendingPublicationRaceAndRolePin(t *testing.T) {
	ctx, _, _ := sandboxContextFixture(t)
	f := fresh()
	f.policy.Role = crihook.CPUSandbox
	p, err := Begin(ctx, f, scope())
	if err != nil {
		t.Fatal(err)
	}
	var wg sync.WaitGroup
	var mutex sync.Mutex
	successes := 0
	for i := 0; i < 32; i++ {
		wg.Add(1)
		go func() {
			defer wg.Done()
			if p.Prepare(ctx, "/run/original/"+scope().ID, finalized(f)) == nil {
				mutex.Lock()
				successes++
				mutex.Unlock()
			}
		}()
	}
	wg.Wait()
	if successes != 1 || f.publishes != 1 || f.compiled.Role() != crihook.CPUSandbox {
		t.Fatal("pause repeated or GPU role")
	}
	if p.Finish(ctx, nil) != nil {
		t.Fatal("finish")
	}
	f = fresh()
	if _, err := Begin(ctx, f, scope()); err != Rejected || f.finishes != 1 || f.publishes != 0 {
		t.Fatal("GPU source used for pause")
	}
}

func TestPauseLocalTransportKeepsOriginalRoleAndWholeCreateWire(t *testing.T) {
	for _, bad := range []string{"success", "GPU-reply", "changed-during-begin", "cross-role-create", "changed-during-current", "publish-loss"} {
		t.Run(bad, func(t *testing.T) {
			ctx, cs, _ := sandboxContextFixture(t)
			f := &connectionFixture{options: fresh().policy.Options, role: crihook.CPUSandbox}
			s := &localSession{connection: f, scope: scope(), originalContext: ctx}
			if bad == "GPU-reply" {
				f.role = crihook.GPUApplication
			}
			if bad == "changed-during-begin" {
				f.hook = func() { cs.value.Image = "changed" }
			}
			err := s.initialize(ctx)
			if bad == "GPU-reply" || bad == "changed-during-begin" {
				if err != Rejected {
					t.Fatal("role/store changed accepted")
				}
				return
			}
			if err != nil {
				t.Fatal(err)
			}
			policy, _ := s.Policy()
			if policy.Role != crihook.CPUSandbox {
				t.Fatal("pause policy lost")
			}
			if bad == "changed-during-current" {
				f.hook = func() { cs.value.Image = "changed" }
				if s.Current(ctx) != Rejected || s.Current(ctx) != Rejected {
					t.Fatal("lost current retried")
				}
				return
			}
			compiled, err := crihook.CompileOriginalCreate(crihook.Target{ID: scope().ID, Bundle: f.Bundle()}, finalized(fresh()), policy)
			if err != nil {
				t.Fatal(err)
			}
			if bad == "cross-role-create" {
				compiled, err = crihook.CompileOriginalCreate(crihook.Target{ID: scope().ID, Bundle: f.Bundle()}, finalized(fresh()), fresh().policy)
			}
			if bad == "publish-loss" {
				f.bad = "loss"
			}
			endpoint := OriginalEndpointReceipt{scope().Namespace, scope().ID, f.Bundle(), "unix:///run/original/shim", 3}
			published := s.Publish(context.WithValue(ctx, endpointKey{}, endpoint), compiled)
			if bad != "success" {
				if published != Rejected {
					t.Fatal("cross-role/lost publication")
				}
				return
			}
			if published != nil || f.queries[0]["original_container"].(map[string]interface{})["kind"] != "sandbox" {
				t.Fatal("pause receipt not transmitted")
			}
			if s.Finish(ctx, nil) != nil || f.closed != 1 {
				t.Fatal("owned metadata drain")
			}
		})
	}
}
