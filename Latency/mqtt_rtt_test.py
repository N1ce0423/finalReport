import argparse
import csv
import datetime as dt
import statistics
import time
from typing import Optional

import paho.mqtt.client as mqtt


def percentile(sorted_vals, p):
    if not sorted_vals:
        return None
    k = (len(sorted_vals) - 1) * (p / 100.0)
    f = int(k)
    c = min(f + 1, len(sorted_vals) - 1)
    if f == c:
        return sorted_vals[f]
    return sorted_vals[f] * (c - k) + sorted_vals[c] * (k - f)


class PongStore:
    def __init__(self):
        self.recv_ns_by_id = {}

    def on_message(self, _client, _userdata, msg):
        payload = msg.payload.decode("utf-8", errors="ignore").strip()
        normalized = payload
        if normalized.startswith("ping=") or normalized.startswith("pong="):
            normalized = normalized.split("=", 1)[1]
        self.recv_ns_by_id[normalized] = time.perf_counter_ns()


def fmt_duration(seconds: Optional[float]) -> str:
    if seconds is None:
        return "?"
    seconds = max(0, int(round(seconds)))
    minutes, seconds = divmod(seconds, 60)
    if minutes:
        return f"{minutes}m{seconds:02d}s"
    return f"{seconds}s"


def main():
    ap = argparse.ArgumentParser(description="MQTT RTT test via Tasmota Event ping/pong")
    ap.add_argument("--host", required=True)
    ap.add_argument("--port", type=int, default=1883)
    ap.add_argument("--user", default=None)
    ap.add_argument("--password", default=None)
    ap.add_argument("--device-topic", required=True, help="e.g. tasmota_44096B")
    ap.add_argument("--count", type=int, default=200)
    ap.add_argument("--interval", type=float, default=0.5, help="seconds between pings")
    ap.add_argument("--timeout", type=float, default=2.0, help="seconds to wait for pong")
    ap.add_argument(
        "--progress-every",
        type=int,
        default=25,
        help="print progress every N pings (0 to disable)",
    )
    ap.add_argument("--csv", default="mqtt_rtt.csv")
    args = ap.parse_args()

    ping_topic = f"cmnd/{args.device_topic}/Event"
    pong_topic = f"stat/{args.device_topic}/pong"

    store = PongStore()
    client = mqtt.Client()

    if args.user:
        client.username_pw_set(args.user, args.password or "")

    interval_s = max(args.interval, 0.0)
    timeout_s = max(args.timeout, 0.0)
    best_case_s = args.count * interval_s
    worst_case_s = args.count * (interval_s + timeout_s)

    print(f"Broker: {args.host}:{args.port}", flush=True)
    print(f"Topics: {ping_topic} -> {pong_topic}", flush=True)
    print(
        f"Planned: {args.count} pings; interval={interval_s:g}s timeout={timeout_s:g}s "
        f"(~{fmt_duration(best_case_s)} to ~{fmt_duration(worst_case_s)})",
        flush=True,
    )
    if args.csv:
        print(f"CSV: {args.csv} (streaming)", flush=True)

    client.on_message = store.on_message
    print("Connecting...", flush=True)
    client.connect(args.host, args.port, keepalive=60)
    client.subscribe(pong_topic, qos=0)
    client.loop_start()
    time.sleep(0.3)

    ok_rtts = []
    sent = 0
    interrupted = False
    start_s = time.perf_counter()

    try:
        csv_file = None
        csv_writer = None
        if args.csv:
            csv_file = open(args.csv, "w", newline="", encoding="utf-8")
            csv_writer = csv.writer(csv_file)
            csv_writer.writerow(["id", "send_time_local", "rtt_ms", "status"])
            csv_file.flush()

        try:
            for i in range(1, args.count + 1):
                sent = i
                msg_id = str(i)
                store.recv_ns_by_id.pop(msg_id, None)

                t0_ns = time.perf_counter_ns()
                send_iso = dt.datetime.now().isoformat(timespec="milliseconds")

                client.publish(ping_topic, payload=f"ping={msg_id}", qos=0, retain=False)

                deadline = time.perf_counter() + timeout_s
                rtt_ms = None
                while time.perf_counter() < deadline:
                    t1_ns = store.recv_ns_by_id.get(msg_id)
                    if t1_ns is not None:
                        rtt_ms = (t1_ns - t0_ns) / 1e6
                        break
                    time.sleep(0.001)

                ok = rtt_ms is not None
                row = [msg_id, send_iso, f"{rtt_ms:.3f}" if ok else "", "OK" if ok else "TIMEOUT"]
                if csv_writer:
                    csv_writer.writerow(row)
                    csv_file.flush()
                if ok:
                    ok_rtts.append(rtt_ms)

                if args.progress_every and (
                    i == 1 or i % args.progress_every == 0 or i == args.count
                ):
                    elapsed_s = time.perf_counter() - start_s
                    eta_s = None
                    if elapsed_s > 0 and i > 0:
                        eta_s = (args.count - i) * (elapsed_s / i)
                    last = f"{rtt_ms:.1f}ms" if ok else "TIMEOUT"
                    print(
                        f"[{i}/{args.count}] ok={len(ok_rtts)} timeout={i - len(ok_rtts)} "
                        f"last={last} elapsed={fmt_duration(elapsed_s)} eta={fmt_duration(eta_s)}",
                        flush=True,
                    )

                time.sleep(interval_s)
        except KeyboardInterrupt:
            interrupted = True
            print(
                f"\nInterrupted at {sent}/{args.count}; summarizing partial results...",
                flush=True,
            )
        finally:
            if csv_file:
                csv_file.close()
    finally:
        client.loop_stop()
        client.disconnect()

    ok_rtts.sort()
    planned = args.count
    lost = sent - len(ok_rtts)

    if ok_rtts:
        p50 = statistics.median(ok_rtts)
        p95 = percentile(ok_rtts, 95)
        p99 = percentile(ok_rtts, 99)
        if interrupted and sent != planned:
            print(f"Planned: {planned}, Sent: {sent}")
        print(f"Sent: {sent}, Received: {len(ok_rtts)}, Lost: {lost} ({lost/max(sent,1)*100:.1f}%)")
        print(f"RTT ms: min={ok_rtts[0]:.3f}, p50={p50:.3f}, p95={p95:.3f}, p99={p99:.3f}, max={ok_rtts[-1]:.3f}")
    else:
        print("No pong received. Check MQTT auth/ACL, topics, and Tasmota Rule.")
        if interrupted and sent != planned:
            print(f"Planned: {planned}, Sent: {sent}")

    if args.csv:
        print(f"Wrote: {args.csv}")


if __name__ == "__main__":
    main()
