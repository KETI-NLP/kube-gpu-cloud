"""Original REGISTER_FD call snapshots, not adopted FD lifetime authority.

Same33 hooks/57 maps/22 Raw frames as copied-policy mode. Only the private
native active-map value grows32->64 bytes. No FD numbers/pointers exported.
"""

from gpu_platform_evidence.runtime_gsp_diagnostic import UNIX_REGISTRATION_MODE as MODE

from gpu_platform_agent.rm_policy_copy_capture import (
    _CopyPolicyCapture,
    _CopyPolicyGraph,
    _CopyPolicyNative,
    _CopyPolicyTrace,
)


class _RegistrationNative(_CopyPolicyNative):
    UNIX_REGISTRATION = True
    ACTIVE_RECORD_BYTES = 64


class _RegistrationGraph(_CopyPolicyGraph):
    def _native_type(self):
        return _RegistrationNative


class _RegistrationTrace(_CopyPolicyTrace):
    NATIVE = _RegistrationNative


class _RegistrationCapture(_CopyPolicyCapture):
    MODE = MODE

    def _graph_type(self):
        return _RegistrationGraph

    def _policy_type(self):
        return _RegistrationTrace
