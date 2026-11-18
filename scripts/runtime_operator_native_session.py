"""Run the original pre-reservation pair in one operator process."""

import hashlib
import json
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from gpu_platform_contracts.serving_placements import ServingPlacementProfile
from gpu_platform_contracts.workload_bindings import ObjectRef
from gpu_platform_evidence import canonical

from scripts import prepare_original_native_inputs as preparation
from scripts.runtime_first_pilot_driver import FirstPilotDriver
from scripts.runtime_operator_native_pair import OriginalOperatorNativePair
from scripts.runtime_original_operating_tls import create as create_tls
from scripts.runtime_sudo_authentication import SudoAuthenticationPending, terminal_password


@dataclass(frozen=True, repr=False)
class BootstrapCredentials:
    bootstrap_ca: bytes
    bootstrap_token: str
    operator_token: str
    native_ca: bytes
    native_token: str
    expires_at: datetime


def check(condition):
    if not condition:
        raise ValueError("OriginalNativeOperatorSessionRejected")


def _utc_now():
    return datetime.now(UTC)


class OriginalNativeOperatorSession:
    """Compose trusted current/credential providers with the existing SSH owner.

    check_execution receives the pinned placement and explicit executor account
    and must confirm current Draft, scope, policy, gateway and executor UID.
    issue_credentials supplies fresh credentials for the same pins. The native
    frame still authenticates the token subject and performs access reviews.
    """

    def __init__(
        self,
        declaration,
        directory,
        *,
        management,
        check_execution,
        issue_credentials,
        fresh_identity,
        observer,
        password_reader=terminal_password,
        clock=_utc_now,
        host_relays=None,
    ):
        check(all(callable(cb) for cb in (check_execution, issue_credentials, clock)))
        declaration = json.loads(canonical(declaration))
        observed_at = clock()
        prepared = preparation.assemble_pair(
            declaration,
            observed_at=observed_at,
            remote_root=True,
            host_relay=host_relays is not None,
        )
        node = next(iter(declaration["nodes"].values()))
        self._placement = ServingPlacementProfile.model_validate(node["placement"])
        self._executor = ObjectRef.model_validate(node["executor_service_account"])
        self._inputs = canonical(prepared["inputs"])
        self._clock = clock
        self._issue = issue_credentials
        self._check_execution = check_execution
        self._credential_deadline = None
        self._bootstrap_attempted = False
        self._driver: FirstPilotDriver | None = None
        self._s1_observed = False
        self._rows = canonical(prepared["rows"])

        def current(row):
            check(management.native_current(row) is True)
            if not self._s1_observed:
                self._execution_current()
            return True

        self._execution_current()
        self._pair = OriginalOperatorNativePair(
            prepared["rows"],
            current,
            fresh_identity,
            observer,
            directory,
            password_reader=password_reader,
            host_relays=host_relays,
        )

    def _execution_current(self):
        runtime = self._placement.runtime
        check(runtime.issued_at <= self._clock() < runtime.expires_at)
        check(
            self._check_execution(
                self._placement.model_copy(deep=True), self._executor.model_copy(deep=True)
            )
            is True
        )
        now = self._clock()
        check(runtime.issued_at <= now < runtime.expires_at)
        if self._credential_deadline is not None:
            check(now < self._credential_deadline)

    def authenticate_next(self, *, timeout=30):
        return self._pair.authenticate_next(timeout=timeout)

    @property
    def bootstrap_may_have_sent(self):
        return self._driver is not None and self._driver.pair_bootstrap_attempted

    def bootstrap_once(self):
        """Issue one credential set and validate both packets before any send."""
        self._pair._owner()
        check(self._pair.index == 2 and not self._bootstrap_attempted)
        self._bootstrap_attempted = True
        self._driver = self._pair.create_driver_once()
        self._execution_current()
        inputs = json.loads(self._inputs)
        rows = json.loads(self._rows)
        try:
            credentials = self._issue(
                self._placement.model_copy(deep=True), self._executor.model_copy(deep=True)
            )
            check(type(credentials) is BootstrapCredentials)
            deadline = credentials.expires_at
            now = self._clock()
            check(
                type(deadline) is datetime and deadline.utcoffset() is not None and now < deadline
            )
            self._credential_deadline = deadline
            for token in (
                credentials.bootstrap_token,
                credentials.operator_token,
                credentials.native_token,
            ):
                check(type(token) is str and 0 < len(token) <= 65536)
                check(all(33 <= ord(char) <= 126 for char in token))
            for ca in (credentials.bootstrap_ca, credentials.native_ca):
                check(type(ca) is bytes and 0 < len(ca) <= 65536)
            bootstrap_sha = hashlib.sha256(credentials.bootstrap_ca).hexdigest()
            native_sha = hashlib.sha256(credentials.native_ca).hexdigest()
            check(all(v["target"]["ca_sha256"] == bootstrap_sha for v in inputs.values()))
            check(all(v["native"]["ca_sha256"] == native_sha for v in inputs.values()))
            private = {}
            for row in rows:

                def current(row=row):
                    self._pair._current_row(row)

                name = row["name"]
                expiry = min(self._placement.runtime.expires_at, deadline, now + timedelta(hours=4))
                tls, _ = create_tls(name, expiry, current=current, clock=self._clock)
                private[row["expected"]["node_uid"]] = inputs[name] | dict(
                    bootstrap_ca_hex=credentials.bootstrap_ca.hex(),
                    bootstrap_token=credentials.bootstrap_token,
                    operator_token=credentials.operator_token,
                    native_ca_hex=credentials.native_ca.hex(),
                    native_token=credentials.native_token,
                    operating_tls=tls,
                )
            self._driver.bootstrap_pair_once(private)
        except Exception:
            # The provider can raise a client error containing confidential text.
            raise ValueError("OriginalNativeBootstrapRejectedOrUncertain") from None

    def observe_s1_once(self):
        """Read pending startup replies from the same pair and return public state."""
        self._pair._owner()
        driver = self._driver
        if driver is None or not driver.pair_bootstrap_attempted:
            raise ValueError("OriginalNativeBootstrapNotSent")
        ready, pending, unsent, uncertain = [], [], [], []
        for uid, startup in driver.startups.items():
            if startup.ready is None and startup.sent:
                try:
                    driver.observe_bootstrap(uid)
                except TimeoutError:
                    pass
            if startup.ready is not None:
                check(startup.ready["event"] == "NativeExecutionBootstrapRetained")
                ready.append(uid)
            elif startup.sent:
                pending.append(uid)
            elif startup.write_attempted:
                uncertain.append(uid)
            else:
                unsent.append(uid)
        self._s1_observed = len(ready) == 2
        return dict(ready=ready, pending=pending, unsent=unsent, uncertain=uncertain)

    def driver_for_admission(self):
        """Hand the same driver back to the trusted caller after both S1 replies."""
        self._pair._owner()
        check(self._s1_observed and self._driver is not None)
        self._execution_current()
        return self._driver

    def terminal_step(self, action):
        """Dispatch a fixed operator action on the retained caller."""
        if action == "authenticate":
            try:
                return dict(authenticated_node=self.authenticate_next())
            except SudoAuthenticationPending:
                return dict(authentication_pending=True)
        if action == "bootstrap":
            self.bootstrap_once()
            return dict(bootstrap_packets_sent=2)
        if action == "observe-s1":
            return self.observe_s1_once()
        if action == "close":
            self._pair._owner()
            if not self._s1_observed or self._driver is None:
                raise ValueError("OriginalNativeBootstrapNotObserved")
            self._driver.close()
            return dict(close_requested=True)
        if action == "observe-closed":
            self._pair._owner()
            if self._driver is None:
                raise ValueError("OriginalNativeBootstrapNotStarted")
            return self._driver.observe_closed()
        raise ValueError("OriginalNativeOperatorActionRejected")
