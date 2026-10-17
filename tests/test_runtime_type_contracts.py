"""LOCAL pure compiler/type repair invariants; no kernel/driver/authority.

Goldens captured BEFORE repair at 82e70b6. 23 profiles contain188 programs;
each profile is one pytest item, not eight/twelve separate execution tests.
"""

import hashlib
import importlib

import pytest

GOLDEN = {
    "uvm": {
        "cases": 8,
        "bytes": 3600,
        "sha256": "48dc6c14b12e7f662b12a351ba3f78946e5673e4dc1725cac192d2d5e0fa51d7",
    },
    "rm": {
        "cases": 8,
        "bytes": 3664,
        "sha256": "fa306acfb4eae8eee5ca65bb8d462e49a34b3785cb3207087100858898c600d5",
    },
    "all": {
        "cases": 8,
        "bytes": 3600,
        "sha256": "c94a5139f581fb295987fe9048d97eb4650103f0e4008d07b098fd844e571a10",
    },
    "sizes": {
        "cases": 8,
        "bytes": 3696,
        "sha256": "89ddf3d526ee2b764df079fda6b2130d48a0f6c498775e7fd9420831df1ad344",
    },
    "callers": {
        "cases": 8,
        "bytes": 4416,
        "sha256": "c40ca5c1a60c4244e01eef443d131a7182b6f92d2f99c6e7f45a33815ccc5999",
    },
    "rw": {
        "cases": 8,
        "bytes": 3504,
        "sha256": "452a3fb58713bcbdfd0d1296540a76394c7c325e57ea245fe30289bc09ecfce6",
    },
    "system": {
        "cases": 8,
        "bytes": 3520,
        "sha256": "e01008647f9f9d5d053f02f837b91923eb139b4b13872ec63a7a37dfd4a9604b",
    },
    "dma": {
        "cases": 8,
        "bytes": 4448,
        "sha256": "88029fe10351f6935159c4270ca7c34af05548c05c1e96bf8fc7c672fb1b66f8",
    },
    "import": {
        "cases": 8,
        "bytes": 3904,
        "sha256": "b9d9001ee612bfea13d163d88c9f46015655bb2423a609e3baac177dc28fe98d",
    },
    "errors": {
        "cases": 8,
        "bytes": 6848,
        "sha256": "4cb2b990180adfe8333865043297ce9398fffc552b8e6e429dd6f5ef87528c43",
    },
    "generation-OS": {
        "cases": 8,
        "bytes": 8128,
        "sha256": "1548d2507dbfbcd9186c23640e46e4b1f288f06d0b1540505bf1f486d0d0bd49",
    },
    "generation-RW": {
        "cases": 8,
        "bytes": 3824,
        "sha256": "54a05fc771a8708d4aae6f2331e609f4d4557120082374a637c7e409dde738ea",
    },
    "retirement-OS": {
        "cases": 8,
        "bytes": 9760,
        "sha256": "7aa44067bdea2110a62b66977c291ee7e44c2a7606d5a51df5a766c0b1185ec4",
    },
    "retirement-RW": {
        "cases": 8,
        "bytes": 5424,
        "sha256": "654723f5e32ab72b45a286abc178f2db6c1b3528520739572f8c2e8230a55450",
    },
    "resource-system": {
        "cases": 8,
        "bytes": 6480,
        "sha256": "9657826064c796b41623abd12e2cd07122c60ba66190d8f58e3b25a568779842",
    },
    "resource-dma": {
        "cases": 8,
        "bytes": 8656,
        "sha256": "38a0136c6188f66b2d19a7da279a876ad75ea03b11a8abbe79f2d3a321524263",
    },
    "resource-import": {
        "cases": 8,
        "bytes": 6912,
        "sha256": "99794a5704f92a34c7d40baca7b61c08a0dfdb8ed0e9ff59c0b351e9fecb9cf7",
    },
    "resource-sgt": {
        "cases": 8,
        "bytes": 7728,
        "sha256": "87edcebe2d3319db7a96c5a5fa8903b93fc2f39d49b16021ae30f8496b8870a9",
    },
    "resource-imported-dma": {
        "cases": 8,
        "bytes": 9056,
        "sha256": "2271fc917bd15a33b165d34cdcccb8ccef2aa43af1df9311e5db4ffcc9d726df",
    },
    "resource-export": {
        "cases": 8,
        "bytes": 6832,
        "sha256": "88818c1e40306bb3c887ebff7926d55befc1bc14c643c3095f67bef692a5e9a2",
    },
    "own-uvm": {
        "cases": 8,
        "bytes": 2464,
        "sha256": "335befdc2012edcb2a0968a065558675418d9ec00dc2658b7fc78a8e3e967be1",
    },
    "own-root": {
        "cases": 8,
        "bytes": 3200,
        "sha256": "48d483209da0e39c2595e9079bb8132098a0aab6007eadd539428bb047fcb33e",
    },
    "uvm-release": {
        "cases": 12,
        "bytes": 6320,
        "sha256": "dd76aff9f49201cffe84795e9b8e252c2f6a115cd0b86900adda97c5dead2a0d",
    },
}

