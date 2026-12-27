"""SmartFleetRadar v3.1 — Full 85-Node Bodhi Discovery, 5 Sub-Ecosystems & Live Telemetry.

Zero external dependencies (Python 3.14 stdlib only).
"""

from __future__ import annotations

import json
import re
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from typing import Any


def _parse_iso_ts(iso_str: str | None) -> float | None:
    if not iso_str or not isinstance(iso_str, str):
        return None
    try:
        cleaned = iso_str.strip()
        if cleaned.endswith("Z"):
            cleaned = cleaned[:-1] + "+00:00"
        return datetime.fromisoformat(cleaned).astimezone(timezone.utc).timestamp()
    except Exception:
        return None


class SmartFleetRadar:
    """Discovers all 5 Bodhi sub-ecosystems (85+ repos) and probes live CI + synapse telemetry."""

    # Prefix/token-based Bodhi lineage clans
    ECOSYSTEM_CLANS: tuple[str, ...] = (
        "contract",
        "atlas",
        "homeostasis",
        "genome",
        "metal",
        "sieu-xor",
        "nexus",
        "cortex",
        "neuron",
        "vault",
        "refinery",
        "forge",
        "distill",
        "golem",
        "oracle",
        "retina",
        "cochlea",
        "tactile",
        "olfactory",
        "motor",
        "thalamus",
        "seed",
        "monad",
        "shunya",
        "wpesetd",
    )

    # Exact-match Software Factory station names (prevents short words like 'on'/'tag' matching unrelated repos)
    FACTORY_EXACT_NAMES: frozenset[str] = frozenset({
        "storage",
        "console",
        "medicine",
        "investigation",
        "choice",
        "open",
        "open-code",
        "open-file",
        "open-dir",
        "open-tree",
        "review",
        "manifest",
        "switch",
        "capsule",
        "pilot",
        "verify",
        "signal",
        "rollback",
        "seal",
        "monitor",
        "quarantine",
        "clean",
        "on",
        "release",
        "testing",
        "cover",
        "ecosystem-explorer",
        "tag",
    })

    ECOSYSTEM_TOPICS: frozenset[str] = frozenset({"bodhi-synapse", "bodhi-ai", "bodhi-mesh"})

    SUB_ECOSYSTEM_LABELS: dict[str, str] = {
        "P1_CONSTITUTION_CONTROL": "Phân hệ 1: Hiến pháp, Bộ gen & Chỉ huy Chủ quyền",
        "P2_SOFTWARE_FACTORY": "Phân hệ 2: Nhà máy Phần mềm Tự trị (28 Trạm)",
        "P3_INDUSTRIAL_PIPELINE": "Phân hệ 3: Chuỗi Công nghiệp Tri thức & Tính toán",
        "P4_NEXUS_CONSTELLATION": "Phân hệ 4: Chòm sao Nexus & Kinh tế Bảo trợ",
        "P5_SENSORY_SWARM_CORE": "Phân hệ 5: Giác quan, Bầy Nơ-ron & Lõi Tối giản",
    }

    KNOWN_CORE_FLEET: tuple[str, ...] = (
        "contract",
        "atlas",
        "homeostasis",
        "genome",
        "metal",
        "sieu-xor-node",
        "storage",
        "console",
        "tag",
        "open",
        "nexus-08",
        "nexus-14",
        "vault",
        "refinery",
        "forge",
        "distill",
        "golem",
        "oracle",
        "cortex",
        "neuron",
        "retina",
        "olfactory",
        "seed",
        "monad",
        "shunya",
    )

    SHADOW_SIGNATURES: tuple[str, ...] = (
        "bodhi.cortex.v1",
        "bodhi.contract.v1",
        "bodhi.atlas.v2",
        "bodhi.atlas.v3",
    )

    # Active nodes expected to tick on 4h–6h cron schedules vs on-demand factory/reference nodes
    ON_DEMAND_REPOS: frozenset[str] = FACTORY_EXACT_NAMES - {"tag"} | {"wpesetd-ai"}

    @classmethod
    def is_ecosystem_repo(cls, name: str, topics: list[str] | None = None) -> bool:
        """Returns True if repo belongs to any of the 5 Bodhi sub-ecosystems."""
        if topics:
            lowered_topics = {str(t).lower() for t in topics}
            if lowered_topics & cls.ECOSYSTEM_TOPICS:
                return True
        clean = name.lower().replace("_", "-")
        if clean in cls.FACTORY_EXACT_NAMES or clean.startswith("open-"):
            return True
        tokens = [tok for tok in clean.split("-") if tok]
        for clan in cls.ECOSYSTEM_CLANS:
            if (
                clean == clan
                or clean.startswith(f"{clan}-")
                or re.match(rf"^{re.escape(clan)}\d", clean)
                or ("-" not in clan and clan in tokens)
            ):
                return True
        return False

    @classmethod
    def classify_sub_ecosystem(cls, name: str) -> str:
        """Maps a Bodhi repository to its canonical sub-ecosystem P1..P5."""
        clean = name.lower().replace("_", "-")
        if clean in cls.FACTORY_EXACT_NAMES or clean.startswith("open-"):
            return "P2_SOFTWARE_FACTORY"
        if clean == "nexus" or clean.startswith("nexus-"):
            return "P4_NEXUS_CONSTELLATION"
        if any(clean == p or clean.startswith(f"{p}-") for p in ("contract", "atlas", "homeostasis", "genome", "metal", "sieu-xor")):
            return "P1_CONSTITUTION_CONTROL"
        if any(clean == p or clean.startswith(f"{p}-") for p in ("vault", "refinery", "forge", "distill", "golem", "oracle", "cortex")):
            return "P3_INDUSTRIAL_PIPELINE"
        return "P5_SENSORY_SWARM_CORE"

    @classmethod
    def get_node_mode(cls, name: str) -> str:
        """Returns 'on_demand' for factory/reference stations or 'scheduled' for cron-driven nodes."""
        clean = name.lower().replace("_", "-")
        if clean in cls.ON_DEMAND_REPOS or clean.startswith("open-"):
            return "on_demand"
        return "scheduled"

    @classmethod
    def _build_headers(cls, token: str | None = None, user_agent: str = "Atlas-Smart-Radar/3.1") -> dict[str, str]:
        headers = {
            "User-Agent": user_agent,
            "Accept": "application/vnd.github+json",
        }
        if token:
            headers["Authorization"] = f"Bearer {token}"
        return headers

    @classmethod
    def _http_get_json(
        cls,
        url: str,
        headers: dict[str, str],
        timeout: float = 5.0,
    ) -> tuple[int, Any, dict[str, str]]:
        req = urllib.request.Request(url, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                raw = resp.read().decode("utf-8")
                resp_headers = {k.lower(): v for k, v in resp.headers.items()}
                return resp.status, json.loads(raw), resp_headers
        except urllib.error.HTTPError as exc:
            resp_headers = {k.lower(): v for k, v in exc.headers.items()} if exc.headers else {}
            return exc.code, None, resp_headers
        except Exception:
            return 0, None, {}

    @classmethod
    def scan_ecosystem_fleet(
        cls,
        owner: str = "100048777766367",
        token: str | None = None,
        max_pages: int = 5,
    ) -> tuple[list[dict[str, Any]], dict[str, Any]]:
        """Paginated scan of all non-archived Bodhi ecosystem repos for `owner`."""
        headers = cls._build_headers(token=token)
        fleet: list[dict[str, Any]] = []
        rate_info: dict[str, Any] = {"remaining": None, "limit": None, "source": "github_api"}

        for page in range(1, max_pages + 1):
            url = f"https://api.github.com/users/{urllib.parse.quote(owner)}/repos?per_page=100&page={page}&type=owner"
            status, payload, resp_headers = cls._http_get_json(url, headers=headers, timeout=6.0)
            if "x-ratelimit-remaining" in resp_headers:
                try:
                    rate_info["remaining"] = int(resp_headers["x-ratelimit-remaining"])
                    rate_info["limit"] = int(resp_headers.get("x-ratelimit-limit", "0"))
                except ValueError:
                    pass
            if status != 200 or not isinstance(payload, list):
                if page == 1:
                    print(f"⚠️ [RADAR THÔNG BÁO]: Không thể gọi GitHub API (HTTP {status}), chuyển sang danh bạ dự phòng.")
                break
            for r in payload:
                if r.get("archived", False):
                    continue
                topics = r.get("topics") or []
                if cls.is_ecosystem_repo(r["name"], topics=topics):
                    fleet.append({
                        "name": r["name"],
                        "sub_ecosystem": cls.classify_sub_ecosystem(r["name"]),
                        "mode": cls.get_node_mode(r["name"]),
                        "branch": r.get("default_branch", "main"),
                        "updated": r.get("updated_at", "Active"),
                        "pushed_at": r.get("pushed_at") or r.get("updated_at", ""),
                        "forks": int(r.get("forks_count", 0)),
                        "topics": topics,
                        "private": bool(r.get("private", False)),
                    })
            if len(payload) < 100:
                break

        if not fleet:
            rate_info["source"] = "fallback_core_roster"
            for name in cls.KNOWN_CORE_FLEET:
                fleet.append({
                    "name": name,
                    "sub_ecosystem": cls.classify_sub_ecosystem(name),
                    "mode": cls.get_node_mode(name),
                    "branch": "main",
                    "updated": "Live-Mesh",
                    "pushed_at": "",
                    "forks": 0,
                    "topics": [],
                    "private": False,
                })

        return fleet, rate_info

    @classmethod
    def scan_targeted_fleet(cls, owner: str = "100048777766367", token: str | None = None) -> list[dict[str, Any]]:
        """Backwards-compatible alias returning just the fleet list."""
        fleet, _ = cls.scan_ecosystem_fleet(owner=owner, token=token)
        return fleet

    @classmethod
    def probe_node_telemetry(
        cls,
        owner: str,
        node: dict[str, Any],
        token: str | None = None,
        now_ts: float | None = None,
        ttl_hours: float = 6.5,
        grace_hours: float = 72.0,
        allow_api_probes: bool = True,
        self_repo_name: str | None = None,
    ) -> dict[str, Any]:
        """Collects live Actions run health and synapse_forward.json state for a single node."""
        now = now_ts if now_ts is not None else datetime.now(timezone.utc).timestamp()
        name = node["name"]
        is_self = bool(self_repo_name and name.lower() == self_repo_name.lower())
        branch = node.get("branch", "main")
        mode = node.get("mode") or cls.get_node_mode(name)
        enriched = dict(node)
        enriched["sub_ecosystem"] = node.get("sub_ecosystem") or cls.classify_sub_ecosystem(name)
        enriched["mode"] = mode

        # 1. Fetch synapse_forward.json via raw.githubusercontent.com (0 REST quota for public repos)
        synapse_data: dict[str, Any] | None = None
        if not node.get("private", False):
            raw_url = f"https://raw.githubusercontent.com/{owner}/{name}/{branch}/synapse_forward.json"
            s_code, s_payload, _ = cls._http_get_json(
                raw_url,
                headers={"User-Agent": "Atlas-Synapse-Probe/3.1"},
                timeout=4.0,
            )
            if s_code == 200 and isinstance(s_payload, dict):
                synapse_data = s_payload

        enriched["has_synapse"] = synapse_data is not None
        enriched["synapse_contract"] = (synapse_data or {}).get("contract")
        enriched["synapse_cid"] = (synapse_data or {}).get("cid")
        enriched["synapse_epoch"] = (synapse_data or {}).get("epoch")

        # 2. Query latest GitHub Actions runs for live CI status
        ci_state = "unknown"
        ci_workflow = None
        ci_run_url = None
        ci_updated_at = None
        consecutive_failures = 0
        rate_remaining: int | None = None

        if allow_api_probes:
            runs_url = f"https://api.github.com/repos/{owner}/{name}/actions/runs?per_page=3"
            r_code, r_payload, r_headers = cls._http_get_json(
                runs_url,
                headers=cls._build_headers(token=token, user_agent="Atlas-CI-Probe/3.1"),
                timeout=5.0,
            )
            if "x-ratelimit-remaining" in r_headers:
                try:
                    rate_remaining = int(r_headers["x-ratelimit-remaining"])
                except ValueError:
                    pass
            if r_code == 200 and isinstance(r_payload, dict):
                runs = r_payload.get("workflow_runs") or []
                if not runs:
                    ci_state = "none"
                else:
                    latest = runs[0]
                    ci_workflow = latest.get("name")
                    ci_run_url = latest.get("html_url")
                    ci_updated_at = latest.get("updated_at") or latest.get("created_at")
                    run_status = str(latest.get("status") or "").lower()
                    conclusion = str(latest.get("conclusion") or "").lower()
                    if run_status in {"queued", "in_progress", "waiting", "pending"}:
                        ci_state = run_status
                    elif conclusion == "success":
                        ci_state = "success"
                    elif conclusion in {"failure", "timed_out", "action_required"}:
                        ci_state = "failure"
                    elif conclusion in {"cancelled", "skipped", "neutral"}:
                        ci_state = conclusion
                    else:
                        ci_state = run_status or "unknown"

                    for run in runs:
                        c = str(run.get("conclusion") or "").lower()
                        if c in {"failure", "timed_out"}:
                            consecutive_failures += 1
                        elif c == "success":
                            break

        enriched["ci_state"] = ci_state
        enriched["ci_workflow"] = ci_workflow
        enriched["ci_run_url"] = ci_run_url
        enriched["ci_updated_at"] = ci_updated_at
        enriched["consecutive_failures"] = consecutive_failures
        if rate_remaining is not None:
            enriched["_rate_remaining"] = rate_remaining

        # 3. Compute freshest activity age (hours)
        if is_self:
            age_hours = 0.0
            if ci_state in {"queued", "in_progress", "waiting", "pending", "unknown"}:
                ci_state = "success"
                enriched["ci_state"] = ci_state
        else:
            timestamps = [
                ts
                for ts in (
                    _parse_iso_ts(enriched.get("pushed_at")),
                    _parse_iso_ts(enriched.get("updated")),
                    _parse_iso_ts(ci_updated_at),
                )
                if ts is not None
            ]
            if timestamps:
                freshest_ts = max(timestamps)
                age_hours = max(0.0, (now - freshest_ts) / 3600.0)
            else:
                age_hours = None

        enriched["age_hours"] = round(age_hours, 2) if age_hours is not None else None
        if mode == "on_demand":
            enriched["ttl_ok"] = True
            enriched["is_ghost"] = False
        else:
            enriched["ttl_ok"] = (age_hours is not None) and (age_hours <= ttl_hours)
            enriched["is_ghost"] = (age_hours is not None) and (age_hours > grace_hours)

        # 4. Assign real health classification
        if ci_state == "failure":
            health = "🔴 CI_FAIL"
        elif ci_state in {"queued", "in_progress", "waiting", "pending"}:
            health = "🟡 RUNNING"
        elif mode == "on_demand":
            health = "🟢 STANDBY_READY"
        elif enriched["is_ghost"]:
            health = "⚪ GHOST"
        elif age_hours is not None and age_hours > ttl_hours:
            health = "🟠 STALE_TTL"
        elif ci_state in {"success", "none"} or (age_hours is not None and age_hours <= ttl_hours):
            health = "🟢 HEALTHY"
        else:
            health = "🟡 UNKNOWN"

        enriched["health"] = health
        return enriched

    @classmethod
    def enrich_fleet_telemetry(
        cls,
        owner: str,
        fleet: list[dict[str, Any]],
        token: str | None = None,
        rate_info: dict[str, Any] | None = None,
        max_workers: int = 10,
        now_ts: float | None = None,
        self_repo_name: str | None = None,
    ) -> tuple[list[dict[str, Any]], dict[str, Any]]:
        """Probes all fleet repos concurrently while respecting GitHub rate limits."""
        now = now_ts if now_ts is not None else datetime.now(timezone.utc).timestamp()
        rate = dict(rate_info or {"remaining": None, "limit": None, "source": "github_api"})

        allow_api = True
        if rate.get("source") == "fallback_core_roster":
            allow_api = False
        elif rate.get("remaining") is not None and int(rate["remaining"]) < len(fleet) + 15:
            allow_api = False

        results: list[dict[str, Any]] = []
        with ThreadPoolExecutor(max_workers=max(1, min(max_workers, len(fleet) or 1))) as pool:
            futures = {
                pool.submit(
                    cls.probe_node_telemetry,
                    owner,
                    node,
                    token,
                    now,
                    6.5,
                    72.0,
                    allow_api,
                    self_repo_name,
                ): node["name"]
                for node in fleet
            }
            for fut in as_completed(futures):
                enriched = fut.result()
                rem = enriched.pop("_rate_remaining", None)
                if rem is not None:
                    if rate.get("remaining") is None or rem < rate["remaining"]:
                        rate["remaining"] = rem
                results.append(enriched)

        results.sort(key=lambda x: (x.get("sub_ecosystem", "Z"), x["name"]))
        return results, rate

    @classmethod
    def hunt_shadow_clones(
        cls,
        owner: str = "100048777766367",
        signatures: tuple[str, ...] | str | None = None,
        token: str | None = None,
    ) -> list[dict[str, str]]:
        """Searches GitHub code index for external forks/clones carrying Bodhi signatures."""
        if signatures is None:
            sig_list = cls.SHADOW_SIGNATURES
        elif isinstance(signatures, str):
            sig_list = (signatures,)
        else:
            sig_list = tuple(signatures)

        headers = cls._build_headers(token=token, user_agent="Atlas-Shadow-Hunter/3.1")
        seen: set[str] = set()
        shadows: list[dict[str, str]] = []
        owner_prefix = f"{owner.lower()}/"

        for sig in sig_list:
            q = urllib.parse.quote(f'"{sig}"')
            search_url = f"https://api.github.com/search/code?q={q}&per_page=20"
            status, data, _ = cls._http_get_json(search_url, headers=headers, timeout=5.0)
            if status != 200 or not isinstance(data, dict):
                continue
            for item in data.get("items", []):
                repo_info = item.get("repository", {})
                full_name = str(repo_info.get("full_name", ""))
                if not full_name or full_name.lower().startswith(owner_prefix) or full_name in seen:
                    continue
                seen.add(full_name)
                shadows.append({
                    "full_name": full_name,
                    "owner": str(repo_info.get("owner", {}).get("login", "Unknown")),
                    "signature": sig,
                })
        return shadows
