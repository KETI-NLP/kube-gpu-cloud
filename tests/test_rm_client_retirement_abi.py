"""TEST public declarations/metadata only; no compiler/probe/authority."""

import hashlib
import io
import os
from types import SimpleNamespace

import pytest
from gpu_platform_agent import rm_client_retirement_abi as m
from gpu_platform_agent import rm_client_retirement_capture as capture
from gpu_platform_agent import rm_client_retirement_program as program

ADDRESS, OTHER = "ffff000050000000", "ffff000050000100"
SYMBOLS = f"{ADDRESS} T serverAllocClient [nvidia]\n{OTHER} t serverFreeResourceTree [nvidia]\n"
BLACKLIST = "0xffff000040000000-0xffff000040000100 unrelated\n"


def metadata(monkeypatch, symbols=SYMBOLS, blacklist=BLACKLIST, current=lambda: None):
    reads = []

    def path(name):
        assert name in {"/proc/kallsyms", "/sys/kernel/debug/kprobes/blacklist"}
        reads.append(name)
        return SimpleNamespace(
            open=lambda: io.StringIO(symbols if name.endswith("kallsyms") else blacklist)
        )

    monkeypatch.setattr(m, "Path", path)
    return m.kprobe_sites(current), reads


def test_ftrace_absence_is_not_kprobe_denial_and_addresses_never_escape(monkeypatch):
    value, reads = metadata(monkeypatch)
    assert value == dict(functions=m.FUNCTIONS, blacklist_rows=1, registration_proven=False)
    assert len(reads) == 2 and "ffff" not in repr(value)
    assert tuple(s[:-1].decode() for s in program.SYMBOLS) == m.FUNCTIONS


@pytest.mark.parametrize(
    "symbols",
    [
        "",
        SYMBOLS.splitlines()[0] + "\n",
        SYMBOLS + SYMBOLS,
        SYMBOLS.replace("[nvidia]", "[other]"),
        SYMBOLS.replace(" T ", " D "),
        SYMBOLS.replace(ADDRESS, "0000000000000000"),
        SYMBOLS.replace(ADDRESS, "ffff000050000001"),
        SYMBOLS.replace(ADDRESS, "G" * 16),
    ],
)
def test_missing_duplicate_hidden_nontext_foreign_or_misaligned_reject(monkeypatch, symbols):
    with pytest.raises(ValueError):
        metadata(monkeypatch, symbols=symbols)


@pytest.mark.parametrize(
    "blacklist",
    [
        "",
        "bad\n",
        f"0x{ADDRESS}-0x{OTHER} blocked\n",
        f"0x{OTHER}-0x{ADDRESS} reverse\n",
        "0x0-0x10000000000000000 overflow\n",
    ],
)
def test_blacklist_missing_invalid_or_entry_range_not_treated_as_empty(monkeypatch, blacklist):
    with pytest.raises(ValueError):
        metadata(monkeypatch, blacklist=blacklist)


@pytest.mark.parametrize("values", [(1,), (None, 1)])
def test_metadata_current_checked_on_both_sides(monkeypatch, values):
    events = iter(values)
    with pytest.raises(ValueError):
        metadata(monkeypatch, current=lambda: next(events))


def test_blacklist_end_is_exclusive(monkeypatch):
    value, _ = metadata(monkeypatch, blacklist=f"0xffff00004ffffffc-0x{ADDRESS} previous\n")
    assert not value["registration_proven"]


def test_verified_regular_read_once_without_contents_in_error(tmp_path):
    path = tmp_path / "public.h"
    path.write_bytes(b"PUBLIC TEST\n")
    assert m._verified(path, hashlib.sha256(path.read_bytes()).hexdigest()) == "PUBLIC TEST\n"
    with pytest.raises(ValueError, match="^RMDestructorProbeRejected$"):
        m._verified(path, "0" * 64)


@pytest.mark.parametrize("kind", ["empty", "directory", "symlink", "fifo", "too-large"])
def test_no_symlink_special_empty_or_unbounded_input(tmp_path, kind):
    path = tmp_path / "public.h"
    if kind == "directory":
        path.mkdir()
    elif kind == "symlink":
        path.symlink_to(tmp_path / "absent")
    elif kind == "fifo":
        os.mkfifo(path)
    else:
        with path.open("wb") as f:
            if kind == "too-large":
                f.truncate(2 * 1024 * 1024 + 1)
    with pytest.raises((ValueError, OSError)):
        m._verified(path, "0" * 64)


