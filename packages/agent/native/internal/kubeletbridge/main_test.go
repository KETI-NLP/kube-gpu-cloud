package main

import (
	"golang.org/x/sys/unix"
	"google.golang.org/grpc/codes"
	"google.golang.org/grpc/status"
	"testing"
)

func TestClosedOriginalRefusalCodesNoNativeStatusForwarding(t *testing.T) {
	for _, tc := range []struct {
		name    string
		outcome byte
		code    codes.Code
		message string
	}{
		{"success", 0, codes.OK, ""},
		{"legacy-unavailable", 1, codes.Unavailable, "RuntimeKubeletOutcomeUnavailable"},
		{"request", 2, codes.InvalidArgument, "RuntimeKubeletRequestRejected"},
		{"original-precondition", 3, codes.FailedPrecondition, "RuntimeKubeletOriginalPreconditionRequired"},
		{"owned-denial", 4, codes.PermissionDenied, "RuntimeKubeletOwnedPermissionDenied"},
		{"future-unknown", 5, codes.Unavailable, "RuntimeKubeletOutcomeUnavailable"},
		{"invalid", 255, codes.Unavailable, "RuntimeKubeletOutcomeUnavailable"},
	} {
		t.Run(tc.name, func(t *testing.T) {
			err := outcomeError(tc.outcome)
			if status.Code(err) != tc.code || status.Convert(err).Message() != tc.message {
				t.Fatal("unbounded refusal mapping", err)
			}
		})
	}
}

func TestInterruptedReplyObservationDoesNotRedispatch(t *testing.T) {
	for _, tc := range []struct {
		name                  string
		interrupts, n, rights int
		err                   error
	}{
		{"none", 0, 25, 0, nil},
		{"one", 1, 25, 0, nil},
		{"seven", 7, 25, 0, nil},
		{"persistent", 8, 0, 0, unix.EINTR},
		{"partial-never-retry", 0, 1, 0, unix.EINTR},
		{"rights-never-retry", 0, 0, 1, unix.EINTR},
		{"other-error", 0, 0, 0, unix.EAGAIN},
	} {
		t.Run(tc.name, func(t *testing.T) {
			fds, err := unix.Socketpair(unix.AF_UNIX, unix.SOCK_SEQPACKET|unix.SOCK_CLOEXEC, 0)
			if err != nil {
				t.Fatal(err)
			}
			defer unix.Close(fds[0])
			defer unix.Close(fds[1])
			reply, oob := make([]byte, 64), make([]byte, 64)
			calls := 0
			n, rights, _, err := observeReply(fds[0], reply, oob, func(fd int, raw, ancillary []byte, flags int) (int, int, int, unix.Sockaddr, error) {
				calls++
				if fd != fds[0] || &raw[0] != &reply[0] || &ancillary[0] != &oob[0] || flags != unix.MSG_CMSG_CLOEXEC {
					t.Fatal("changed pending observation")
				}
				if calls <= tc.interrupts {
					return -1, 0, 0, nil, unix.EINTR
				}
				return tc.n, tc.rights, 0, nil, tc.err
			})
			if n != tc.n || rights != tc.rights || err != tc.err || calls != min(tc.interrupts+1, 8) {
				t.Fatal(n, rights, err, calls)
			}
		})
	}
}
