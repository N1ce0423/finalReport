import argparse
import csv
import datetime as dt
import os
import time
from dataclasses import dataclass
from typing import Any, Dict, Optional

import requests


def fmt_duration(seconds: Optional[float]) -> str:
    if seconds is None:
        return "?"
    seconds = max(0, int(round(seconds)))
    minutes, seconds = divmod(seconds, 60)
    if minutes:
        return f"{minutes}m{seconds:02d}s"
    return f"{seconds}s"


def build_url(base: str, path: str) -> str:
    base = (base or "").strip().rstrip("/")
    path = (path or "").strip()
    if not path.startswith("/"):
        path = "/" + path
    return base + path


@dataclass(frozen=True)
class HaState:
    state: str
    last_changed: str
    last_updated: str


class HomeAssistantClient:
    def __init__(self, base_url: str, token: str, verify_tls: bool = True, timeout_s: float = 10.0):
        self._base_url = base_url
        self._timeout_s = timeout_s
        self._session = requests.Session()
        self._session.headers.update(
            {
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/json",
            }
        )
        self._verify_tls = verify_tls

    def get_state(self, entity_id: str) -> HaState:
        url = build_url(self._base_url, f"/api/states/{entity_id}")
        r = self._session.get(url, timeout=self._timeout_s, verify=self._verify_tls)
        r.raise_for_status()
        data = r.json()
        state = str(data.get("state", "")).strip()
        last_changed = str(data.get("last_changed", "")).strip()
        last_updated = str(data.get("last_updated", "")).strip()
        return HaState(state=state, last_changed=last_changed, last_updated=last_updated)

    def call_service(self, domain: str, service: str, service_data: Dict[str, Any]) -> float:
        url = build_url(self._base_url, f"/api/services/{domain}/{service}")
        t0 = time.perf_counter()
        r = self._session.post(url, json=service_data, timeout=self._timeout_s, verify=self._verify_tls)
        r.raise_for_status()
        return (time.perf_counter() - t0) * 1000.0


