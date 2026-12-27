"""PipelineSimulator v3.0 — Real-Telemetry End-to-End Supply Chain Verifier."""

from __future__ import annotations

from typing import Any


class PipelineSimulator:
    """Evaluates real health across the core Bodhi knowledge & compute pipeline."""

    CORE_LINKS: tuple[str, ...] = (
        "contract",
        "tag",
        "storage",
        "nexus-08",
        "vault",
        "refinery",
        "forge",
        "distill",
        "golem",
        "oracle",
        "cortex",
        "atlas",
    )

    @classmethod
    def inspect_pipeline_integrity(cls, fleet: list[Any]) -> dict[str, str]:
        """Inspects each core pipeline link using live health if node dicts are provided."""
        # Backwards-compatible support for list[str]
        if fleet and isinstance(fleet[0], str):
            names = [str(n) for n in fleet]
            return {
                link: ("🟢 ONLINE" if any(link == n or n.startswith(f"{link}-") for n in names) else "⚪ STANDBY")
                for link in cls.CORE_LINKS
            }

        by_name: dict[str, dict[str, Any]] = {
            str(node.get("name", "")): node for node in fleet if isinstance(node, dict)
        }
        status_map: dict[str, str] = {}
        for link in cls.CORE_LINKS:
            matched = by_name.get(link)
            if matched is None:
                for n_name, node in by_name.items():
                    if n_name.startswith(f"{link}-"):
                        matched = node
                        break
            if matched is None:
                status_map[link] = "⚪ STANDBY (Thiếu nút)"
                continue

            health = str(matched.get("health", ""))
            ci_state = str(matched.get("ci_state", "unknown"))
            if "CI_FAIL" in health or ci_state == "failure":
                status_map[link] = "🔴 DEGRADED (Lỗi CI)"
            elif "GHOST" in health:
                status_map[link] = "⚪ GHOST (>72h im lặng)"
            elif "STALE_TTL" in health:
                status_map[link] = "🟠 STALE (Quá TTL 4h)"
            elif "RUNNING" in health:
                status_map[link] = "🟡 RUNNING"
            else:
                status_map[link] = "🟢 ONLINE"
        return status_map
