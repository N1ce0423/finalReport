import argparse
import csv
import datetime as dt
import html
import math
import statistics
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence, Tuple


def percentile(sorted_vals: Sequence[float], p: float) -> Optional[float]:
    if not sorted_vals:
        return None
    k = (len(sorted_vals) - 1) * (p / 100.0)
    f = int(k)
    c = min(f + 1, len(sorted_vals) - 1)
    if f == c:
        return sorted_vals[f]
    return sorted_vals[f] * (c - k) + sorted_vals[c] * (k - f)


def fmt_ms(v: Optional[float]) -> str:
    if v is None:
        return "-"
    if v >= 100:
        return f"{v:.0f} ms"
    if v >= 10:
        return f"{v:.1f} ms"
    return f"{v:.2f} ms"


def fmt_pct(v: float) -> str:
    return f"{v * 100:.1f}%"


def parse_iso_local(s: str) -> Optional[dt.datetime]:
    s = (s or "").strip()
    if not s:
        return None
    try:
        # Example: 2026-04-20T21:58:03.836
        return dt.datetime.fromisoformat(s)
    except ValueError:
        return None


@dataclass(frozen=True)
class RttRow:
    ping_id: int
    send_time_local: Optional[dt.datetime]
    rtt_ms: Optional[float]
    status: str


@dataclass(frozen=True)
class RttSummary:
    total: int
    ok: int
    timeout: int
    loss_rate: float
    rtt_min_ms: Optional[float]
    rtt_mean_ms: Optional[float]
    rtt_median_ms: Optional[float]
    rtt_p95_ms: Optional[float]
    rtt_p99_ms: Optional[float]
    rtt_max_ms: Optional[float]
    rtt_std_ms: Optional[float]


