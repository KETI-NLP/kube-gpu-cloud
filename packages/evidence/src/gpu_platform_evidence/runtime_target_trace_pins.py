"""Closed original trace object identity; pure bytes, NOT kernel authority."""

from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.node_observation import require as check
from gpu_platform_evidence.node_observation import shape, uuid

PROFILE = "runtime-original-target-trace-pins/v1"
GENERATIONS = "runtime-original-target-trace-pins/v2"
RESOURCES = "runtime-original-target-trace-pins/v3"
IMPORTED = "runtime-original-target-trace-pins/v4"
EXPORTED = "runtime-original-target-trace-pins/v5"
RESOURCE_SCOPES = ("SP", "CP", "DMA", "IMPORT")
IMPORTED_SCOPES = (*RESOURCE_SCOPES, "SGT")
EXPORTED_SCOPES = (*IMPORTED_SCOPES, "EXPORT")
RESOURCE_FUNCTIONS = {
    "SP": ("nv_alloc_system_pages", "nv_free_system_pages"),
    "CP": ("nv_alloc_contig_pages", "nv_free_contig_pages"),
    "DMA": ("nv_dma_map_alloc", "nv_dma_unmap_alloc"),
    "IMPORT": ("nv_dma_import_from_fd", "nv_dma_release_dma_buf"),
}
IMPORTED_FUNCTIONS = {**RESOURCE_FUNCTIONS, "SGT": ("nv_register_sgt", "nv_unregister_sgt")}
EXPORTED_FUNCTIONS = {**IMPORTED_FUNCTIONS, "EXPORT": ("dma_buf_export", "kfree")}
INTENT = "runtime-original-target-trace-pin-intent/v1"
KNOWN = "runtime-original-target-trace-pin-known/v1"
KINDS = frozenset({"GPUDriverCapturePinIntent", "GPUDriverCapturePins"})
FALSE = "allocation_authority_verified physical_release_verified settlement_authorized execution_enabled"


def _roles(release):
    kinds = ["destroy-return", "destroy-entry"]
    if release:
        kinds += ["deferred-return", "deferred-entry"]
    kinds += ["create-return", "create-entry"]
    return ["map-state", "map-threads", "map-objects"] + [
        category + "-" + kind for kind in kinds for category in ("program", "link")
    ]


def _generation_roles(scope):
    maps = (
        [
            "map-state",
            "map-threads",
            "map-objects",
            "map-counter",
            "map-history",
            "map-RW-threads",
            "map-errors",
        ]
        if scope == "OS"
        else ["map-state"]
    )
    return maps + [
        category + "-" + kind
        for kind in ("destroy-return", "destroy-entry", "create-return", "create-entry")
        for category in ("program", "link")
    ]


def byte_limit(profile):
    """Only explicit 102/115/128-object profiles use the larger wire envelope."""
    return 65536 if profile in {RESOURCES, IMPORTED, EXPORTED} else 32768


def _resource_roles():
    return ["map-state", "map-threads", "map-objects", "map-counter", "map-history"] + [
        category + "-" + kind
        for kind in ("destroy-return", "destroy-entry", "create-return", "create-entry")
        for category in ("program", "link")
    ]


