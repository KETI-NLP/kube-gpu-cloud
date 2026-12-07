"""Private cluster transports; caller bodies never choose an API origin or credential."""

import copy
import hashlib
import json
from uuid import UUID

from gpu_platform_contracts.serving_gateway import serving_route
from gpu_platform_contracts.serving_placements import ServingPlacementProfile

from gpu_platform.adapters.lws_runtime import LwsHTTPS
from gpu_platform.adapters.object_provider import private_read
from gpu_platform.adapters.user_lws_runtime import UserLwsRuntime, digest
from gpu_platform.domain.models import Problem


class UserServingCatalog:
    def __init__(
        self, transports, engine_configs=None, *, uow=None, placements=None, engine_trust=None
    ):
        self.uow = uow
        self.control_binding = None
        self.transports = dict(transports)
        self.engine_configs = copy.deepcopy(engine_configs or {})
        self.engine_trust = copy.deepcopy(engine_trust or {})
        self.engines = {}
        self._placements: dict[str, dict] = {}
        for value in placements or []:
            profile = ServingPlacementProfile.model_validate(value)
            identity = str(profile.profile_id)
            if identity in self._placements:
                raise ValueError("ambiguous placement profile")
            self._placements[identity] = profile.model_dump(mode="json")

    @classmethod
    def load(cls, path, *, uow=None):
        values = json.loads(private_read(path, 65536))
        if (
            not {"contract", "clusters"}
            <= set(values)
            <= {"contract", "clusters", "engines", "placements", "engine_trust"}
            or values["contract"] != "user-serving-transports-v1"
        ):
            raise ValueError("explicit user serving transport contract required")
        transports = {}
        try:
            for v in values["clusters"]:
                if set(v) != {"cluster_uid", "server", "ca_file", "ca_sha256", "token_file"}:
                    raise ValueError("invalid serving transport fields")
                uid = str(UUID(v["cluster_uid"]))
                if uid in transports:
                    raise ValueError("ambiguous cluster transport")
                transports[uid] = LwsHTTPS(
                    v["server"], v["ca_file"], v["ca_sha256"], v["token_file"]
                )
            configs = {}
            for cfg in values.get("engines", []):
                profile = str(UUID(cfg["profile_id"]))
                if profile in configs:
                    raise ValueError("ambiguous engine profile")
                configs[profile] = cfg
            trust = {}
            for item in values.get("engine_trust", []):
                if set(item) != {"ca_sha256", "ca_file"} or item["ca_sha256"] in trust:
                    raise ValueError("invalid or ambiguous engine trust anchor")
                trust[item["ca_sha256"]] = item["ca_file"]
            return cls(
                transports,
                configs,
                uow=uow,
                placements=values.get("placements"),
                engine_trust=trust,
            )
        except Exception:
            for api in transports.values():
                api.close()
            raise

    def placement(self, profile_id, deployment, draft, policy):
        from gpu_platform.adapters.user_serving_placement import resolve_placement

        profile = self._placements.get(str(profile_id))
        if profile is None:
            raise Problem("UserServingPlacementUnavailable", 503, "승인된 실행 위치가 없습니다.")
        return resolve_placement(self.transports, profile, deployment, draft, policy)

    def placement_stamp(self, profile):
        cluster = str(profile["runtime"]["cluster_uid"])
        api = self.transports.get(cluster)
        if api is None:
            raise Problem(
                "UserServingCatalogUnavailable", 503, "고정 cluster transport가 없습니다."
            )
        gateway = profile.get("gateway")
        if gateway and gateway["contract"] in {
            "user-serving-control-gateway-binding-v1",
            "user-serving-control-gateway-binding-v2",
        }:
            if gateway != self.control_binding:
                raise Problem(
                    "UserServingPlacementCatalogChanged",
                    409,
                    "로컬 control gateway 승인이 다릅니다.",
                )
        try:
            descriptor = {
                "cluster_uid": cluster,
                "server": str(api.http.base_url),
                "ca_sha256": api.ca_sha256,
                "control_binding": self.control_binding,
            }
        except AttributeError:
            raise Problem(
                "UserServingCatalogUnavailable", 503, "transport 신원 descriptor가 없습니다."
            ) from None
        return digest(descriptor)

    def registered_placement(self, record, deployment, draft, policy):
        from gpu_platform.adapters.user_serving_placement import resolve_placement

        profile = record["profile"]
        if self.placement_stamp(profile) != record["catalog_sha256"]:
            raise Problem(
                "UserServingPlacementCatalogChanged", 409, "승인한 transport catalog와 다릅니다."
            )
        result = resolve_placement(self.transports, profile, deployment, draft, policy)
        if self.placement_stamp(profile) != record["catalog_sha256"]:
            raise Problem(
                "UserServingPlacementCatalogChanged",
                409,
                "조회 중 transport catalog가 변경되었습니다.",
            )
        return result

    def resolve(self, route, group):
        r = serving_route(route)
        api = self.transports.get(group["binding"]["cluster_uid"])
        if api is None:
            raise Problem(
                "UserServingCatalogUnavailable", 503, "해당 cluster의 고정 transport가 없습니다."
            )
        runtime = UserLwsRuntime(api, r)
        runtime.bound(group, launch=False)
        return runtime

    def engine_profile_stamp(self, profile):
        ca_file = self.engine_trust.get(profile["ca_sha256"])
        if ca_file is None:
            raise Problem(
                "UserServingEngineTrustUnavailable", 503, "승인된 로컬 CA 신뢰 앵커가 없습니다."
            )
        ca = private_read(ca_file, 65536, private=False)
        if hashlib.sha256(ca).hexdigest() != profile["ca_sha256"]:
            raise Problem(
                "UserServingEngineTrustChanged", 409, "로컬 CA 신뢰 앵커가 변경되었습니다."
            )
        return digest({"ca_file": ca_file, "ca_sha256": profile["ca_sha256"]})

    def engine(self, profile_id, group):
        from gpu_platform.adapters.user_gateway import UserHTTPSBackend, UserLeaderWitness
        from gpu_platform.adapters.user_lws_runtime import digest

        gateway = group["binding"].get("user_gateway")
        if gateway and gateway["contract"] in {
            "user-serving-control-gateway-binding-v1",
            "user-serving-control-gateway-binding-v2",
        }:
            if self.control_binding != gateway:
                raise ValueError("engine gateway differs from locally approved control binding")
        record = None
        if self.uow is not None:
            with self.uow() as u:
                record = u.serving_engine_profiles.any_latest(profile_id)
                if record is not None:
                    if (str(record["tenant_id"]), str(record["project_id"])) != (
                        str(group["tenant_id"]),
                        str(group["project_id"]),
                    ):
                        raise Problem("NotFound", 404, "현재 프로젝트의 engine profile이 없습니다.")
                    u.serving_engine_profiles.active(record, u.credit_management.now())
        if record is None:
            config = self.engine_configs[profile_id]
            if any(
                config[k] != str(group[g]) for k, g in (("group_id", "id"), ("lws_uid", "lws_uid"))
            ):
                raise ValueError("engine profile/group mismatch")
            cache_key = "legacy:" + profile_id
            generation = profile_sha = None
        else:
            profile = record["profile"]
            if self.engine_profile_stamp(profile) != record["catalog_sha256"]:
                raise Problem(
                    "UserServingEngineTrustChanged",
                    409,
                    "승인된 engine 신뢰 catalog가 변경되었습니다.",
                )
            config = {
                "profile_id": profile_id,
                "group_id": str(group["id"]),
                "lws_uid": str(group["lws_uid"]),
                "server": profile["server"],
                "path": profile["path"],
                "ca_file": self.engine_trust[profile["ca_sha256"]],
                "ca_sha256": profile["ca_sha256"],
            }
            if profile.get("tls_server_name") is not None:
                config["tls_server_name"] = profile["tls_server_name"]
            if profile.get("readiness_path") is not None:
                config["readiness_path"] = profile["readiness_path"]
            cache_key = ":".join(
                (
                    "registered",
                    str(record["id"]),
                    str(group["id"]),
                    str(group["lws_uid"]),
                )
            )
            generation = record["generation"]
            profile_sha = record["profile_sha256"]
        if cache_key not in self.engines:
            graph = UserLeaderWitness(self.transports[group["binding"]["cluster_uid"]])

            def prove(current):
                if self.uow is not None:
                    with self.uow() as u:
                        placement = u.serving_placements.active_for_group(
                            current, u.credit_management.now()
                        )
                        if (
                            placement
                            and self.placement_stamp(placement["profile"])
                            != placement["catalog_sha256"]
                        ):
                            raise Problem(
                                "UserServingPlacementCatalogChanged",
                                409,
                                "호출할 transport 승인이 변경되었습니다.",
                            )
                if "user_gateway" in current["binding"]:
                    if self.uow is None:
                        raise ValueError("gateway requires a current registered route reader")
                    with self.uow() as u:
                        row = u.user_serving_routes.latest(current["tenant_id"], current["id"])
                        u.user_serving_routes.active(row, u.credit_management.now())
                    self.resolve(row["route"], current).check_current(current)
                if self.uow is None:
                    return graph(current)
                # Freshness is judged by the database, which may be slightly behind
                # the gateway host. Timestamp before graph reads on that same clock;
                # do not hold a transaction during I/O or refresh stale observations.
                with self.uow() as u:
                    observed_at = u.credit_management.now()
                observed = graph(current)
                return {**observed, "observed_at": observed_at.isoformat()}

            self.engines[cache_key] = UserHTTPSBackend(config, prove)
        if self.engines[cache_key].config != config:
            raise ValueError("cached engine configuration changed; restart required")
        descriptor = {
            "contract": "user-serving-json-backend-v1",
            "profile_id": profile_id,
            "group_id": str(group["id"]),
            "lws_uid": str(group["lws_uid"]),
            "cluster_uid": group["binding"]["cluster_uid"],
            "namespace_uid": group["binding"]["namespace_uid"],
            "configuration_sha256": digest(config),
            "audience": "gpu-platform:serving-invocation:v1",
        }
        if generation is not None:
            descriptor.update(profile_generation=generation, profile_sha256=profile_sha)
        return descriptor, self.engines[cache_key]

    def close(self):
        for engine in self.engines.values():
            engine.close()
        for api in self.transports.values():
            api.close()


