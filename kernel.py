"""Bodhi-Atlas Kernel v3.1 — Full 85-Node Real Homeostasis, 6-Phase Circadian Clock & Monotonic Ratchet."""

from __future__ import annotations

import hashlib
import json
import os
import re
import statistics
import time
from datetime import datetime, timezone
from typing import Any

from simulator.fleet_radar import SmartFleetRadar
from simulator.pipeline_simulator import PipelineSimulator

# ==============================================================================
# 1. BẢN ĐỒ ADN TỰ ĐẺ THỂ XÁC ATLAS (EMBRYONIC BLUEPRINTS)
# ==============================================================================
ATLAS_BLUEPRINTS: dict[str, str] = {
    "contract.json": json.dumps({
        "contract_id": "bodhi.atlas.v3.1",
        "genesis_root": "100048777766367/contract",
        "derived_node": "100048777766367/atlas",
        "role": "SUPREME_HOMEOSTASIS_COMMAND_RADAR",
        "rules": {
            "zero_pii": True,
            "whitelist_filtering": True,
            "five_sub_ecosystems_full_scan": True,
            "circadian_phase_6_minute_55": True,
            "monotonic_high_water_mark_ratchet": True,
            "live_telemetry_probes": True,
            "audit_12_edge_cases": True,
            "frontpage_live_dashboard": True,
        },
    }, indent=4),
    "Dockerfile": """FROM python:3.14-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
COPY . .
CMD ["python", "kernel.py"]
""",
    "simulator/__init__.py": "# Atlas Simulator & Live Telemetry Package\n",
    "synapses/state.json": json.dumps({"generation_epoch": 1, "status": "atlas_running"}, indent=4),
}

PII_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"\bghp_[A-Za-z0-9]{20,}\b"),
    re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}\b"),
    re.compile(r"\bsk-[A-Za-z0-9]{20,}\b"),
    re.compile(r"-----BEGIN [A-Z ]+ PRIVATE KEY-----"),
    re.compile(r"\b[A-Za-z0-9._%+-]+@(?!atlas\.command|bodhi\.node|neuron\.node|swarm\.node|forge\.foundry|cortex\.mesh|users\.noreply\.github\.com)[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"),
)