def _validate(declaration):
    shape(declaration, "profile boot_id namespace cgroup_id ancestor_level release objects")
    check(
        type(declaration["profile"]) is str
        and declaration["profile"] in {PROFILE, GENERATIONS, RESOURCES, IMPORTED, EXPORTED}
        and type(declaration["release"]) is bool
    )
    exported = declaration["profile"] == EXPORTED
    imported = declaration["profile"] in {IMPORTED, EXPORTED}
    resources = declaration["profile"] in {RESOURCES, IMPORTED, EXPORTED}
    resource_scopes = (
        EXPORTED_SCOPES if exported else IMPORTED_SCOPES if imported else RESOURCE_SCOPES
    )
    functions = (
        EXPORTED_FUNCTIONS if exported else IMPORTED_FUNCTIONS if imported else RESOURCE_FUNCTIONS
    )
    generations = resources or declaration["profile"] == GENERATIONS
    check(not generations or declaration["release"] is True)
    uuid(declaration["boot_id"])
    for key in ("namespace", "cgroup_id", "ancestor_level"):
        check(type(declaration[key]) is int and 0 < declaration[key] < 2**63)
    check(declaration["ancestor_level"] <= 32)
    objects = declaration["objects"]
    expected = [
        scope + "/" + role
        for scope in ("RM", "UVM")
        for role in _roles(scope == "UVM" and declaration["release"])
    ]
    if generations:
        expected += [
            scope + "/" + role for scope in ("OS", "RW") for role in _generation_roles(scope)
        ]
    if resources:
        expected += [scope + "/" + role for scope in resource_scopes for role in _resource_roles()]
    check(
        type(objects) is list
        and all(type(row) is dict for row in objects)
        and [row.get("role") for row in objects] == expected
    )
    ids: dict[str, set[int]] = {"map": set(), "program": set(), "link": set()}
    for row in objects:
        shape(row, "role object")
        info = row["object"]
        category = row["role"].split("/")[1].split("-")[0]
        shape(
            info,
            {
                "map": "kind id type key_size value_size max_entries flags",
                "program": "kind id type tag uid map_ids recursion_missed",
                "link": "kind id type program_id probe_type name cookie probe_missed",
            }[category],
        )
        check(info["kind"] == category and type(info["id"]) is int and 0 < info["id"] < 2**32)
        check(info["id"] not in ids[category])
        ids[category].add(info["id"])
        check(type(info["type"]) is int)
        if category == "map":
            check(info["type"] in {1, 2} and info["flags"] == 0)
            check(
                all(
                    type(info[k]) is int and 0 < info[k] <= (1025 if generations else 1024)
                    for k in ("key_size", "value_size", "max_entries")
                )
            )
        elif category == "program":
            check(
                info["type"] == 2
                and type(info["uid"]) is int
                and 0 <= info["uid"] < 2**32
                and info["recursion_missed"] == 0
            )
            check(
                type(info["tag"]) is str
                and len(info["tag"]) == 16
                and all(x in "0123456789abcdef" for x in info["tag"])
            )
            check(
                type(info["map_ids"]) is list
                and 1
                <= len(info["map_ids"])
                <= (
                    8
                    if imported and row["role"].split("/")[0] == "DMA"
                    else 7
                    if generations
                    and row["role"].split("/")[0]
                    in {"OS", "RW", *(resource_scopes if resources else ())}
                    else 3
                )
                and info["map_ids"] == sorted(set(info["map_ids"]))
            )
        else:
            check(info["type"] == 7 and info["probe_missed"] == 0 and info["probe_type"] in {3, 4})
            check(type(info["cookie"]) is int and 1 <= info["cookie"] <= 6)
            check(
                info["name"]
                in {
                    "os_alloc_mem",
                    "os_free_mem",
                    "uvm_va_space_create",
                    "uvm_va_space_destroy",
                    "uvm_release_deferred",
                    *({"os_alloc_rwlock", "os_free_rwlock"} if generations else set()),
                    *(
                        {name for pair in functions.values() for name in pair}
                        if resources
                        else set()
                    ),
                }
            )
    scopes = (
        ("RM", "UVM")
        + (("OS", "RW") if generations else ())
        + (resource_scopes if resources else ())
    )
    for scope in scopes:
        rows = {
            r["role"].split("/", 1)[1]: r["object"]
            for r in objects
            if r["role"].startswith(scope + "/")
        }
        if scope in {"OS", "RW"}:
            osmaps = {
                r["role"].split("/", 1)[1]: r["object"]
                for r in objects
                if r["role"].startswith("OS/map-")
            }
            maps = (
                {r["id"] for r in osmaps.values()}
                if scope == "OS"
                else {
                    rows["map-state"]["id"],
                    *[
                        osmaps[k]["id"]
                        for k in ("map-state", "map-objects", "map-history", "map-RW-threads")
                    ],
                }
            )
            required = {
                rows["map-state"]["id"],
                osmaps["map-threads" if scope == "OS" else "map-RW-threads"]["id"],
            }
        elif scope in resource_scopes:
            maps = {rows[k]["id"] for k in _resource_roles() if k.startswith("map-")}
            if scope == "DMA":
                maps |= {
                    r["object"]["id"]
                    for r in objects
                    if r["role"] in {"SP/map-objects", "CP/map-objects"}
                }
                if imported:
                    maps.add(
                        next(r["object"]["id"] for r in objects if r["role"] == "SGT/map-objects")
                    )
            if scope == "SGT":
                maps.add(
                    next(r["object"]["id"] for r in objects if r["role"] == "IMPORT/map-objects")
                )
            required = {rows["map-state"]["id"], rows["map-threads"]["id"]}
        else:
            maps = {rows[k]["id"] for k in ("map-state", "map-threads", "map-objects")}
            required = {rows["map-state"]["id"], rows["map-threads"]["id"]}
        extended = scope == "UVM" and declaration["release"]
        shapes = {
            "map-state": (2, 4, 88 if extended else 64, 1),
            "map-threads": (1, 16 if extended else 8, 16, 64),
            "map-objects": (1, 8, 40 if extended else 8, 1024),
        }
        if scope == "OS":
            shapes = {
                "map-state": (2, 4, 64, 1),
                "map-threads": (1, 8, 32, 64),
                "map-objects": (1, 8, 8, 1024),
                "map-counter": (2, 4, 8, 1),
                "map-history": (2, 4, 24, 1025),
                "map-RW-threads": (1, 8, 32, 64),
                "map-errors": (2, 4, 24, 64),
            }
        elif scope == "RW":
            shapes = {"map-state": (2, 4, 64, 1)}
        elif scope in resource_scopes:
            shapes = {
                "map-state": (2, 4, 64, 1),
                "map-threads": (1, 8, 72, 64),
                "map-objects": (1, 8, 8, 1024),
                "map-counter": (2, 4, 8, 1),
                "map-history": (2, 4, 72, 1025),
            }
        for role, expected_shape in shapes.items():
            info = rows[role]
            check(
                tuple(info[k] for k in ("type", "key_size", "value_size", "max_entries"))
                == expected_shape
            )
            check(type(info["flags"]) is int and info["flags"] == 0)
        for role, info in rows.items():
            if role.startswith("program-"):
                check(all(type(x) is int and 0 < x < 2**32 for x in info["map_ids"]))
                check(required <= set(info["map_ids"]) <= maps)
                if imported and role.startswith("program-create-") and scope in {"DMA", "SGT"}:
                    dependency = "SGT" if scope == "DMA" else "IMPORT"
                    dependency_id = next(
                        r["object"]["id"]
                        for r in objects
                        if r["role"] == dependency + "/map-objects"
                    )
                    check(dependency_id in info["map_ids"])
                check(type(info["uid"]) is int and type(info["recursion_missed"]) is int)
            if role.startswith("link-"):
                check(info["program_id"] == rows[role.replace("link-", "program-", 1)]["id"])
                check(type(info["program_id"]) is int and type(info["probe_missed"]) is int)
                operation, phase = role.removeprefix("link-").split("-")
                name = (
                    dict(zip(("create", "destroy"), functions[scope], strict=True))[operation]
                    if scope in resource_scopes
                    else (
                        {"create": "os_alloc_mem", "destroy": "os_free_mem"}
                        if scope in {"RM", "OS"}
                        else {"create": "os_alloc_rwlock", "destroy": "os_free_rwlock"}
                        if scope == "RW"
                        else {
                            "create": "uvm_va_space_create",
                            "destroy": "uvm_va_space_destroy",
                            "deferred": "uvm_release_deferred",
                        }
                    )[operation]
                )
                check(
                    info["name"] == name and info["probe_type"] == (4 if phase == "return" else 3)
                )
    return declaration