INHERITANCE = {
    "runtime_rm_generation_program._OSProgram": {
        "mro": [
            "gpu_platform_agent.runtime_rm_generation_program._OSProgram",
            "gpu_platform_agent.runtime_rm_os_error_program._ErrorProgram",
            "gpu_platform_agent.runtime_uvm_lifecycle_probe._Program",
            "builtins.object",
        ],
        "methods": {
            "emit": "gpu_platform_agent.runtime_uvm_lifecycle_probe._Program",
            "branch": "gpu_platform_agent.runtime_rm_os_error_program._ErrorProgram",
            "finish": "gpu_platform_agent.runtime_rm_os_error_program._ErrorProgram",
        },
    },
    "runtime_rm_generation_program._RWProgram": {
        "mro": [
            "gpu_platform_agent.runtime_rm_generation_program._RWProgram",
            "gpu_platform_agent.runtime_uvm_lifecycle_probe._Program",
            "builtins.object",
        ],
        "methods": {
            "emit": "gpu_platform_agent.runtime_uvm_lifecycle_probe._Program",
            "branch": "gpu_platform_agent.runtime_uvm_lifecycle_probe._Program",
            "finish": "gpu_platform_agent.runtime_uvm_lifecycle_probe._Program",
        },
    },
    "runtime_rm_retirement_program._Lifecycle": {
        "mro": ["gpu_platform_agent.runtime_rm_retirement_program._Lifecycle", "builtins.object"],
        "methods": {},
    },
    "runtime_rm_retirement_program._OS": {
        "mro": [
            "gpu_platform_agent.runtime_rm_retirement_program._OS",
            "gpu_platform_agent.runtime_rm_retirement_program._Lifecycle",
            "gpu_platform_agent.runtime_rm_os_error_program._ErrorProgram",
            "gpu_platform_agent.runtime_uvm_lifecycle_probe._Program",
            "builtins.object",
        ],
        "methods": {
            "emit": "gpu_platform_agent.runtime_uvm_lifecycle_probe._Program",
            "branch": "gpu_platform_agent.runtime_rm_os_error_program._ErrorProgram",
            "finish": "gpu_platform_agent.runtime_rm_os_error_program._ErrorProgram",
        },
    },
    "runtime_rm_retirement_program._RW": {
        "mro": [
            "gpu_platform_agent.runtime_rm_retirement_program._RW",
            "gpu_platform_agent.runtime_rm_retirement_program._Lifecycle",
            "gpu_platform_agent.runtime_uvm_lifecycle_probe._Program",
            "builtins.object",
        ],
        "methods": {
            "emit": "gpu_platform_agent.runtime_uvm_lifecycle_probe._Program",
            "branch": "gpu_platform_agent.runtime_uvm_lifecycle_probe._Program",
            "finish": "gpu_platform_agent.runtime_uvm_lifecycle_probe._Program",
        },
    },
    "runtime_rm_resource_program._Resource": {
        "mro": [
            "gpu_platform_agent.runtime_rm_resource_program._Resource",
            "gpu_platform_agent.runtime_rm_retirement_program._Lifecycle",
            "gpu_platform_agent.runtime_uvm_lifecycle_probe._Program",
            "builtins.object",
        ],
        "methods": {
            "emit": "gpu_platform_agent.runtime_uvm_lifecycle_probe._Program",
            "branch": "gpu_platform_agent.runtime_uvm_lifecycle_probe._Program",
            "finish": "gpu_platform_agent.runtime_uvm_lifecycle_probe._Program",
        },
    },
    "runtime_rm_retirement_trace._RetirementOS": {
        "mro": [
            "gpu_platform_agent.runtime_rm_retirement_trace._RetirementOS",
            "gpu_platform_agent.runtime_rm_generation_trace._OS",
            "gpu_platform_agent.runtime_rm_os_error_trace.RMOSErrorTrace",
            "gpu_platform_agent.runtime_rm_os_block_trace.RMOSBlockTrace",
            "gpu_platform_agent.runtime_target_driver_trace.TargetTrace",
            "gpu_platform_agent.runtime_uvm_lifecycle_probe._UVMTrace",
            "gpu_platform_agent.runtime_rm_cleanup_probe._Trace",
            "builtins.object",
        ],
        "methods": {"_next_key": "gpu_platform_agent.runtime_rm_retirement_trace._RetirementOS"},
    },
    "runtime_rm_resource_graph._ResourceTrace": {
        "mro": [
            "gpu_platform_agent.runtime_rm_resource_graph._ResourceTrace",
            "gpu_platform_agent.runtime_rm_os_block_trace.RMOSBlockTrace",
            "gpu_platform_agent.runtime_target_driver_trace.TargetTrace",
            "gpu_platform_agent.runtime_uvm_lifecycle_probe._UVMTrace",
            "gpu_platform_agent.runtime_rm_cleanup_probe._Trace",
            "builtins.object",
        ],
        "methods": {"_next_key": "gpu_platform_agent.runtime_rm_resource_graph._ResourceTrace"},
    },
}