# ==============================================================================
# 2. BỘ KIỂM TOÁN 12 NGOẠI LỆ NỘI MÔ THỰC (LIVE HOMEOSTASIS AUDITOR v3.1)
# ==============================================================================
class HomeostasisAuditor:
    """Evaluates all 12 Bodhi Homeostasis Laws across Active Scheduled + On-Demand Factory fleets."""

    @staticmethod
    def _score_of(level: str) -> float:
        if level == "PASS":
            return 1.0
        if level == "WARN":
            return 0.5
        return 0.0

    @classmethod
    def audit_12_cases(
        cls,
        fleet_nodes: list[dict[str, Any]],
        shadow_clones: list[dict[str, Any]],
        prev_fleet_map: dict[str, dict[str, Any]] | None = None,
        pipeline_map: dict[str, str] | None = None,
        rate_info: dict[str, Any] | None = None,
        elapsed_sec: float = 0.0,
    ) -> tuple[list[dict[str, Any]], float, dict[str, Any]]:
        prev_map = prev_fleet_map or {}
        pipeline = pipeline_map or {}
        rate = rate_info or {}
        total = max(len(fleet_nodes), 1)

        scheduled_nodes = [n for n in fleet_nodes if n.get("mode", "scheduled") == "scheduled"]
        on_demand_nodes = [n for n in fleet_nodes if n.get("mode") == "on_demand"]
        sched_total = max(len(scheduled_nodes), 1)

        failing_nodes = [n for n in fleet_nodes if n.get("ci_state") == "failure"]
        ghost_nodes = [n for n in scheduled_nodes if n.get("is_ghost")]
        ttl_fresh_nodes = [n for n in scheduled_nodes if n.get("ttl_ok")]
        synapse_nodes = [n for n in scheduled_nodes if n.get("has_synapse")]

        # Case 1: Ghost Nodes (>72h grace period among scheduled nodes)
        if not ghost_nodes:
            c1_level, c1_status = "PASS", "🟢 AN TOÀN"
            c1_desc = f"0/{len(scheduled_nodes)} nút cron vượt ngưỡng ân hạn 72h"
        elif len(ghost_nodes) <= max(3, int(sched_total * 0.15)):
            c1_level, c1_status = "WARN", "🟡 CẢNH BÁO"
            c1_desc = f"{len(ghost_nodes)}/{len(scheduled_nodes)} nút ngủ đông (>72h): {', '.join(n['name'] for n in ghost_nodes[:4])}"
        else:
            c1_level, c1_status = "FAIL", "🔴 BÁO ĐỘNG"
            c1_desc = f"{len(ghost_nodes)}/{len(scheduled_nodes)} nút ma (>72h không hoạt động)"

        # Case 2: Lazarus Revival (recovered from GHOST or CI_FAIL since previous epoch)
        lazarus_nodes: list[str] = []
        for n in fleet_nodes:
            prev = prev_map.get(n["name"])
            if not prev:
                continue
            prev_unhealthy = prev.get("is_ghost") or prev.get("ci_state") == "failure"
            now_healthy = (not n.get("is_ghost")) and n.get("ci_state") in {"success", "none"}
            if prev_unhealthy and now_healthy:
                lazarus_nodes.append(n["name"])
        c2_level, c2_status = "PASS", "🟢 AN TOÀN"
        c2_desc = (
            f"Đã cấp chứng chỉ hồi sinh cho {len(lazarus_nodes)} nút: {', '.join(lazarus_nodes[:4])}"
            if lazarus_nodes
            else "Sẵn sàng cấp chứng chỉ hồi sinh (0 nút vừa phục hồi)"
        )

        # Case 3: Shadow Clones
        if not shadow_clones:
            c3_level, c3_status = "PASS", "🟢 KIỂM SOÁT"
            c3_desc = "Phát hiện 0 shadow clones bên ngoài tài khoản"
        else:
            c3_level, c3_status = "WARN", "🟡 THEO DÕI"
            c3_desc = f"Phát hiện {len(shadow_clones)} bản sao ngoài hệ sinh thái"

        # Case 4: Ore Starvation / Delta-CID Valve
        cid_nodes = [n for n in fleet_nodes if n.get("synapse_cid")]
        delta_changed = 0
        for n in cid_nodes:
            prev_cid = prev_map.get(n["name"], {}).get("synapse_cid")
            if prev_cid and prev_cid != n.get("synapse_cid"):
                delta_changed += 1
        if cid_nodes:
            c4_level, c4_status = "PASS", "🟢 AN TOÀN"
            c4_desc = f"{len(cid_nodes)} nút có CID hợp lệ ({delta_changed} nút biến thiên Delta-CID)"
        else:
            c4_level, c4_status = "WARN", "🟡 CẢNH BÁO"
            c4_desc = "Chưa thu thập được synapse_forward.json CID"

        # Case 5: Byzantine Outliers (MAD > 3σ on scheduled node ages + CI failure check)
        ages = [float(n["age_hours"]) for n in scheduled_nodes if n.get("age_hours") is not None]
        byzantine_outliers: list[str] = []
        if len(ages) >= 5:
            med = statistics.median(ages)
            abs_devs = [abs(a - med) for a in ages]
            mad = statistics.median(abs_devs) or 1.0
            for n in scheduled_nodes:
                a = n.get("age_hours")
                if a is not None and abs(float(a) - med) > 3.0 * 1.4826 * mad and float(a) > 72.0:
                    byzantine_outliers.append(n["name"])
        if not failing_nodes and not byzantine_outliers:
            c5_level, c5_status = "PASS", "🟢 AN TOÀN"
            c5_desc = "0 nút dị biệt Byzantine (MAD <= 3σ, 0 CI fail)"
        elif failing_nodes:
            c5_level = "FAIL" if len(failing_nodes) > max(2, int(total * 0.10)) else "WARN"
            c5_status = "🔴 BÁO ĐỘNG" if c5_level == "FAIL" else "🟡 CẢNH BÁO"
            c5_desc = f"{len(failing_nodes)} nút lỗi CI ({', '.join(n['name'] for n in failing_nodes[:4])}); {len(byzantine_outliers)} ngoại lai MAD"
        else:
            c5_level, c5_status = "WARN", "🟡 CẢNH BÁO"
            c5_desc = f"{len(byzantine_outliers)} nút ngoại lai thời gian (MAD > 3σ)"

        # Case 6: Zero-PII / Clean Room scan on telemetry payloads
        serialized_blob = json.dumps(fleet_nodes, ensure_ascii=False)
        pii_hits = sum(len(pat.findall(serialized_blob)) for pat in PII_PATTERNS)
        if pii_hits == 0:
            c6_level, c6_status = "PASS", "🟢 AN TOÀN"
            c6_desc = "Quét ISO Class 1 Zero-PII: 0 rò rỉ token/email cá nhân"
        else:
            c6_level, c6_status = "FAIL", "🔴 BÁO ĐỘNG"
            c6_desc = f"Phát hiện {pii_hits} dấu hiệu PII/secret trong payload!"

        # Case 7: Proof-of-Demand / Compute Foundry Integrity
        compute_links = ("forge", "distill", "golem", "oracle")
        degraded_compute = [k for k in compute_links if "🔴" in pipeline.get(k, "") or "Thiếu" in pipeline.get(k, "")]
        stale_compute = [k for k in compute_links if "⚪" in pipeline.get(k, "") or "🟠" in pipeline.get(k, "")]
        if not degraded_compute and not stale_compute:
            c7_level, c7_status = "PASS", "🟢 AN TOÀN"
            c7_desc = "Chuỗi tính toán (forge/distill/golem/oracle) đều ONLINE"
        elif degraded_compute:
            c7_level, c7_status = "FAIL", "🔴 BÁO ĐỘNG"
            c7_desc = f"Lò tính toán suy giảm/lỗi CI: {', '.join(degraded_compute)}"
        else:
            c7_level, c7_status = "WARN", "🟡 CẢNH BÁO"
            c7_desc = f"Chuỗi tính toán ngủ đông/quá TTL: {', '.join(stale_compute)}"

        # Case 8: Knowledge Retention >= 85%
        prev_count = len(prev_map)
        if prev_count > 0:
            retention_pct = min(100.0, (len(fleet_nodes) / prev_count) * 100.0)
        else:
            core_present = sum(1 for _, st in pipeline.items() if "Thiếu" not in st)
            retention_pct = (core_present / max(len(pipeline), 1)) * 100.0 if pipeline else 100.0
        if retention_pct >= 85.0:
            c8_level, c8_status = "PASS", "🟢 AN TOÀN"
            c8_desc = f"Độ lưu giữ hạm đội đạt {retention_pct:.1f}% (>= 85%)"
        else:
            c8_level, c8_status = "FAIL", "🔴 BÁO ĐỘNG"
            c8_desc = f"Độ lưu giữ hạm đội tụt xuống {retention_pct:.1f}% (< 85%)"

        # Case 9: Thermal Governor (execution latency & GitHub API headroom)
        remaining = rate.get("remaining")
        if remaining is not None and remaining < 100:
            c9_level, c9_status = "FAIL", "🔴 BÁO ĐỘNG"
            c9_desc = f"Cạn hạn mức GitHub API (còn {remaining} lượt)"
        elif elapsed_sec > 45.0 or (remaining is not None and remaining < 500):
            c9_level, c9_status = "WARN", "🟡 CẢNH BÁO"
            c9_desc = f"Tải nhiệt cao: {elapsed_sec:.1f}s | API còn {remaining}"
        else:
            c9_level, c9_status = "PASS", "🟢 AN TOÀN"
            rem_label = f"{remaining}" if remaining is not None else "N/A"
            c9_desc = f"Chu kỳ quét {elapsed_sec:.1f}s | Hạn mức API còn {rem_label}"

        # Case 10: Handshake ACK (synapse_forward.json coverage on active scheduled nodes)
        synapse_pct = (len(synapse_nodes) / sched_total) * 100.0
        if synapse_pct >= 70.0:
            c10_level, c10_status = "PASS", "🟢 AN TOÀN"
            c10_desc = f"{len(synapse_nodes)}/{len(scheduled_nodes)} nút cron ({synapse_pct:.0f}%) phát sóng synapse_forward.json"
        elif synapse_pct >= 30.0:
            c10_level, c10_status = "WARN", "🟡 CẢNH BÁO"
            c10_desc = f"Chỉ {len(synapse_nodes)}/{len(scheduled_nodes)} nút cron ({synapse_pct:.0f}%) có synapse_forward.json"
        else:
            c10_level, c10_status = "FAIL", "🔴 BÁO ĐỘNG"
            c10_desc = f"Đứt gãy ACK: chỉ {len(synapse_nodes)}/{len(scheduled_nodes)} nút cron có synapse_forward.json"

        # Case 11: Cron-Aware TTL = 6.5h Freshness (aligned with 4h-6h circadian waves + jitter)
        ttl_pct = (len(ttl_fresh_nodes) / sched_total) * 100.0
        if ttl_pct >= 75.0:
            c11_level, c11_status = "PASS", "🟢 AN TOÀN"
            c11_desc = f"{len(ttl_fresh_nodes)}/{len(scheduled_nodes)} nút cron ({ttl_pct:.0f}%) còn hạn TTL <= 6.5h"
        elif ttl_fresh_nodes:
            c11_level, c11_status = "WARN", "🟡 CẢNH BÁO"
            c11_desc = f"{len(ttl_fresh_nodes)}/{len(scheduled_nodes)} nút cron ({ttl_pct:.0f}%) trong TTL 6.5h"
        else:
            c11_level, c11_status = "FAIL", "🔴 BÁO ĐỘNG"
            c11_desc = f"0/{len(scheduled_nodes)} nút cron cập nhật trong 6.5h gần nhất"

        # Case 12: Treasury / Vault / Lottery Isolation
        finance_nodes = [n for n in fleet_nodes if any(k in n["name"].lower() for k in ("treasury", "lottery", "vault"))]
        bad_finance = [n["name"] for n in finance_nodes if n.get("ci_state") == "failure"]
        if not bad_finance:
            c12_level, c12_status = "PASS", "🟢 AN TOÀN"
            c12_desc = f"{len(finance_nodes)} nút tài chính/kho lưu trữ tách biệt an toàn (0 CI fail)"
        else:
            c12_level, c12_status = "FAIL", "🔴 BÁO ĐỘNG"
            c12_desc = f"Lỗi CI tại nút kho/tài chính: {', '.join(bad_finance)}"

        audit_results = [
            {"id": 1, "case": "Nút Ma chập chờn (>72h)", "level": c1_level, "status": c1_status, "desc": c1_desc},
            {"id": 2, "case": "Nút Hồi sinh (Lazarus)", "level": c2_level, "status": c2_status, "desc": c2_desc},
            {"id": 3, "case": "Bản sao ẩn danh (Shadow)", "level": c3_level, "status": c3_status, "desc": c3_desc},
            {"id": 4, "case": "Đói quặng / Delta-CID", "level": c4_level, "status": c4_status, "desc": c4_desc},
            {"id": 5, "case": "Chân lý đối kháng (MAD/CI)", "level": c5_level, "status": c5_status, "desc": c5_desc},
            {"id": 6, "case": "Rò rỉ PII / Bí mật", "level": c6_level, "status": c6_status, "desc": c6_desc},
            {"id": 7, "case": "Khai khống FLOPS / Lò đúc", "level": c7_level, "status": c7_status, "desc": c7_desc},
            {"id": 8, "case": "Lưu giữ tri thức (>=85%)", "level": c8_level, "status": c8_status, "desc": c8_desc},
            {"id": 9, "case": "Quá nhiệt / Hạn mức API", "level": c9_level, "status": c9_status, "desc": c9_desc},
            {"id": 10, "case": "Hành động điếc (Synapse ACK)", "level": c10_level, "status": c10_status, "desc": c10_desc},
            {"id": 11, "case": "Chỉ thị hết hạn (TTL 6.5h)", "level": c11_level, "status": c11_status, "desc": c11_desc},
            {"id": 12, "case": "Cách ly Kho & Tiền giấy", "level": c12_level, "status": c12_status, "desc": c12_desc},
        ]

        rule_score = (sum(cls._score_of(a["level"]) for a in audit_results) / len(audit_results)) * 100.0
        ci_healthy_ratio = ((len(fleet_nodes) - len(failing_nodes)) / total) * 100.0
        health_score = round((0.7 * rule_score) + (0.3 * ci_healthy_ratio), 1)

        # Sub-ecosystem breakdown
        sub_breakdown: dict[str, dict[str, int]] = {}
        for sub_key in SmartFleetRadar.SUB_ECOSYSTEM_LABELS:
            group = [n for n in fleet_nodes if n.get("sub_ecosystem") == sub_key]
            sub_breakdown[sub_key] = {
                "total": len(group),
                "healthy": sum(1 for n in group if n.get("health") in {"🟢 HEALTHY", "🟢 STANDBY_READY"}),
                "stale": sum(1 for n in group if n.get("health") == "🟠 STALE_TTL"),
                "running": sum(1 for n in group if n.get("health") == "🟡 RUNNING"),
                "failing": sum(1 for n in group if n.get("ci_state") == "failure"),
                "ghost": sum(1 for n in group if n.get("is_ghost")),
            }

        summary = {
            "total_nodes": len(fleet_nodes),
            "scheduled_nodes": len(scheduled_nodes),
            "on_demand_nodes": len(on_demand_nodes),
            "healthy_nodes": sum(1 for n in fleet_nodes if n.get("health") == "🟢 HEALTHY"),
            "standby_ready_nodes": sum(1 for n in fleet_nodes if n.get("health") == "🟢 STANDBY_READY"),
            "stale_ttl_nodes": sum(1 for n in fleet_nodes if n.get("health") == "🟠 STALE_TTL"),
            "running_nodes": sum(1 for n in fleet_nodes if n.get("health") == "🟡 RUNNING"),
            "failing_nodes": [n["name"] for n in failing_nodes],
            "ghost_nodes": [n["name"] for n in ghost_nodes],
            "lazarus_nodes": lazarus_nodes,
            "byzantine_outliers": byzantine_outliers,
            "synapse_coverage_pct": round(synapse_pct, 1),
            "ttl_fresh_pct": round(ttl_pct, 1),
            "rule_score": round(rule_score, 1),
            "ci_healthy_ratio": round(ci_healthy_ratio, 1),
            "sub_ecosystems": sub_breakdown,
        }
        return audit_results, health_score, summary