def record_id(binding, kind, value):
    check(kind in KINDS)
    return digest(dict(scope=binding, kind=kind, payload=value))


def token(binding, start):
    from gpu_platform_evidence.runtime_target_driver import V3, V4, V5, V6

    return digest(
        dict(
            profile=EXPORTED
            if start.get("observation_profile") == V6
            else IMPORTED
            if start.get("observation_profile") == V5
            else RESOURCES
            if start.get("observation_profile") == V4
            else GENERATIONS
            if start.get("observation_profile") == V3
            else PROFILE,
            binding=binding,
            start_sha256=digest(start),
        )
    )


def validate_intent(value, binding, start, deadline, records, first_anchor):
    from gpu_platform_evidence.runtime_target_driver import (
        IMPORTED_COVERAGE,
        RESOURCE_COVERAGE,
        V2,
        V3,
        V4,
        V5,
        V6,
        validate_capture,
    )

    shape(
        value,
        "profile target_sha256 start_sha256 capture capture_sha256 destination declaration declaration_sha256 "
        + FALSE,
    )
    check(start is not None and start.get("trace_pins_required") is True)
    check(value["profile"] == INTENT and value["target_sha256"] == binding["target_sha256"])
    check(value["start_sha256"] == digest(start) and all(value[k] is False for k in FALSE.split()))
    capture = value["capture"]
    validate_capture(
        capture,
        deadline,
        records,
        first_anchor,
        v2=start["observation_profile"] in {V2, V3, V4, V5, V6},
        generations=start["observation_profile"] in {V3, V4, V5, V6},
        resources=start["observation_profile"] in {V4, V5, V6},
        imported=start["observation_profile"] in {V5, V6},
        exported=start["observation_profile"] == V6,
    )
    check(value["capture_sha256"] == digest(capture))
    check(all(capture[k] == v for k, v in start["identity"].items()))
    destination = value["destination"]
    shape(destination, "directory directory_pin token")
    path = destination["directory"]
    check(type(path) is str and path.startswith("/") and "\x00" not in path and len(path) <= 4096)
    check(all(p not in {"", ".", ".."} for p in path.split("/")[1:]))
    directory = destination["directory_pin"]
    shape(directory, "device inode owner mode")
    check(all(type(x) is int and 0 <= x < 2**64 for x in directory.values()))
    check(directory["inode"] > 0 and directory["mode"] == 0o40700)
    check(destination["token"] == token(binding, start))
    declaration = _validate(value["declaration"])
    check(value["declaration_sha256"] == digest(declaration))
    check(declaration["boot_id"] == binding["boot_id"])
    check(declaration["cgroup_id"] == capture["cgroup"]["inode"])
    check(declaration["ancestor_level"] == capture["ancestor_level"])
    check(declaration["release"] == (start["observation_profile"] in {V2, V3, V4, V5, V6}))
    check(
        declaration["profile"]
        == (
            EXPORTED
            if start["observation_profile"] == V6
            else IMPORTED
            if start["observation_profile"] == V5
            else RESOURCES
            if start["observation_profile"] == V4
            else GENERATIONS
            if start["observation_profile"] == V3
            else PROFILE
        )
    )
    objects = {r["role"]: r["object"] for r in declaration["objects"]}
    coverage: tuple[tuple[str, str], ...] = (("RM", "RM_coverage"), ("UVM", "UVM_coverage"))
    if start["observation_profile"] in {V3, V4, V5, V6}:
        coverage += (("OS", "generation_OS_coverage"), ("RW", "generation_RW_coverage"))
    if start["observation_profile"] in {V4, V5, V6}:
        scopes = IMPORTED_SCOPES if start["observation_profile"] in {V5, V6} else RESOURCE_SCOPES
        fields = (
            IMPORTED_COVERAGE if start["observation_profile"] in {V5, V6} else RESOURCE_COVERAGE
        )
        coverage += tuple(zip(scopes, fields.split(), strict=True))
    if start["observation_profile"] == V6:
        coverage += (("EXPORT", "export_private_coverage"),)
    for scope, field in coverage:
        for row in capture[field]:
            program = objects[scope + "/program-" + row["kind"]]
            link = objects[scope + "/link-" + row["kind"]]
            check(
                (program["id"], program["tag"], link["id"])
                == (row["program_id"], row["program_tag"], row["link_id"])
            )
    check(len(canonical(value)) <= byte_limit(declaration["profile"]))