def vectors(profile):
    from gpu_platform_agent.runtime_rm_root_lifecycle_probe import _instructions as own_root
    from gpu_platform_agent.runtime_target_driver_trace import instructions
    from gpu_platform_agent.runtime_uvm_lifecycle_probe import _instructions as own_uvm
    from gpu_platform_agent.runtime_uvm_release_trace import instructions as release

    for shift, group, level in ((0, 77, 4), (100000, 2**40 + 2**31 + 17, 32)):

        def f(n, shift=shift):
            return n + shift

        kinds = ["create-entry", "create-return", "destroy-entry", "destroy-return"]
        if profile == "uvm-release":
            kinds += ["deferred-entry", "deferred-return"]
        for kind in kinds:
            if profile in {"own-uvm", "own-root"}:
                yield (own_uvm if profile == "own-uvm" else own_root)(f(17), f(18), 77, kind)
                continue
            if profile == "uvm-release":
                yield release(f(17), f(18), f(19), group, level, kind)
                continue
            kw = dict(rm=profile != "uvm")
            state, threads, objects = 17, 18, 19
            if profile in {"all", "sizes", "callers", "errors"}:
                kw["all_rm_blocks"] = True
            if profile in {"sizes", "callers"}:
                kw["rm_block_sizes"] = True
            if profile == "callers":
                kw["rm_block_callers"] = True
            if profile in {"rw", "system", "dma", "import"}:
                kw[
                    dict(
                        rw="rm_rwlock",
                        system="rm_system_pages",
                        dma="rm_dma",
                        import_="rm_dmabuf_import",
                    ).get(profile, "rm_dmabuf_import")
                ] = True
            if profile == "errors":
                kw["rm_error_sites_fd"] = f(20)
            if profile.startswith(("generation-", "retirement-")):
                os_mode = profile.endswith("-OS")
                key = "rm_rw_link" if profile.startswith("generation") else "rm_retirement"
                link = (21, 19, 23, 24) if key == "rm_rw_link" else (21, 19, 23, 24, 17)
                kw[key] = tuple(map(f, link))
                if os_mode:
                    kw.update(all_rm_blocks=True, rm_error_sites_fd=f(20))
                else:
                    state, threads, objects = 26, 24, 23 if key == "rm_rw_link" else 19
                    kw["rm_rwlock"] = True
            if profile.startswith("resource-"):
                mode = profile.removeprefix("resource-")
                field = dict(
                    system="rm_system_pages",
                    dma="rm_dma",
                    import_="rm_dmabuf_import",
                    sgt="rm_imported_sgt",
                    export="rm_exported_private",
                ).get(mode, "rm_dma" if mode == "imported-dma" else "rm_dmabuf_import")
                kw.update({field: True}, rm_resource_generation=tuple(map(f, (21, 19, 23))))
                if mode in {"dma", "imported-dma"}:
                    kw["rm_page_backings"] = tuple(map(f, (24, 25)))
                if mode == "imported-dma":
                    kw["rm_sgt_backing"] = f(27)
                if mode == "sgt":
                    kw["rm_import_backing"] = f(24)
                if mode == "export":
                    kw["rm_export_ops"] = 0xFFFF000012340000
            yield instructions(f(state), f(threads), f(objects), group, level, kind, **kw)


def inheritance():
    classes = [
        ("runtime_rm_generation_program", "_OSProgram"),
        ("runtime_rm_generation_program", "_RWProgram"),
        ("runtime_rm_retirement_program", "_Lifecycle"),
        ("runtime_rm_retirement_program", "_OS"),
        ("runtime_rm_retirement_program", "_RW"),
        ("runtime_rm_resource_program", "_Resource"),
        ("runtime_rm_retirement_trace", "_RetirementOS"),
        ("runtime_rm_resource_graph", "_ResourceTrace"),
    ]
    result = {}
    for module, name in classes:
        cls = getattr(importlib.import_module("gpu_platform_agent." + module), name)

        def label(item):
            return item.__module__ + "." + item.__qualname__

        result[module + "." + name] = dict(
            mro=[label(c) for c in cls.__mro__],
            methods={
                method: label(next(c for c in cls.__mro__ if method in c.__dict__))
                for method in ("emit", "branch", "finish", "_next_key")
                if hasattr(cls, method)
            },
        )
    return result


@pytest.mark.parametrize("profile", sorted(GOLDEN))
def test_type_repair_preserves_exact_pre_repair_compiled_BPF(profile):
    parts = list(vectors(profile))
    assert (
        dict(
            cases=len(parts),
            bytes=sum(map(len, parts)),
            sha256=hashlib.sha256(b"".join(parts)).hexdigest(),
        )
        == GOLDEN[profile]
    )


@pytest.mark.parametrize("name", sorted(INHERITANCE))
def test_type_repair_preserves_runtime_MRO_and_real_method_owner(name):
    assert inheritance()[name] == INHERITANCE[name]
    if name.endswith("._Lifecycle"):
        from gpu_platform_agent.runtime_rm_retirement_program import _Lifecycle

        assert not {"emit", "branch", "map", "address"} & _Lifecycle.__dict__.keys()