class RegisteredUserLwsRuntime:
    def __init__(self, uow, catalog):
        self.uow, self.catalog = uow, catalog

    def resolve(self, group, *, launch=False):
        with self.uow() as u:
            route = u.user_serving_routes.latest(group["tenant_id"], group["id"])
            if route is None:
                raise Problem("UserServingRouteInactive", 409, "등록된 실행 경로가 필요합니다.")
            if launch:
                placement = u.serving_placements.active_for_group(group, u.credit_management.now())
                if (
                    placement
                    and self.catalog.placement_stamp(placement["profile"])
                    != placement["catalog_sha256"]
                ):
                    raise Problem(
                        "UserServingPlacementCatalogChanged",
                        409,
                        "실행 승인 transport가 변경되었습니다.",
                    )
                u.user_serving_routes.active(route, u.credit_management.now())
                started = u.user_serving_routes.started(group["id"])
                if started is None or started["route_id"] != route["id"]:
                    raise Problem(
                        "UserServingStartRequired", 409, "사용자의 명시적인 시작 요청이 필요합니다."
                    )
            return self.catalog.resolve(route["route"], group)

    def check(self, group):
        return self.resolve(group, launch=True).check(group)

    def create(self, group):
        return self.resolve(group, launch=True).create(group)

    def delete(self, group):
        return self.resolve(group).delete(group)

    def observe_delete_absence(self, group):
        return self.resolve(group).observe_delete_absence(group)

    def observe(self, group):
        return self.resolve(group).observe(group)

    def health(self, group):
        from gpu_platform.adapters.user_gateway import UserLeaderWitness

        with self.uow() as u:
            approval = u.serving_placements.active_for_group(group, u.credit_management.now())
            if (
                approval
                and self.catalog.placement_stamp(approval["profile"]) != approval["catalog_sha256"]
            ):
                raise Problem(
                    "UserServingPlacementCatalogChanged", 409, "현재 transport 승인이 다릅니다."
                )
        runtime = self.resolve(group)
        runtime.check_current(group)
        observed = runtime.observe(group)
        if observed["state"] == "GroupReady":
            proof = UserLeaderWitness(runtime.api)(group)
            if set(proof["pod_uids"]) != set(observed["pod_uids"]):
                raise Problem(
                    "UserServingWitnessChanged", 409, "관측 중 rank 신원이 변경되었습니다."
                )
        return observed
