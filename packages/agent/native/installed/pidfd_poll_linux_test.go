package installed

import (
	"fmt"
	"testing"

	"golang.org/x/sys/unix"
)

func TestPIDFDPollRetriesOnlyBoundedReadOnlyEINTR(t *testing.T) {
	wrapped := fmt.Errorf("TEST wrapped errno: %w", unix.EINTR)
	type answer struct {
		ready int
		err   error
	}
	for _, tc := range []struct {
		name    string
		answers []answer
		calls   int
		want    answer
	}{
		{"alive", []answer{{0, nil}}, 1, answer{0, nil}},
		{"interrupted-then-alive", []answer{{-1, unix.EINTR}, {0, nil}}, 2, answer{0, nil}},
		{"twice-interrupted-then-alive", []answer{{-1, unix.EINTR}, {-1, unix.EINTR}, {0, nil}}, 3, answer{0, nil}},
		{"exited-after-interrupt", []answer{{-1, unix.EINTR}, {1, nil}}, 2, answer{1, nil}},
		{"bad-FD-after-interrupts", []answer{{-1, unix.EINTR}, {-1, unix.EINTR}, {-1, unix.EBADF}}, 3, answer{-1, unix.EBADF}},
		{"permanent-interrupt-is-not-current", []answer{{-1, unix.EINTR}, {-1, unix.EINTR}, {-1, unix.EINTR}}, 3, answer{-1, unix.EINTR}},
		{"bad-FD-is-not-retried", []answer{{-1, unix.EBADF}}, 1, answer{-1, unix.EBADF}},
		{"would-block-is-not-retried", []answer{{-1, unix.EAGAIN}}, 1, answer{-1, unix.EAGAIN}},
		{"unknown-wrapper-is-not-retried", []answer{{-1, wrapped}}, 1, answer{-1, wrapped}},
	} {
		t.Run(tc.name, func(t *testing.T) {
			calls := 0
			fds := []unix.PollFd{{Fd: 42, Events: unix.POLLIN}}
			poll := func(got []unix.PollFd, timeout int) (int, error) {
				if len(got) != 1 || &got[0] != &fds[0] || got[0].Fd != 42 || got[0].Events != unix.POLLIN || timeout != 0 {
					t.Fatal("changed held FD, interest, or zero observation timeout")
				}
				if calls >= len(tc.answers) {
					t.Fatal("extra poll attempt")
				}
				result := tc.answers[calls]
				calls++
				return result.ready, result.err
			}
			ready, err := pollPIDFDReadiness(fds, poll)
			if ready != tc.want.ready || err != tc.want.err || calls != tc.calls {
				t.Fatalf("got ready=%d err=%v calls=%d; want ready=%d err=%v calls=%d", ready, err, calls, tc.want.ready, tc.want.err, tc.calls)
			}
		})
	}
}