def main() -> None:
    ap = argparse.ArgumentParser(
        description=(
            "ZHA RTT-style test via Home Assistant API.\n\n"
            "Modes:\n"
            "- refresh: call a HA service (default homeassistant.update_entity) and wait for changes\n"
            "- onoff: toggle a ZHA light/switch and wait until state becomes ON/OFF\n\n"
            "This measures an end-to-end latency: PC -> HA -> ZHA -> Zigbee -> device -> HA -> PC.\n"
            "If your device is a sleeping End Device, results can be dominated by its poll interval."
        ),
        formatter_class=argparse.RawTextHelpFormatter,
    )
    ap.add_argument("--ha-url", required=True, help="e.g. http://192.168.15.120:8123")
    ap.add_argument(
        "--token",
        default=None,
        help="Long-lived access token. Prefer using env var HA_TOKEN instead of CLI history.",
    )
    ap.add_argument(
        "--token-file",
        default=None,
        help="Path to a file containing the token (recommended if you don't want it in shell history).",
    )
    ap.add_argument("--entity-id", required=True, help="e.g. sensor.diy_sensor_dht11_temp_hum_temperature")
    ap.add_argument(
        "--mode",
        choices=["refresh", "onoff"],
        default="refresh",
        help=(
            "refresh: call --service-domain/--service then wait for updates\n"
            "onoff: toggle a ZHA light/switch entity and wait for state to reach the target"
        ),
    )
    ap.add_argument("--count", type=int, default=200)
    ap.add_argument("--interval", type=float, default=1.0, help="seconds between requests")
    ap.add_argument("--timeout", type=float, default=5.0, help="seconds to wait for state refresh")
    ap.add_argument(
        "--poll-interval",
        type=float,
        default=0.05,
        help="seconds between /api/states polls while waiting (smaller = more accurate but more load)",
    )
    ap.add_argument("--service-domain", default="homeassistant")
    ap.add_argument("--service", default="update_entity")
    ap.add_argument(
        "--service-data-json",
        default=None,
        help='Optional JSON object string, e.g. \'{"entity_id":"sensor.xxx"}\'. If omitted, uses {"entity_id": --entity-id}.',
    )
    ap.add_argument(
        "--progress-every",
        type=int,
        default=25,
        help="print progress every N requests (0 to disable)",
    )
    ap.add_argument("--csv", default="zha_rtt.csv")
    ap.add_argument(
        "--success-on",
        choices=["last_updated", "state_change", "any_change"],
        default="last_updated",
        help=(
            "What counts as a successful refresh:\n"
            "- last_updated: last_updated changes (default)\n"
            "- state_change: entity state string changes\n"
            "- any_change: state OR last_changed OR last_updated changes\n\n"
            "Note: many ZHA sensor entities are event-driven; homeassistant.update_entity may not trigger a Zigbee read.\n"
        ),
    )
    ap.add_argument(
        "--verify-tls",
        action="store_true",
        default=False,
        help="Verify TLS certificates (set this if using https with a valid cert). Default: false.",
    )
    args = ap.parse_args()

    token = args.token
    if not token:
        token = os.getenv("HA_TOKEN")
    if not token and args.token_file:
        token = open(args.token_file, "r", encoding="utf-8").read().strip()
    if not token:
        raise SystemExit("Missing token. Provide --token, --token-file, or set env var HA_TOKEN.")

    count = max(0, int(args.count))
    interval_s = max(0.0, float(args.interval))
    timeout_s = max(0.0, float(args.timeout))
    poll_interval_s = max(0.01, float(args.poll_interval))

    best_case_s = count * interval_s
    worst_case_s = count * (interval_s + timeout_s)

    client = HomeAssistantClient(args.ha_url, token, verify_tls=bool(args.verify_tls), timeout_s=max(10.0, timeout_s + 5.0))

    entity_domain = args.entity_id.split(".", 1)[0] if "." in args.entity_id else ""

    print(f"HA: {args.ha_url}", flush=True)
    print(f"Entity: {args.entity_id}", flush=True)
    print(f"Mode: {args.mode}", flush=True)
    print(
        f"Planned: {count} req; interval={interval_s:g}s timeout={timeout_s:g}s poll={poll_interval_s:g}s "
        f"(~{fmt_duration(best_case_s)} to ~{fmt_duration(worst_case_s)})",
        flush=True,
    )
    if args.mode == "refresh":
        print(f"Service: {args.service_domain}.{args.service}", flush=True)
    else:
        print(f"Service: {entity_domain}.turn_on/turn_off (auto toggle)", flush=True)
    if args.csv:
        print(f"CSV: {args.csv} (streaming)", flush=True)

    if (
        args.mode == "refresh"
        and args.service_domain == "homeassistant"
        and args.service == "update_entity"
        and args.entity_id.startswith("sensor.")
    ):
        print(
            "Note: ZHA sensor entities are usually updated by Zigbee reports. "
            "Calling homeassistant.update_entity often does NOT force a Zigbee read, so TIMEOUTs can be expected.",
            flush=True,
        )

    if args.mode == "onoff" and entity_domain not in ("light", "switch"):
        raise SystemExit("--mode onoff requires --entity-id starting with light. or switch.")

    # Build default service data
    import json  # local import so error message is clearer if not used

    if args.service_data_json:
        try:
            service_data = json.loads(args.service_data_json)
            if not isinstance(service_data, dict):
                raise ValueError("service data must be a JSON object")
        except Exception as e:
            raise SystemExit(f"Invalid --service-data-json: {e}")
    else:
        service_data = {"entity_id": args.entity_id}

    # Preflight
    try:
        s0 = client.get_state(args.entity_id)
        print(
            f"Initial state: {s0.state} last_changed={s0.last_changed} last_updated={s0.last_updated}",
            flush=True,
        )
    except Exception as e:
        raise SystemExit(f"Failed to read initial state for {args.entity_id}: {e}")

    ok_rtts_ms = []
    sent = 0
    interrupted = False
    start_s = time.perf_counter()

    csv_file = None
    csv_writer = None
    if args.csv:
        csv_file = open(args.csv, "w", newline="", encoding="utf-8")
        csv_writer = csv.writer(csv_file)
        csv_writer.writerow(
            [
                "id",
                "send_time_local",
                "rtt_ms",
                "status",
                "entity_id",
                "service_domain",
                "service",
                "expected_state",
                "old_state",
                "new_state",
                "old_last_changed",
                "new_last_changed",
                "old_last_updated",
                "new_last_updated",
                "service_call_ms",
                "rtt_after_service_ms",
            ]
        )
        csv_file.flush()

    try:
        for i in range(1, count + 1):
            sent = i
            msg_id = str(i)
            send_iso = dt.datetime.now().isoformat(timespec="milliseconds")

            try:
                old = client.get_state(args.entity_id)
            except Exception:
                old = HaState(state="", last_changed="", last_updated="")

            expected_state = ""
            service_domain = args.service_domain
            service_name = args.service
            effective_service_data = dict(service_data)
            effective_service_data["entity_id"] = args.entity_id

            if args.mode == "onoff":
                old_norm = (old.state or "").strip().lower()
                if old_norm == "on":
                    expected_state = "off"
                    service_domain = entity_domain
                    service_name = "turn_off"
                elif old_norm == "off":
                    expected_state = "on"
                    service_domain = entity_domain
                    service_name = "turn_on"
                else:
                    expected_state = "on" if (i % 2) == 1 else "off"
                    service_domain = entity_domain
                    service_name = "turn_on" if expected_state == "on" else "turn_off"

            t0_ns = time.perf_counter_ns()
            service_call_ms = None
            try:
                service_call_ms = client.call_service(service_domain, service_name, effective_service_data)
            except Exception:
                # Still proceed to waiting: service call can be accepted but effects may be delayed.
                service_call_ms = None
            t_service_end_ns = time.perf_counter_ns()

            deadline = time.perf_counter() + timeout_s
            rtt_ms = None
            rtt_after_service_ms = None
            new = old
            while time.perf_counter() < deadline:
                try:
                    cur = client.get_state(args.entity_id)
                except Exception:
                    time.sleep(poll_interval_s)
                    continue

                if args.mode == "onoff":
                    if expected_state and (cur.state or "").strip().lower() == expected_state:
                        new = cur
                        now_ns = time.perf_counter_ns()
                        rtt_ms = (now_ns - t0_ns) / 1e6
                        rtt_after_service_ms = (now_ns - t_service_end_ns) / 1e6
                        break
                else:
                    changed_last_updated = bool(cur.last_updated and cur.last_updated != old.last_updated)
                    changed_state = bool(cur.state and cur.state != old.state)
                    changed_last_changed = bool(cur.last_changed and cur.last_changed != old.last_changed)

                    ok_condition = False
                    if args.success_on == "last_updated":
                        ok_condition = changed_last_updated
                    elif args.success_on == "state_change":
                        ok_condition = changed_state
                    else:  # any_change
                        ok_condition = changed_state or changed_last_changed or changed_last_updated

                    if ok_condition:
                        new = cur
                        now_ns = time.perf_counter_ns()
                        rtt_ms = (now_ns - t0_ns) / 1e6
                        rtt_after_service_ms = (now_ns - t_service_end_ns) / 1e6
                        break

                time.sleep(poll_interval_s)

            ok = rtt_ms is not None
            status = "OK" if ok else "TIMEOUT"
            if ok:
                ok_rtts_ms.append(rtt_ms)

            row = [
                msg_id,
                send_iso,
                f"{rtt_ms:.3f}" if ok else "",
                status,
                args.entity_id,
                service_domain,
                service_name,
                expected_state,
                old.state,
                new.state if ok else "",
                old.last_changed,
                new.last_changed if ok else "",
                old.last_updated,
                new.last_updated if ok else "",
                f"{service_call_ms:.3f}" if service_call_ms is not None else "",
                f"{rtt_after_service_ms:.3f}" if rtt_after_service_ms is not None else "",
            ]
            if csv_writer:
                csv_writer.writerow(row)
                csv_file.flush()

            if args.progress_every and (i == 1 or i % args.progress_every == 0 or i == count):
                elapsed_s = time.perf_counter() - start_s
                eta_s = None
                if elapsed_s > 0 and i > 0:
                    eta_s = (count - i) * (elapsed_s / i)
                last = f"{rtt_ms:.1f}ms" if ok else "TIMEOUT"
                print(
                    f"[{i}/{count}] ok={len(ok_rtts_ms)} timeout={i - len(ok_rtts_ms)} last={last} "
                    f"elapsed={fmt_duration(elapsed_s)} eta={fmt_duration(eta_s)}",
                    flush=True,
                )

            time.sleep(interval_s)
    except KeyboardInterrupt:
        interrupted = True
        print(f"\nInterrupted at {sent}/{count}; summarizing partial results...", flush=True)
    finally:
        if csv_file:
            csv_file.close()

    ok_rtts_ms.sort()
    lost = sent - len(ok_rtts_ms)

    if ok_rtts_ms:
        import statistics

        p50 = statistics.median(ok_rtts_ms)
        p95 = percentile(ok_rtts_ms, 95)
        p99 = percentile(ok_rtts_ms, 99)
        if interrupted and sent != count:
            print(f"Planned: {count}, Sent: {sent}")
        print(f"Sent: {sent}, Received: {len(ok_rtts_ms)}, Lost: {lost} ({lost/max(sent,1)*100:.1f}%)")
        print(
            "RTT ms: "
            f"min={ok_rtts_ms[0]:.3f}, p50={p50:.3f}, p95={p95:.3f}, p99={p99:.3f}, max={ok_rtts_ms[-1]:.3f}"
        )
    else:
        print("No refresh received. Check entity availability, token permissions, and whether update_entity triggers a ZHA refresh.")
        if interrupted and sent != count:
            print(f"Planned: {count}, Sent: {sent}")

    if args.csv:
        print(f"Wrote: {args.csv}")


def percentile(sorted_vals, p):
    if not sorted_vals:
        return None
    k = (len(sorted_vals) - 1) * (p / 100.0)
    f = int(k)
    c = min(f + 1, len(sorted_vals) - 1)
    if f == c:
        return sorted_vals[f]
    return sorted_vals[f] * (c - k) + sorted_vals[c] * (k - f)


if __name__ == "__main__":
    main()
