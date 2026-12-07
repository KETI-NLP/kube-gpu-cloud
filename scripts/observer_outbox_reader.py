"""Read original observer local prefix and original publisher central prefix.

No kubeconfig/admin credential or extra token enters the observer Pod. The
publisher uses only its OWN existing /private source token and pinned CA. No signing key,
outbox constructor creation, flush, ACK, gap synthesis, observer close or native
authority. The original NRI current/UID/image/ready checks bracket every read.
"""

import base64
import copy
import hashlib
import inspect
import json
import os
from pathlib import Path

from gpu_platform_evidence import canonical, digest

from scripts import live_observation_publisher_lifecycle as publisher_lifecycle
from scripts import nri_s1_live_session_lifecycle as lifecycle
from scripts import publish_live_observation as publisher
from scripts.run_release_pilot_scope_operator import _unique_json


def check(value):
    if not value:
        raise ValueError("ObserverOutboxReadRejected")


class ObserverOutboxReader:
    def __init__(
        self, kubernetes, api, journal, registered, url, token, ca, ca_sha256, *, relay_files=None
    ):
        check(type(ca) is bytes and hashlib.sha256(ca).hexdigest() == ca_sha256)
        check(
            type(token) is str and 0 < len(token) <= 16384 and all(32 < ord(c) < 127 for c in token)
        )
        check(journal.header["registration_digest"] == digest(registered))
        check(kubernetes.subject == journal.header["expected_subject"])
        self.kubernetes, self.api, self.journal = kubernetes, api, journal
        self.registered = json.loads(canonical(registered))
        self.registration_pin = canonical(self.registered)
        self.url, self.token, self.ca, self.ca_sha256 = url, token, ca, ca_sha256
        self.code = inspect.getsource(publisher)
        self.publisher = None
        self.relay_files = relay_files
        self.relay_files_pin = id(relay_files)
        self.pid = os.getpid()

    def _owner(self):
        check(self.pid == os.getpid())  # Before inherited SQLite/transport locks or exec.
        check(id(self.relay_files) == self.relay_files_pin)
        if self.relay_files is not None:
            check(self.relay_files.journal is self.journal and self.relay_files.api is self.api)

    def _observe_ready(self, head):
        if self.relay_files is not None:
            return self.relay_files.observe_ready(head)
        return lifecycle.observe_session_ready(
            self.api,
            self.journal,
            expected_subject=self.journal.header["expected_subject"],
            expected_event_head=head,
        )

    def bind_publisher(self, api, journal):
        self._owner()
        check(self.publisher is None)
        check(canonical(journal.plan["registered"]) == self.registration_pin)
        check(journal.plan["target"]["relay_namespace"] == self.journal.target["system_namespace"])
        check(
            journal.plan["target"]["relay_namespace_uid"]
            == self.journal.target["system_namespace_uid"]
        )
        data = journal.items[0]["data"]
        check(base64.b64decode(data["source.token"], validate=True).decode("ascii") == self.token)
        check(base64.b64decode(data["api-ca.pem"], validate=True) == self.ca)
        command = journal.items[-1]["spec"]["containers"][0]["command"]
        check(command[command.index("--url") + 1] == self.url)
        check(command[command.index("--ca-sha256") + 1] == self.ca_sha256)
        self.publisher = (api, journal)

    def read(self, session, sequence, head_hash, *, published):
        self._owner()
        check(type(published) is bool and canonical(self.registered) == self.registration_pin)
        check(self.code == inspect.getsource(publisher))
        head = self.journal.snapshot()["event_head"]
        before = self._observe_ready(head)
        check(before["observer_ready"] and not before["terminal_observed"])
        if published:
            self.initialized(session, sequence, head_hash)
        result = self._read_original(before, session, sequence, head_hash, published=published)
        after = self._observe_ready(head)
        check(before == after and self.journal.snapshot()["event_head"] == head)
        return result

    def _read_original(self, before, session, sequence, head_hash, *, published):
        """Standalone read: current publisher checks bracket the actual IO."""
        self._owner()
        check(type(published) is bool and canonical(self.registered) == self.registration_pin)
        check(self.code == inspect.getsource(publisher))
        check(before["observer_ready"] and not before["terminal_observed"])
        if published:
            check(self.publisher is not None)
            assert self.publisher is not None
            pub_api, pub_journal = self.publisher
            check(
                publisher_lifecycle.running(
                    pub_api, pub_journal, pub_journal.snapshot()["event_head"]
                )
            )
        result = self._read_original_contents(
            before, session, sequence, head_hash, published=published
        )
        if published:
            check(
                publisher_lifecycle.running(
                    pub_api, pub_journal, pub_journal.snapshot()["event_head"]
                )
            )
        return result

    def _read_original_contents(self, before, session, sequence, head_hash, *, published):
        """Read-only primitive; the original caller owns NRI pre/post checks.

        The standalone wrapper or original checked batch ALSO owns the current
        publisher pre/post sandwich. Actual exec permission/subject, source,
        raw and head/ACK checks remain here on EVERY IO. No Ready authority.
        """
        self._owner()
        check(type(published) is bool and canonical(self.registered) == self.registration_pin)
        check(self.code == inspect.getsource(publisher))
        check(before["observer_ready"] and not before["terminal_observed"])
        if self.relay_files is None:
            result = self._read_via_exec(before, session, sequence, head_hash, published=published)
        else:
            result = self.relay_files.read_relay(
                "prefix",
                ready_sha256=before["ready_receipt_sha256"],
                plan_sha256=before["socket_plan_sha256"],
                published=published,
                token=self.token if published else None,
            )
            check(type(result) is dict)
        check(
            all(
                result.get(k) == value
                for k, value in dict(
                    source_id=self.registered["registration"]["source_id"],
                    epoch=self.registered["registration"]["epoch"],
                    session_id=session,
                    sequence=sequence,
                    head_hash=head_hash,
                    uploaded=0,
                    local_ACK_writes=0,
                    source_private_key_read=False,
                    observer_closed=False,
                    accounting_eligible=False,
                    execution_enabled=False,
                ).items()
            )
        )
        check(
            type(result.get("initialized_prefix_current")) is bool
            and type(result.get("synchronized_prefix_current")) is bool
        )
        check(type(result.get("uploaded")) is int and type(result.get("local_ACK_writes")) is int)
        check(canonical(self.registered) == self.registration_pin)
        self._owner()
        return copy.deepcopy(result)

    def _read_via_exec(self, before, session, sequence, head_hash, *, published):
        item = self.journal.plan[lifecycle.SESSION_INDEX]
        lifecycle._authority(
            self.api,
            self.journal.header["expected_subject"],
            verb="create",
            resource=("", "pods"),
            namespace=item["metadata"]["namespace"],
            subresource="exec",
        )
        who = _unique_json(
            self.kubernetes._run(["auth", "whoami", "-o", "json"]), "ObserverReaderSubjectInvalid"
        )
        check(
            who.get("status", {}).get("userInfo", {}).get("username")
            == self.journal.header["expected_subject"]
        )
        directory = str(Path(lifecycle.JOURNAL_ROOT) / before["source_id"] / "outbox")
        if published:
            check(self.publisher is not None)
            assert self.publisher is not None
            pub_api, pub_journal = self.publisher
            item = pub_journal.items[-1]
            directory = "/outbox"
            lifecycle._authority(
                self.api,
                self.journal.header["expected_subject"],
                verb="create",
                resource=("", "pods"),
                namespace=item["metadata"]["namespace"],
                subresource="exec",
            )
        wire = dict(
            code=self.code,
            registered=self.registered,
            directory=directory,
            url=self.url,
            session=session,
            sequence=sequence,
            head_hash=head_hash,
            published=published,
            ready_digest=before["ready_receipt_sha256"],
            ca_sha256=self.ca_sha256,
        )
        command = """import json,os,stat,sys
from pathlib import Path
v=json.load(sys.stdin)
namespace={'__name__':'read_existing','__package__':'embedded'}
exec(compile(v['code'],'<official-existing-outbox-reader>','exec'),namespace)
remote=None
if v['published']:
 ca=Path('/private/api-ca.pem')
 if namespace['read_registration']('/private/registration.json')!=v['registered']:raise ValueError('PublisherRegistrationChanged')
 remote=namespace['ObservationRemote'](v['url'],namespace['read_private_token']('/private/source.token'),ca_file=ca,ca_sha256=v['ca_sha256'])
else:
 ready_path=Path(v['directory']).parent/'nri-runtime-ready.json'
 fd=os.open(ready_path,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC|os.O_NONBLOCK)
 try:
  info=os.fstat(fd)
  if not stat.S_ISREG(info.st_mode) or info.st_uid!=os.geteuid() or info.st_nlink!=1 or info.st_mode&0o077 or not 0<info.st_size<=65536:raise ValueError('OriginalReadyFileRejected')
  raw=os.read(fd,65537)
  if len(raw)!=info.st_size or os.read(fd,1):raise ValueError('OriginalReadyFileChanged')
  ready_raw=namespace['decode_retained_json'](raw.decode('utf-8'))
 finally:os.close(fd)
 if namespace['digest'](ready_raw)!=v['ready_digest'] or any(ready_raw.get(k)!=x for k,x in {'session_id':v['session'],'sequence':v['sequence'],'head':v['head_hash']}.items()):raise ValueError('OriginalReadyReceiptChanged')
result=namespace['inspect_prefix'](v['directory'],v['registered'],remote,v['session'],v['sequence'],v['head_hash'],published=v['published'])
print(json.dumps(result))
"""
        raw = self.kubernetes._run(
            [
                "exec",
                "-i",
                "-n",
                item["metadata"]["namespace"],
                item["metadata"]["name"],
                "-c",
                "publisher" if published else "observer",
                "--",
                "python",
                "-I",
                "-B",
                "-c",
                command,
            ],
            body=canonical(wire),
        )
        check(type(raw) is bytes and 0 < len(raw) <= 32768)
        return _unique_json(raw, "ObserverReaderResponseInvalid")

    def initialized(self, session, sequence, head_hash):
        return self.read(session, sequence, head_hash, published=False)

    def published(self, session, sequence, head_hash):
        return self.read(session, sequence, head_hash, published=True)