def validate_receipt(receipt, intent):
    shape(
        receipt,
        "profile directory directory_pin token declaration declaration_sha256 pins " + FALSE,
    )
    check(
        receipt["profile"] == intent["declaration"]["profile"]
        and all(receipt[k] is False for k in FALSE.split())
    )
    check(all(receipt[k] == v for k, v in intent["destination"].items()))
    check(
        receipt["declaration"] == intent["declaration"]
        and receipt["declaration_sha256"] == intent["declaration_sha256"]
    )
    rows = receipt["pins"]
    check(type(rows) is list and all(type(r) is dict for r in rows))
    check([r.get("role") for r in rows] == [r["role"] for r in intent["declaration"]["objects"]])
    seen = set()
    for row in rows:
        shape(row, "role file")
        f = row["file"]
        shape(f, "device inode owner mode links size mtime_ns ctime_ns")
        check(all(type(x) is int and 0 <= x < 2**64 for x in f.values()))
        check(
            f["device"] == receipt["directory_pin"]["device"]
            and f["owner"] == receipt["directory_pin"]["owner"]
        )
        check(f["inode"] > 0 and f["mode"] == 0o100600 and f["links"] == 1 and f["size"] == 0)
        check(f["inode"] not in seen)
        seen.add(f["inode"])
    check(len(canonical(receipt)) <= byte_limit(receipt["profile"]))


def validate_known(value, binding, intent):
    shape(value, "profile target_sha256 intent_sha256 receipt " + FALSE)
    check(intent is not None and value["profile"] == KNOWN)
    check(
        value["target_sha256"] == binding["target_sha256"]
        and value["intent_sha256"] == digest(intent)
    )
    check(all(value[k] is False for k in FALSE.split()))
    validate_receipt(value["receipt"], intent)