# ==============================================================================
# 3. HẠT NHÂN CHỈ HUY ATLAS KERNEL v3.1 (MONOTONIC RATCHET + 5 SUB-ECOSYSTEMS)
# ==============================================================================
STATE_FILE = "synapses/state.json"
TOPOLOGY_FILE = "synapses/fleet_topology.json"
HEALTH_REPORT_FILE = "synapses/health_report.json"


class AtlasKernel:
    def __init__(self) -> None:
        self.repo_name = os.environ.get("GITHUB_REPOSITORY", "100048777766367/atlas")
        self.owner = os.environ.get("REPO_OWNER", "100048777766367")
        self.token = os.environ.get("GH_PAT") or os.environ.get("GITHUB_TOKEN")
        self.ensure_skeleton()
        self.prior_state = self.load_state()
        self.epoch = int(self.prior_state.get("generation_epoch", 0)) + 1

    def ensure_skeleton(self) -> None:
        for folder in ("simulator", "synapses"):
            os.makedirs(folder, exist_ok=True)
        for path, code in ATLAS_BLUEPRINTS.items():
            if not os.path.exists(path):
                p_dir = os.path.dirname(path)
                if p_dir:
                    os.makedirs(p_dir, exist_ok=True)
                with open(path, "w", encoding="utf-8") as f:
                    f.write(code)

    def load_state(self) -> dict[str, Any]:
        if os.path.exists(STATE_FILE):
            try:
                with open(STATE_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    if isinstance(data, dict):
                        return data
            except Exception:
                pass
        return {}

    def load_previous_topology(self) -> dict[str, dict[str, Any]]:
        if not os.path.exists(TOPOLOGY_FILE):
            return {}
        try:
            with open(TOPOLOGY_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            return {str(n["name"]): n for n in data.get("fleet", []) if isinstance(n, dict) and "name" in n}
        except Exception:
            return {}

    def update_monotonic_ratchet(
        self,
        health_score: float,
        ci_healthy_ratio: float,
        total_nodes: int,
        timestamp: int,
    ) -> tuple[dict[str, Any], list[dict[str, Any]]]:
        """Implements the Monotonic High-Water Mark Ratchet ('Đường chéo chứng khoán')."""
        prev_hwm = self.prior_state.get("high_water_mark") or {}
        prev_best_health = float(prev_hwm.get("best_health_score", 0.0))
        prev_best_ci = float(prev_hwm.get("best_ci_healthy_ratio", 0.0))
        prev_best_nodes = int(prev_hwm.get("best_total_nodes", 0))

        best_health = max(prev_best_health, health_score)
        best_ci = max(prev_best_ci, ci_healthy_ratio)
        best_nodes = max(prev_best_nodes, total_nodes)

        if health_score > prev_best_health:
            trend = "📈 NEW_PEAK (Phá đỉnh tiến hóa)"
            best_epoch = self.epoch
        elif health_score >= prev_best_health - 0.1:
            trend = "➡️ AT_PEAK (Giữ vững đỉnh)"
            best_epoch = int(prev_hwm.get("best_epoch", self.epoch))
        elif health_score >= prev_best_health - 5.0:
            trend = f"🟡 MINOR_DIP ({health_score - prev_best_health:+.1f}%)"
            best_epoch = int(prev_hwm.get("best_epoch", self.epoch))
        else:
            trend = f"🔴 REGRESSION_ALERT ({health_score - prev_best_health:+.1f}%)"
            best_epoch = int(prev_hwm.get("best_epoch", self.epoch))

        hwm = {
            "best_health_score": round(best_health, 1),
            "best_ci_healthy_ratio": round(best_ci, 1),
            "best_total_nodes": best_nodes,
            "best_epoch": best_epoch,
            "delta_from_peak": round(health_score - best_health, 1),
            "trend": trend,
        }

        prior_history = self.prior_state.get("history") or []
        if not isinstance(prior_history, list):
            prior_history = []
        history = list(prior_history[-49:])
        history.append({
            "epoch": self.epoch,
            "timestamp": timestamp,
            "health_score": health_score,
            "high_water_mark": round(best_health, 1),
            "ci_healthy_ratio": ci_healthy_ratio,
            "total_nodes": total_nodes,
        })
        return hwm, history

    @staticmethod
    def _format_age(age_hours: float | None) -> str:
        if age_hours is None:
            return "N/A"
        if age_hours < 1.0:
            return f"{int(age_hours * 60)}m"
        if age_hours < 48.0:
            return f"{age_hours:.1f}h"
        return f"{age_hours / 24.0:.1f}d"

    @staticmethod
    def _health_badge(health_score: float) -> str:
        if health_score >= 85.0:
            return "🟢 Ổn định — Cân bằng nội môi khỏe"
        if health_score >= 60.0:
            return "🟡 Cảnh báo — Có nút lỗi CI hoặc quá hạn TTL"
        return "🔴 Báo động — Cần chữa lành các nút suy giảm ngay"

    def update_frontpage_dashboard(
        self,
        official_fleet: list[dict[str, Any]],
        shadow_clones: list[dict[str, Any]],
        audit_results: list[dict[str, Any]],
        health_score: float,
        summary: dict[str, Any],
        pipeline_map: dict[str, str],
        hwm: dict[str, Any],
        cid: str,
        rate_info: dict[str, Any],
    ) -> None:
        total_nodes = len(official_fleet)
        total_shadows = len(shadow_clones)
        scanned_utc = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
        failing_list = [n for n in official_fleet if n.get("ci_state") == "failure"]
        ghost_list = [n for n in official_fleet if n.get("is_ghost")]

        md_content = f"""# 🗺️ BODHI-ATLAS v3.1: ĐẠI BẢN ĐỒ 5 PHÂN HỆ & CÂN BẰNG NỘI MÔ THỰC
> **Đài Chỉ Huy Hải Đăng Pha 6 (`:55`)** | **Kỷ nguyên:** #{self.epoch} | **Quét lúc:** `{scanned_utc}`
> **Đỉnh Tiến Hóa (High-Water Mark):** `{hwm['best_health_score']:.1f}%` (Epoch #{hwm['best_epoch']}) · **{hwm['trend']}**
> **Chứng Chỉ Lượng Tử Toàn Đàn CID:** `{cid}`

---

### 🛡️ BẢNG KIỂM TOÁN 12 NGOẠI LỆ NỘI MÔ THỰC (LIVE HOMEOSTASIS INDEX: {health_score:.1f}%):
| # | Quy Tắc Nội Mô | Trạng Thái Thực | Kết Quả Đo Kiểm Live |
| :---: | :--- | :---: | :--- |
"""
        for a in audit_results:
            md_content += f"| **{a['id']}** | {a['case']} | {a['status']} | {a['desc']} |\n"

        md_content += f"""
---

### 🌐 TỔNG QUAN 5 PHÂN HỆ BODHI ({total_nodes} REPOSITORIES):
| Phân Hệ | Tổng Nút | Khỏe / Sẵn Sàng | Quá TTL | Đang Chạy | Lỗi CI | Ghost (>72h) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
"""
        for sub_key, label in SmartFleetRadar.SUB_ECOSYSTEM_LABELS.items():
            stats = summary["sub_ecosystems"].get(sub_key, {})
            md_content += (
                f"| **{label}** | `{stats.get('total', 0)}` | 🟢 `{stats.get('healthy', 0)}` "
                f"| 🟠 `{stats.get('stale', 0)}` | 🟡 `{stats.get('running', 0)}` "
                f"| 🔴 `{stats.get('failing', 0)}` | ⚪ `{stats.get('ghost', 0)}` |\n"
            )

        md_content += f"""
---

### 📊 CHỈ SỐ MẠCH ĐẬP HẠM ĐỘI:
| Chỉ Số Hải Đăng | Giá Trị Thực Tế | Đánh Giá |
| :--- | :---: | :--- |
| **Tổng Nút Mạng Bodhi** | **`{total_nodes} Repos`** | `{summary['scheduled_nodes']}` nút cron + `{summary['on_demand_nodes']}` trạm nhà máy/tham chiếu |
| **Tỉ Lệ CI Khỏe Toàn Đàn** | **`{summary['ci_healthy_ratio']:.1f}%`** | Đỉnh cao nhất: `{hwm['best_ci_healthy_ratio']:.1f}%` |
| **Độ Phủ Sóng Synapse ACK** | **`{summary['synapse_coverage_pct']:.1f}%`** | Tỉ lệ nút cron phát sóng `synapse_forward.json` |
| **Bản Sao Ẩn Danh (Shadow)** | **`{total_shadows} Repos`** | 🌐 Truy quét đa chữ ký toàn cầu |
| **Chỉ Số Cân Bằng Nội Mô** | **`{health_score:.1f}%`** | {self._health_badge(health_score)} |

---

### 🔗 TOÀN VẸN CHUỖI CUNG ỨNG & NHÀ MÁY (15 NÚT CỐT LÕI):
| Nút Cốt Lõi | Trạng Thái Thực |
| :--- | :--- |
"""
        for link, status in pipeline_map.items():
            md_content += f"| `{link}` | {status} |\n"

        if failing_list or ghost_list:
            md_content += "\n---\n\n### 🚨 DANH SÁCH NÚT CẦN CHÚ Ý:\n"
            if failing_list:
                md_content += "\n**🔴 Nút đang lỗi CI:**\n"
                for n in failing_list:
                    wf = n.get("ci_workflow") or "Workflow"
                    run_link = f" — [Xem Run lỗi]({n['ci_run_url']})" if n.get("ci_run_url") else ""
                    md_content += f"- **[{n['name']}](https://github.com/{self.owner}/{n['name']})**: `{wf}` (lỗi liên tiếp: `{n.get('consecutive_failures', 1)}`){run_link}\n"
            if ghost_list:
                ghost_names = ", ".join(f"`{n['name']}` ({self._format_age(n.get('age_hours'))})" for n in ghost_list[:15])
                extra = f" ... (+{len(ghost_list) - 15} nút khác)" if len(ghost_list) > 15 else ""
                md_content += f"\n**⚪ Nút cron ngủ đông / Ghost (>72h):** {ghost_names}{extra}\n"

        md_content += f"""
---

### 🛰️ BẢN ĐỒ TELEMETRY TOÀN HẠM ĐỘI ({total_nodes} NÚT):
| STT | Phân Hệ | Nút Mạng | Sức Khỏe | CI Gần Nhất | Tuổi | Synapse CID |
| :---: | :---: | :--- | :---: | :---: | :---: | :--- |
"""
        for idx, node in enumerate(official_fleet, start=1):
            sub_code = str(node.get("sub_ecosystem", "P5")).split("_")[0]
            ci_label = node.get("ci_state", "unknown")
            ci_cell = f"[`{ci_label}`]({node['ci_run_url']})" if node.get("ci_run_url") else f"`{ci_label}`"
            cid_short = f"`{str(node['synapse_cid'])[:12]}...`" if node.get("synapse_cid") else "—"
            md_content += (
                f"| {idx} | `{sub_code}` | 🏛️ **[{node['name']}](https://github.com/{self.owner}/{node['name']})** "
                f"| {node.get('health', '🟡 UNKNOWN')} | {ci_cell} | {self._format_age(node.get('age_hours'))} | {cid_short} |\n"
            )

        if shadow_clones:
            md_content += f"""
---

### 🕵️ BẢN ĐỒ BẢN SAO ẨN DANH TRÊN TOÀN CẦU ({total_shadows} REPOS):
| STT | Repo Ẩn Danh | Chủ Tài Khoản | Chữ Ký |
| :---: | :--- | :---: | :--- |
"""
            for s_idx, s_node in enumerate(shadow_clones, start=1):
                md_content += f"| {s_idx} | 🌐 `{s_node['full_name']}` | `{s_node['owner']}` | `{s_node.get('signature', 'bodhi')}` |\n"

        rem = rate_info.get("remaining")
        md_content += f"""
---
*Cập nhật tự động bởi Bodhi-Atlas Kernel v3.1 (5 Sub-Ecosystems + Monotonic Ratchet) | API Remaining: `{rem}`*
"""
        with open("README.md", "w", encoding="utf-8") as f:
            f.write(md_content)

        summary_file = os.environ.get("GITHUB_STEP_SUMMARY")
        if summary_file:
            try:
                with open(summary_file, "a", encoding="utf-8") as f:
                    f.write(md_content)
            except Exception:
                pass

    def run(self) -> dict[str, Any]:
        started = time.monotonic()
        print("=" * 80)
        print(f"🗺️ [ATLAS v3.1 REAL HOMEOSTASIS] KHỞI ĐỘNG ĐÀI CHỈ HUY HẢI ĐĂNG #{self.epoch}")
        print("=" * 80)

        prev_fleet_map = self.load_previous_topology()

        print(f"📡 [RADAR 5 PHÂN HỆ] Đang quét toàn bộ hệ sinh thái Bodhi của '{self.owner}'...")
        raw_fleet, rate_info = SmartFleetRadar.scan_ecosystem_fleet(self.owner, self.token)
        print(f"  └── 🏛️ Đã định vị {len(raw_fleet)} nút mạng Bodhi.")

        print("🩺 [LIVE TELEMETRY] Đang đo nhịp đập Actions CI & Synapse toàn đàn...")
        self_short_name = self.repo_name.split("/")[-1]
        official_fleet, rate_info = SmartFleetRadar.enrich_fleet_telemetry(
            self.owner,
            raw_fleet,
            token=self.token,
            rate_info=rate_info,
            self_repo_name=self_short_name,
        )

        print("🕵️ [RADAR THÁM TỬ] Đang rà soát bản sao ẩn danh đa chữ ký...")
        shadow_clones = SmartFleetRadar.hunt_shadow_clones(owner=self.owner, token=self.token)
        print(f"  └── 🌐 Phát hiện {len(shadow_clones)} bản sao bên ngoài.")

        pipeline_map = PipelineSimulator.inspect_pipeline_integrity(official_fleet)
        elapsed_sec = time.monotonic() - started
        audit_results, health_score, summary = HomeostasisAuditor.audit_12_cases(
            fleet_nodes=official_fleet,
            shadow_clones=shadow_clones,
            prev_fleet_map=prev_fleet_map,
            pipeline_map=pipeline_map,
            rate_info=rate_info,
            elapsed_sec=elapsed_sec,
        )

        t = int(time.time())
        hwm, history = self.update_monotonic_ratchet(
            health_score=health_score,
            ci_healthy_ratio=summary["ci_healthy_ratio"],
            total_nodes=len(official_fleet),
            timestamp=t,
        )
        print(
            f"  └── 🩺 Chỉ số nội mô THỰC: {health_score:.1f}% | Đỉnh: {hwm['best_health_score']:.1f}% ({hwm['trend']})"
        )

        seed = (
            f"atlas_v3_1_{self.epoch}_{t}_{len(official_fleet)}_{len(shadow_clones)}_{health_score}"
        ).encode()
        cid = hashlib.shake_256(seed).hexdigest(64)

        with open(TOPOLOGY_FILE, "w", encoding="utf-8") as f:
            json.dump(
                {
                    "epoch": self.epoch,
                    "timestamp": t,
                    "health_score": health_score,
                    "high_water_mark": hwm,
                    "pipeline_integrity": pipeline_map,
                    "fleet": official_fleet,
                    "shadows": shadow_clones,
                },
                f,
                indent=4,
                ensure_ascii=False,
            )

        health_report = {
            "contract": "bodhi.atlas.health.v3.1",
            "epoch": self.epoch,
            "timestamp": t,
            "health_score": health_score,
            "high_water_mark": hwm,
            "history": history,
            "summary": summary,
            "pipeline_integrity": pipeline_map,
            "audit_12_cases": audit_results,
            "rate_limit": rate_info,
        }
        with open(HEALTH_REPORT_FILE, "w", encoding="utf-8") as f:
            json.dump(health_report, f, indent=4, ensure_ascii=False)

        with open(STATE_FILE, "w", encoding="utf-8") as f:
            json.dump(
                {
                    "generation_epoch": self.epoch,
                    "last_t": t,
                    "quantum_cid": cid,
                    "health_score": health_score,
                    "high_water_mark": hwm,
                    "history": history,
                    "total_nodes": len(official_fleet),
                    "failing_nodes": len(summary["failing_nodes"]),
                    "ghost_nodes": len(summary["ghost_nodes"]),
                    "status": "atlas_active",
                },
                f,
                indent=4,
                ensure_ascii=False,
            )

        with open("synapse_forward.json", "w", encoding="utf-8") as f:
            json.dump(
                {
                    "contract": "bodhi.atlas.v3.1",
                    "identity": self.repo_name,
                    "epoch": self.epoch,
                    "timestamp": t,
                    "health_score": health_score,
                    "high_water_mark": hwm["best_health_score"],
                    "cid": cid,
                },
                f,
                indent=4,
                ensure_ascii=False,
            )

        self.update_frontpage_dashboard(
            official_fleet,
            shadow_clones,
            audit_results,
            health_score,
            summary,
            pipeline_map,
            hwm,
            cid,
            rate_info,
        )

        print(f"💾 [CHỨNG THỰC CID HẢI ĐĂNG]: {cid[:24]}...")
        print(f"✨ [HOÀN TẤT] Đã xuất Real Homeostasis Dashboard v3.1 ({len(official_fleet)} nút) trong {elapsed_sec:.2f}s!")
        print("=" * 80)
        return health_report


if __name__ == "__main__":
    AtlasKernel().run()