def read_rtt_csv(path: Path) -> List[RttRow]:
    rows: List[RttRow] = []
    with path.open("r", newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for r in reader:
            ping_id_raw = (r.get("id") or "").strip()
            if not ping_id_raw:
                continue
            try:
                ping_id = int(ping_id_raw)
            except ValueError:
                continue
            send_time_local = parse_iso_local(r.get("send_time_local") or "")
            rtt_raw = (r.get("rtt_ms") or "").strip()
            rtt_ms = None
            if rtt_raw:
                try:
                    rtt_ms = float(rtt_raw)
                except ValueError:
                    rtt_ms = None
            status = (r.get("status") or "").strip().upper() or ("OK" if rtt_ms is not None else "UNKNOWN")
            rows.append(
                RttRow(
                    ping_id=ping_id,
                    send_time_local=send_time_local,
                    rtt_ms=rtt_ms,
                    status=status,
                )
            )
    rows.sort(key=lambda x: x.ping_id)
    return rows


def summarize(rows: Sequence[RttRow]) -> RttSummary:
    total = len(rows)
    ok_rtts = [r.rtt_ms for r in rows if r.status == "OK" and r.rtt_ms is not None]
    ok_rtts = [v for v in ok_rtts if v is not None]
    ok = len(ok_rtts)
    timeout = total - ok
    loss_rate = (timeout / total) if total else 0.0

    ok_sorted = sorted(ok_rtts)
    rtt_min_ms = ok_sorted[0] if ok_sorted else None
    rtt_max_ms = ok_sorted[-1] if ok_sorted else None
    rtt_mean_ms = statistics.mean(ok_sorted) if ok_sorted else None
    rtt_median_ms = statistics.median(ok_sorted) if ok_sorted else None
    rtt_p95_ms = percentile(ok_sorted, 95) if ok_sorted else None
    rtt_p99_ms = percentile(ok_sorted, 99) if ok_sorted else None
    rtt_std_ms = statistics.pstdev(ok_sorted) if len(ok_sorted) >= 2 else None

    return RttSummary(
        total=total,
        ok=ok,
        timeout=timeout,
        loss_rate=loss_rate,
        rtt_min_ms=rtt_min_ms,
        rtt_mean_ms=rtt_mean_ms,
        rtt_median_ms=rtt_median_ms,
        rtt_p95_ms=rtt_p95_ms,
        rtt_p99_ms=rtt_p99_ms,
        rtt_max_ms=rtt_max_ms,
        rtt_std_ms=rtt_std_ms,
    )


def nice_step(raw_step: float) -> float:
    if not math.isfinite(raw_step) or raw_step <= 0:
        return 1.0
    exponent = math.floor(math.log10(raw_step))
    fraction = raw_step / (10 ** exponent)
    if fraction <= 1.5:
        nice_fraction = 1.0
    elif fraction <= 3:
        nice_fraction = 2.0
    elif fraction <= 7:
        nice_fraction = 5.0
    else:
        nice_fraction = 10.0
    return nice_fraction * (10 ** exponent)


def ticks(min_v: float, max_v: float, target: int = 6) -> List[float]:
    if not (math.isfinite(min_v) and math.isfinite(max_v)) or target <= 1:
        return []
    if min_v == max_v:
        return [min_v]
    span = max_v - min_v
    step = nice_step(span / (target - 1))
    start = math.floor(min_v / step) * step
    end = math.ceil(max_v / step) * step
    out = []
    v = start
    # Avoid infinite loop on tiny spans
    for _ in range(0, 2000):
        if v > end + step * 0.5:
            break
        out.append(v)
        v += step
    # Filter to visible range with small padding
    pad = span * 0.02
    return [x for x in out if x >= min_v - pad and x <= max_v + pad]


def ensure_dir(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)


def svg_escape(s: str) -> str:
    return html.escape(s, quote=True)


def svg_begin(width: int, height: int) -> List[str]:
    return [
        '<?xml version="1.0" encoding="UTF-8"?>',
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        "<style>",
        "  .title { font: 600 18px 'Segoe UI', Arial, sans-serif; fill: #111827; }",
        "  .subtitle { font: 400 12px 'Segoe UI', Arial, sans-serif; fill: #374151; }",
        "  .axis { stroke: #111827; stroke-width: 1; }",
        "  .grid { stroke: #E5E7EB; stroke-width: 1; }",
        "  .tick { font: 400 11px 'Segoe UI', Arial, sans-serif; fill: #374151; }",
        "  .label { font: 600 12px 'Segoe UI', Arial, sans-serif; fill: #111827; }",
        "  .note { font: 400 11px 'Segoe UI', Arial, sans-serif; fill: #6B7280; }",
        "</style>",
        '<rect x="0" y="0" width="100%" height="100%" fill="#FFFFFF" />',
    ]


def svg_end() -> List[str]:
    return ["</svg>"]


def svg_line(x1: float, y1: float, x2: float, y2: float, cls: str = "", stroke: str = "", width: float = 1.0) -> str:
    attrs = []
    if cls:
        attrs.append(f'class="{cls}"')
    if stroke:
        attrs.append(f'stroke="{stroke}"')
    if width != 1.0:
        attrs.append(f'stroke-width="{width}"')
    return f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" {" ".join(attrs)} />'


def svg_rect(x: float, y: float, w: float, h: float, fill: str, stroke: str = "none") -> str:
    return (
        f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" '
        f'fill="{fill}" stroke="{stroke}" />'
    )


def svg_text(x: float, y: float, text: str, cls: str, anchor: str = "start") -> str:
    t = svg_escape(text)
    return f'<text x="{x:.2f}" y="{y:.2f}" class="{cls}" text-anchor="{anchor}">{t}</text>'


def svg_circle(cx: float, cy: float, r: float, fill: str, stroke: str = "none", opacity: float = 1.0) -> str:
    op = f' opacity="{opacity:.3f}"' if opacity < 1.0 else ""
    return (
        f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{r:.2f}" fill="{fill}" stroke="{stroke}"{op} />'
    )


def svg_path(d: str, stroke: str, width: float = 2.0, fill: str = "none", opacity: float = 1.0) -> str:
    op = f' opacity="{opacity:.3f}"' if opacity < 1.0 else ""
    return (
        f'<path d="{d}" stroke="{stroke}" stroke-width="{width:.2f}" fill="{fill}" stroke-linejoin="round" '
        f'stroke-linecap="round"{op} />'
    )


def plot_timeseries(rows: Sequence[RttRow], summary: RttSummary, out_path: Path, title: str) -> None:
    width, height = 960, 520
    margin = {"l": 70, "r": 20, "t": 62, "b": 70}
    x0, y0 = margin["l"], margin["t"]
    x1, y1 = width - margin["r"], height - margin["b"]
    pw, ph = x1 - x0, y1 - y0

    max_id = max((r.ping_id for r in rows), default=1)
    ok_rtts = [r.rtt_ms for r in rows if r.status == "OK" and r.rtt_ms is not None]
    ok_rtts = [v for v in ok_rtts if v is not None]

    y_min = 0.0
    y_max = max(ok_rtts) if ok_rtts else 1.0
    y_max = max(1.0, y_max * 1.15)

    def map_x(ping_id: int) -> float:
        if max_id <= 1:
            return x0
        return x0 + (ping_id - 1) / (max_id - 1) * pw

    def map_y(rtt_ms: float) -> float:
        if y_max <= y_min:
            return y1
        return y1 - (rtt_ms - y_min) / (y_max - y_min) * ph

    parts = svg_begin(width, height)
    parts.append(svg_text(width / 2, 28, title, "title", anchor="middle"))
    subtitle = (
        f"n={summary.total} ok={summary.ok} timeout={summary.timeout} loss={fmt_pct(summary.loss_rate)} | "
        f"median={fmt_ms(summary.rtt_median_ms)} p95={fmt_ms(summary.rtt_p95_ms)} p99={fmt_ms(summary.rtt_p99_ms)}"
    )
    parts.append(svg_text(width / 2, 48, subtitle, "subtitle", anchor="middle"))

    # Grid + ticks
    x_ticks = ticks(1, float(max_id), target=7)
    y_ticks = ticks(y_min, y_max, target=6)

    for xt in x_ticks:
        xp = map_x(int(round(xt)))
        parts.append(svg_line(xp, y0, xp, y1, cls="grid"))
        parts.append(svg_text(xp, y1 + 18, f"{int(round(xt))}", "tick", anchor="middle"))

    for yt in y_ticks:
        yp = map_y(yt)
        parts.append(svg_line(x0, yp, x1, yp, cls="grid"))
        parts.append(svg_text(x0 - 8, yp + 4, f"{yt:g}", "tick", anchor="end"))

    # Axes
    parts.append(svg_line(x0, y0, x0, y1, cls="axis"))
    parts.append(svg_line(x0, y1, x1, y1, cls="axis"))
    parts.append(svg_text((x0 + x1) / 2, height - 28, "Ping ID", "label", anchor="middle"))
    parts.append(svg_text(14, (y0 + y1) / 2, "RTT (ms)", "label", anchor="middle"))

    # Data path (break on timeouts)
    d = []
    pen_down = False
    for r in rows:
        if r.status != "OK" or r.rtt_ms is None:
            pen_down = False
            continue
        x = map_x(r.ping_id)
        y = map_y(r.rtt_ms)
        if not pen_down:
            d.append(f"M {x:.2f} {y:.2f}")
            pen_down = True
        else:
            d.append(f"L {x:.2f} {y:.2f}")
    if d:
        parts.append(svg_path(" ".join(d), stroke="#2563EB", width=2.0))

    # Points + timeouts
    timeout_marker_y = map_y(y_max * 0.98)
    for r in rows:
        x = map_x(r.ping_id)
        if r.status == "OK" and r.rtt_ms is not None:
            y = map_y(r.rtt_ms)
            parts.append(svg_circle(x, y, 2.2, fill="#1D4ED8", opacity=0.85))
        else:
            # red cross at top as "timeout happened here"
            s = 4.0
            parts.append(svg_line(x - s, timeout_marker_y - s, x + s, timeout_marker_y + s, stroke="#DC2626", width=1.5))
            parts.append(svg_line(x - s, timeout_marker_y + s, x + s, timeout_marker_y - s, stroke="#DC2626", width=1.5))

    # Legend
    lx, ly = x1 - 220, y0 + 8
    parts.append(svg_rect(lx, ly, 212, 44, fill="#FFFFFF", stroke="#E5E7EB"))
    parts.append(svg_line(lx + 10, ly + 16, lx + 40, ly + 16, stroke="#2563EB", width=2.0))
    parts.append(svg_text(lx + 48, ly + 20, "RTT (OK)", "tick"))
    parts.append(svg_line(lx + 12, ly + 32, lx + 28, ly + 48, stroke="#DC2626", width=1.5))
    parts.append(svg_line(lx + 12, ly + 48, lx + 28, ly + 32, stroke="#DC2626", width=1.5))
    parts.append(svg_text(lx + 48, ly + 44, "TIMEOUT", "tick"))

    parts.append(svg_text(x0, height - 8, "Tip: TIMEOUT marks are shown at the top (not actual RTT).", "note"))
    parts.extend(svg_end())
    out_path.write_text("\n".join(parts), encoding="utf-8")


def choose_bins(values: Sequence[float]) -> int:
    n = len(values)
    if n <= 1:
        return 1
    b = int(round(math.sqrt(n)))
    return max(5, min(60, b))


def plot_histogram(rows: Sequence[RttRow], summary: RttSummary, out_path: Path, title: str) -> None:
    values = [r.rtt_ms for r in rows if r.status == "OK" and r.rtt_ms is not None]
    values = [v for v in values if v is not None]
    width, height = 960, 520
    margin = {"l": 70, "r": 20, "t": 62, "b": 70}
    x0, y0 = margin["l"], margin["t"]
    x1, y1 = width - margin["r"], height - margin["b"]
    pw, ph = x1 - x0, y1 - y0

    parts = svg_begin(width, height)
    parts.append(svg_text(width / 2, 28, title, "title", anchor="middle"))
    subtitle = (
        f"ok={summary.ok} timeout={summary.timeout} loss={fmt_pct(summary.loss_rate)} | "
        f"min={fmt_ms(summary.rtt_min_ms)} median={fmt_ms(summary.rtt_median_ms)} max={fmt_ms(summary.rtt_max_ms)}"
    )
    parts.append(svg_text(width / 2, 48, subtitle, "subtitle", anchor="middle"))

    if not values:
        parts.append(svg_text(width / 2, height / 2, "No OK samples to plot.", "subtitle", anchor="middle"))
        parts.extend(svg_end())
        out_path.write_text("\n".join(parts), encoding="utf-8")
        return

    vmin, vmax = min(values), max(values)
    if vmin == vmax:
        vmax = vmin + 1.0
    bins = choose_bins(values)
    bin_w = (vmax - vmin) / bins
    counts = [0] * bins
    for v in values:
        idx = int((v - vmin) / bin_w)
        if idx >= bins:
            idx = bins - 1
        if idx < 0:
            idx = 0
        counts[idx] += 1
    max_count = max(counts) if counts else 1

    def map_x(v: float) -> float:
        return x0 + (v - vmin) / (vmax - vmin) * pw

    def map_y(c: float) -> float:
        return y1 - c / max_count * ph

    # Grid and ticks
    x_ticks = ticks(vmin, vmax, target=7)
    y_ticks = ticks(0.0, float(max_count), target=6)

    for xt in x_ticks:
        xp = map_x(xt)
        parts.append(svg_line(xp, y0, xp, y1, cls="grid"))
        parts.append(svg_text(xp, y1 + 18, f"{xt:g}", "tick", anchor="middle"))
    for yt in y_ticks:
        yp = map_y(yt)
        parts.append(svg_line(x0, yp, x1, yp, cls="grid"))
        parts.append(svg_text(x0 - 8, yp + 4, f"{int(round(yt))}", "tick", anchor="end"))

    parts.append(svg_line(x0, y0, x0, y1, cls="axis"))
    parts.append(svg_line(x0, y1, x1, y1, cls="axis"))
    parts.append(svg_text((x0 + x1) / 2, height - 28, "RTT (ms)", "label", anchor="middle"))
    parts.append(svg_text(14, (y0 + y1) / 2, "Count", "label", anchor="middle"))

    # Bars
    for i, c in enumerate(counts):
        bx0 = vmin + i * bin_w
        bx1 = bx0 + bin_w
        x_left = map_x(bx0)
        x_right = map_x(bx1)
        bar_w = max(0.5, x_right - x_left - 1.0)
        y_top = map_y(float(c))
        parts.append(svg_rect(x_left + 0.5, y_top, bar_w, y1 - y_top, fill="#93C5FD", stroke="#60A5FA"))

    # Percentile lines
    for val, label, color in [
        (summary.rtt_median_ms, "p50", "#1D4ED8"),
        (summary.rtt_p95_ms, "p95", "#7C3AED"),
        (summary.rtt_p99_ms, "p99", "#DC2626"),
    ]:
        if val is None:
            continue
        xp = map_x(val)
        parts.append(svg_line(xp, y0, xp, y1, stroke=color, width=2.0))
        parts.append(svg_text(xp + 4, y0 + 14, f"{label}={val:.1f}", "tick"))

    parts.append(svg_text(x0, height - 8, f"Bins={bins} (sqrt rule).", "note"))
    parts.extend(svg_end())
    out_path.write_text("\n".join(parts), encoding="utf-8")


def plot_cdf(
    datasets: Sequence[Tuple[str, Sequence[RttRow]]],
    out_path: Path,
    title: str,
) -> None:
    width, height = 960, 520
    margin = {"l": 70, "r": 20, "t": 62, "b": 70}
    x0, y0 = margin["l"], margin["t"]
    x1, y1 = width - margin["r"], height - margin["b"]
    pw, ph = x1 - x0, y1 - y0

    palette = ["#2563EB", "#F97316", "#16A34A", "#7C3AED", "#DC2626", "#0891B2"]

    series: List[Tuple[str, List[float], RttSummary, str]] = []
    for idx, (label, rows) in enumerate(datasets):
        values = [r.rtt_ms for r in rows if r.status == "OK" and r.rtt_ms is not None]
        values = [v for v in values if v is not None]
        color = palette[idx % len(palette)]
        series.append((label, sorted(values), summarize(rows), color))

    all_values = [v for _label, vals, _s, _c in series for v in vals]
    parts = svg_begin(width, height)
    parts.append(svg_text(width / 2, 28, title, "title", anchor="middle"))

    if not all_values:
        parts.append(svg_text(width / 2, height / 2, "No OK samples to plot.", "subtitle", anchor="middle"))
        parts.extend(svg_end())
        out_path.write_text("\n".join(parts), encoding="utf-8")
        return

    vmin, vmax = min(all_values), max(all_values)
    if vmin == vmax:
        vmax = vmin + 1.0
    vmax = vmax * 1.05

    def map_x(v: float) -> float:
        return x0 + (v - vmin) / (vmax - vmin) * pw

    def map_y(p: float) -> float:
        return y1 - p * ph

    # Grid and ticks
    x_ticks = ticks(vmin, vmax, target=7)
    y_ticks = [0.0, 0.25, 0.5, 0.75, 1.0]
    for xt in x_ticks:
        xp = map_x(xt)
        parts.append(svg_line(xp, y0, xp, y1, cls="grid"))
        parts.append(svg_text(xp, y1 + 18, f"{xt:g}", "tick", anchor="middle"))
    for yp in y_ticks:
        y = map_y(yp)
        parts.append(svg_line(x0, y, x1, y, cls="grid"))
        parts.append(svg_text(x0 - 8, y + 4, f"{int(yp*100)}%", "tick", anchor="end"))

    parts.append(svg_line(x0, y0, x0, y1, cls="axis"))
    parts.append(svg_line(x0, y1, x1, y1, cls="axis"))
    parts.append(svg_text((x0 + x1) / 2, height - 28, "RTT (ms)", "label", anchor="middle"))
    parts.append(svg_text(14, (y0 + y1) / 2, "CDF", "label", anchor="middle"))

    # Plot each dataset
    legend_items: List[Tuple[str, str, RttSummary]] = []
    for label, vals, s, color in series:
        if not vals:
            continue
        legend_items.append((label, color, s))
        d = []
        for i, v in enumerate(vals):
            p = (i + 1) / len(vals)
            x = map_x(v)
            y = map_y(p)
            cmd = "M" if i == 0 else "L"
            d.append(f"{cmd} {x:.2f} {y:.2f}")
        parts.append(svg_path(" ".join(d), stroke=color, width=2.5, opacity=0.95))

    # Legend
    lx, ly = x1 - 320, y0 + 8
    lh = 18 + 18 * max(1, len(legend_items))
    parts.append(svg_rect(lx, ly, 312, lh, fill="#FFFFFF", stroke="#E5E7EB"))
    parts.append(svg_text(lx + 10, ly + 16, "Legend", "tick"))
    for i, (label, color, s) in enumerate(legend_items):
        y = ly + 34 + i * 18
        parts.append(svg_line(lx + 10, y - 5, lx + 38, y - 5, stroke=color, width=3.0))
        parts.append(
            svg_text(
                lx + 44,
                y - 1,
                f"{label} (p95={fmt_ms(s.rtt_p95_ms)}, loss={fmt_pct(s.loss_rate)})",
                "tick",
            )
        )

    parts.append(svg_text(x0, height - 8, "Tip: CDF makes p95/p99 differences easy to compare.", "note"))
    parts.extend(svg_end())
    out_path.write_text("\n".join(parts), encoding="utf-8")


def write_summary_md(summaries: Dict[str, RttSummary], out_path: Path) -> None:
    lines = []
    lines.append("# MQTT RTT Summary\n")
    lines.append("| dataset | total | ok | timeout | loss | min | mean | median | p95 | p99 | max | std |")
    lines.append("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    for name, s in summaries.items():
        lines.append(
            "| "
            + " | ".join(
                [
                    name,
                    str(s.total),
                    str(s.ok),
                    str(s.timeout),
                    fmt_pct(s.loss_rate),
                    f"{s.rtt_min_ms:.3f}" if s.rtt_min_ms is not None else "-",
                    f"{s.rtt_mean_ms:.3f}" if s.rtt_mean_ms is not None else "-",
                    f"{s.rtt_median_ms:.3f}" if s.rtt_median_ms is not None else "-",
                    f"{s.rtt_p95_ms:.3f}" if s.rtt_p95_ms is not None else "-",
                    f"{s.rtt_p99_ms:.3f}" if s.rtt_p99_ms is not None else "-",
                    f"{s.rtt_max_ms:.3f}" if s.rtt_max_ms is not None else "-",
                    f"{s.rtt_std_ms:.3f}" if s.rtt_std_ms is not None else "-",
                ]
            )
            + " |"
        )
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    ap = argparse.ArgumentParser(description="Generate report-friendly SVG plots from mqtt_rtt_test.py CSV.")
    ap.add_argument("csv", nargs="+", help="One or more CSV files generated by mqtt_rtt_test.py")
    ap.add_argument("--outdir", default="plots", help="Output directory (default: plots)")
    ap.add_argument("--title", default=None, help="Optional custom title prefix")
    args = ap.parse_args()

    outdir = Path(args.outdir)
    ensure_dir(outdir)

    datasets: List[Tuple[str, List[RttRow]]] = []
    summaries: Dict[str, RttSummary] = {}

    for csv_path_str in args.csv:
        csv_path = Path(csv_path_str)
        rows = read_rtt_csv(csv_path)
        name = csv_path.stem
        s = summarize(rows)
        datasets.append((name, rows))
        summaries[name] = s

        prefix = args.title or name
        plot_timeseries(
            rows,
            s,
            outdir / f"{name}_timeseries.svg",
            title=f"{prefix} - RTT over Ping ID",
        )
        plot_histogram(
            rows,
            s,
            outdir / f"{name}_hist.svg",
            title=f"{prefix} - RTT Histogram",
        )
        plot_cdf(
            [(name, rows)],
            outdir / f"{name}_cdf.svg",
            title=f"{prefix} - RTT CDF",
        )

    if len(datasets) >= 2:
        plot_cdf(
            datasets,
            outdir / "compare_cdf.svg",
            title=(args.title or "Compare") + " - RTT CDF (All Datasets)",
        )

    write_summary_md(summaries, outdir / "summary.md")
    print(f"Wrote plots to: {outdir.resolve()}")


if __name__ == "__main__":
    main()