def test_metadata_changed_during_read_is_rejected_not_repaired(tmp_path, monkeypatch):
    path = tmp_path / "public.h"
    path.write_bytes(b"PUBLIC TEST")
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    original = m.os.read

    def read(fd, length):
        data = original(fd, length)
        if data:
            path.write_bytes(b"OTHER TEST")
        return data

    monkeypatch.setattr(m.os, "read", read)
    with pytest.raises(ValueError):
        m._verified(path, digest)


def public():
    # Synthetic grammar fixture. NEVER passed to native qualification.
    return {
        m.RESOURCE: """/* TEST declaration grammar ONLY */
struct RS_RES_ALLOC_PARAMS_INTERNAL
{
 NvHandle hClient, hParent, hResource;
 NvU32 externalClassId;
};
struct RS_RES_FREE_PARAMS_INTERNAL
{
 NvHandle hClient, hResource;
 NvBool bInvalidateOnly, bHiPriOnly, bDisableOnly;
 NvU32 freeFlags, freeState;
 NV_STATUS status;
};
""",
        m.ALIASES: "typedef struct RS_RES_FREE_PARAMS_INTERNAL RS_RES_FREE_PARAMS;",
        m.SERVER: "NV_STATUS serverAllocClient(RsServer *pServer, RS_RES_ALLOC_PARAMS_INTERNAL *pParams) {\nreturn SHOULD_NOT_ESCAPE;\n}\nNV_STATUS serverFreeResourceTree(RsServer *pServer, RS_RES_FREE_PARAMS *pParams) {\nreturn SHOULD_NOT_ESCAPE;\n}",
        m.SDK
        + "nvtypes.h": "typedef unsigned char NvU8;\ntypedef unsigned __INT32_TYPE__ NvU32;\ntypedef NvU32 NvHandle;\ntypedef NvU8 NvBool;",
        m.SDK + "nvstatus.h": "typedef NvU32 NV_STATUS;",
        m.SDK
        + "rs_access.h": "typedef NvU32 RsAccessLimb;\n#define SDK_RS_ACCESS_MAX_LIMBS 1\ntypedef struct RS_ACCESS_MASK {RsAccessLimb limbs[SDK_RS_ACCESS_MAX_LIMBS];} RS_ACCESS_MASK;",
    }


def test_headerless_ARM_only_translation_not_function_bodies():
    source = m._translation(public())
    assert source.count("_Static_assert(") == m.ASSERTIONS == 16
    assert "__aarch64__" in source and "__LP64__" in source and "__AARCH64EL__" in source
    assert "#include" not in source and "SHOULD_NOT_ESCAPE" not in source
    assert source.count("prototype") == 2


@pytest.mark.parametrize(
    "fault", ["alias", "duplicate-struct", "duplicate-function", "missing-type", "include"]
)
def test_ambiguous_missing_or_preprocessor_injection_grammar_rejected(fault):
    data = public()
    if fault == "alias":
        data[m.ALIASES] = ""
    elif fault == "duplicate-struct":
        data[m.RESOURCE] += data[m.RESOURCE]
    elif fault == "duplicate-function":
        data[m.SERVER] += data[m.SERVER]
    elif fault == "missing-type":
        data[m.SDK + "nvtypes.h"] = ""
    else:
        data[m.RESOURCE] = data[m.RESOURCE].replace(
            " NvU32 externalClassId;", "#include <private.h>\n NvU32 externalClassId;"
        )
    with pytest.raises(ValueError):
        m._translation(data)


def test_public_tree_api_rejects_fixture_or_relative_tree(tmp_path):
    with pytest.raises(ValueError):
        m.translation("relative")
    with pytest.raises(OSError):
        m.translation(tmp_path)


def test_only_closed_client_trace_overrides_default_ftrace_policy(monkeypatch):
    trace = object.__new__(capture._ClientRetirementTrace)
    called = []
    trace.current = lambda: None
    monkeypatch.setattr(capture, "_abi", lambda current: called.append(current))
    trace.validate_functions()
    assert called == [trace.current]

    class Other(capture._ClientRetirementTrace):
        pass

    with pytest.raises(ValueError):
        object.__new__(Other).validate_functions()
