import sys
from pathlib import Path
from typing import Iterable, Optional, Tuple


ROOT = Path(__file__).resolve().parent
DEPS = ROOT / ".deps" / "py"
if DEPS.is_dir():
    sys.path.insert(0, str(DEPS))

from pptx import Presentation  # noqa: E402
from pptx.dml.color import RGBColor  # noqa: E402
from pptx.enum.shapes import MSO_AUTO_SHAPE_TYPE  # noqa: E402
from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE, PP_ALIGN  # noqa: E402
from pptx.util import Inches, Pt  # noqa: E402

from PIL import Image  # noqa: E402


SLIDE_W = Inches(13.333)
SLIDE_H = Inches(7.5)

FONT_MAIN = "Calibri"

COLOR_TITLE = RGBColor(0x1F, 0x4E, 0x79)
COLOR_ACCENT = RGBColor(0xF3, 0x9C, 0x12)
COLOR_TEXT = RGBColor(0x22, 0x22, 0x22)
COLOR_MUTED = RGBColor(0x66, 0x66, 0x66)
COLOR_CARD_BG = RGBColor(0xF5, 0xF7, 0xFA)
COLOR_BORDER = RGBColor(0xDD, 0xE3, 0xEA)
COLOR_LIGHT_BLUE = RGBColor(0xEC, 0xF3, 0xFB)

DEFAULT_MARGIN = Inches(0.08)


def _ensure_exists(path: Path) -> Path:
    if not path.exists():
        raise FileNotFoundError(f"Missing asset: {path}")
    return path


def _style_paragraph(paragraph, *, font_name: str, font_size: int, bold: bool, color: RGBColor, align: PP_ALIGN, line_spacing: Optional[float] = None) -> None:
    paragraph.alignment = align
    paragraph.space_before = Pt(0)
    paragraph.space_after = Pt(0)
    if line_spacing is not None:
        paragraph.line_spacing = line_spacing
    font = paragraph.font
    font.name = font_name
    font.size = Pt(font_size)
    font.bold = bold
    font.color.rgb = color


def add_textbox(
    slide,
    left,
    top,
    width,
    height,
    lines: Iterable[str],
    *,
    font_name: str = FONT_MAIN,
    font_size: int = 18,
    bold: bool = False,
    color: RGBColor = COLOR_TEXT,
    align: PP_ALIGN = PP_ALIGN.LEFT,
    line_spacing: Optional[float] = None,
    vertical_anchor: MSO_ANCHOR = MSO_ANCHOR.TOP,
) -> None:
    tb = slide.shapes.add_textbox(left, top, width, height)
    tf = tb.text_frame
    tf.word_wrap = True
    tf.auto_size = MSO_AUTO_SIZE.NONE
    tf.vertical_anchor = vertical_anchor
    tf.margin_left = DEFAULT_MARGIN
    tf.margin_right = DEFAULT_MARGIN
    tf.margin_top = DEFAULT_MARGIN
    tf.margin_bottom = DEFAULT_MARGIN

    items = list(lines)
    if not items:
        return

    p = tf.paragraphs[0]
    p.text = items[0]
    _style_paragraph(
        p,
        font_name=font_name,
        font_size=font_size,
        bold=bold,
        color=color,
        align=align,
        line_spacing=line_spacing,
    )

    for line in items[1:]:
        p = tf.add_paragraph()
        p.text = line
        _style_paragraph(
            p,
            font_name=font_name,
            font_size=font_size,
            bold=bold,
            color=color,
            align=align,
            line_spacing=line_spacing,
        )


def add_title(slide, title: str) -> None:
    add_textbox(
        slide,
        Inches(0.7),
        Inches(0.35),
        Inches(12.0),
        Inches(0.7),
        [title],
        font_size=32,
        bold=True,
        color=COLOR_TITLE,
    )
    bar = slide.shapes.add_shape(
        MSO_AUTO_SHAPE_TYPE.RECTANGLE,
        Inches(0.7),
        Inches(1.05),
        Inches(2.2),
        Inches(0.08),
    )
    bar.fill.solid()
    bar.fill.fore_color.rgb = COLOR_ACCENT
    bar.line.fill.background()


def add_slide_number(slide, idx: int, total: int) -> None:
    diameter = Inches(0.6)
    bubble = slide.shapes.add_shape(
        MSO_AUTO_SHAPE_TYPE.OVAL,
        SLIDE_W - Inches(0.85),
        SLIDE_H - Inches(0.75),
        diameter,
        diameter,
    )
    bubble.fill.solid()
    bubble.fill.fore_color.rgb = COLOR_TITLE
    bubble.line.color.rgb = COLOR_TITLE

    tf = bubble.text_frame
    tf.word_wrap = False
    tf.auto_size = MSO_AUTO_SIZE.NONE
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf.margin_left = 0
    tf.margin_right = 0
    tf.margin_top = 0
    tf.margin_bottom = 0
    p = tf.paragraphs[0]
    p.text = f"{idx:02d}/{total:02d}"
    _style_paragraph(
        p,
        font_name=FONT_MAIN,
        font_size=12,
        bold=True,
        color=RGBColor(0xFF, 0xFF, 0xFF),
        align=PP_ALIGN.CENTER,
    )


def add_tag(slide, left, top, text: str, *, width=Inches(2.1), height=Inches(0.45), font_size: int = 14) -> None:
    shape = slide.shapes.add_shape(
        MSO_AUTO_SHAPE_TYPE.ROUNDED_RECTANGLE,
        left,
        top,
        width,
        height,
    )
    shape.fill.solid()
    shape.fill.fore_color.rgb = COLOR_CARD_BG
    shape.line.color.rgb = COLOR_BORDER
    tf = shape.text_frame
    tf.word_wrap = True
    tf.auto_size = MSO_AUTO_SIZE.TEXT_TO_FIT_SHAPE
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf.margin_left = DEFAULT_MARGIN
    tf.margin_right = DEFAULT_MARGIN
    tf.margin_top = 0
    tf.margin_bottom = 0
    p = tf.paragraphs[0]
    p.text = text
    _style_paragraph(
        p,
        font_name=FONT_MAIN,
        font_size=font_size,
        bold=True,
        color=COLOR_TITLE,
        align=PP_ALIGN.CENTER,
    )


def add_picture_fit(slide, image_path: Path, left, top, width, height, *, add_border: bool = False) -> Tuple[int, int, int, int]:
    with Image.open(image_path) as im:
        img_w, img_h = im.size

    scale = min(width / img_w, height / img_h)
    new_w = int(img_w * scale)
    new_h = int(img_h * scale)
    x = int(left + (width - new_w) / 2)
    y = int(top + (height - new_h) / 2)

    slide.shapes.add_picture(str(image_path), x, y, width=new_w, height=new_h)
    if add_border:
        border = slide.shapes.add_shape(MSO_AUTO_SHAPE_TYPE.RECTANGLE, x, y, new_w, new_h)
        border.fill.background()
        border.line.color.rgb = COLOR_BORDER
        border.line.width = Pt(1)

    return x, y, new_w, new_h


def add_card(
    slide,
    left,
    top,
    width,
    height,
    title: str,
    body_lines: Iterable[str],
    *,
    accent: Optional[RGBColor] = None,
    title_font_size: int = 18,
    body_font_size: int = 16,
    body_line_spacing: float = 1.1,
) -> None:
    card = slide.shapes.add_shape(MSO_AUTO_SHAPE_TYPE.ROUNDED_RECTANGLE, left, top, width, height)
    card.fill.solid()
    card.fill.fore_color.rgb = COLOR_CARD_BG
    card.line.color.rgb = COLOR_BORDER

    if accent is not None:
        bar = slide.shapes.add_shape(MSO_AUTO_SHAPE_TYPE.RECTANGLE, left, top, Inches(0.12), height)
        bar.fill.solid()
        bar.fill.fore_color.rgb = accent
        bar.line.fill.background()

    add_textbox(
        slide,
        left + Inches(0.25),
        top + Inches(0.18),
        width - Inches(0.35),
        Inches(0.5),
        [title],
        font_size=title_font_size,
        bold=True,
        color=COLOR_TITLE,
    )
    add_textbox(
        slide,
        left + Inches(0.25),
        top + Inches(0.65),
        width - Inches(0.35),
        height - Inches(0.75),
        body_lines,
        font_size=body_font_size,
        line_spacing=body_line_spacing,
    )


def add_simple_table(
    slide,
    left,
    top,
    width,
    height,
    headers,
    rows,
    *,
    col_widths=None,
    header_font_size: int = 14,
    body_font_size: int = 14,
) -> None:
    n_rows = 1 + len(rows)
    n_cols = len(headers)
    shape = slide.shapes.add_table(n_rows, n_cols, left, top, width, height)
    table = shape.table

    if col_widths is not None:
        for i, col_width in enumerate(col_widths):
            table.columns[i].width = col_width

    def style_cell(cell, *, fill: RGBColor, font_color: RGBColor, bold: bool, font_size: int, align: PP_ALIGN) -> None:
        cell.fill.solid()
        cell.fill.fore_color.rgb = fill
        cell.text_frame.word_wrap = True
        cell.text_frame.auto_size = MSO_AUTO_SIZE.NONE
        cell.text_frame.vertical_anchor = MSO_ANCHOR.MIDDLE
        cell.text_frame.margin_left = DEFAULT_MARGIN
        cell.text_frame.margin_right = DEFAULT_MARGIN
        cell.text_frame.margin_top = 0
        cell.text_frame.margin_bottom = 0
        p = cell.text_frame.paragraphs[0]
        _style_paragraph(
            p,
            font_name=FONT_MAIN,
            font_size=font_size,
            bold=bold,
            color=font_color,
            align=align,
        )

    for c, text in enumerate(headers):
        cell = table.cell(0, c)
        cell.text = str(text)
        style_cell(
            cell,
            fill=COLOR_TITLE,
            font_color=RGBColor(0xFF, 0xFF, 0xFF),
            bold=True,
            font_size=header_font_size,
            align=PP_ALIGN.CENTER if c != 0 else PP_ALIGN.LEFT,
        )

    for r, row in enumerate(rows, start=1):
        fill = COLOR_CARD_BG if r % 2 == 1 else RGBColor(0xFF, 0xFF, 0xFF)
        for c, text in enumerate(row):
            cell = table.cell(r, c)
            cell.text = str(text)
            style_cell(
                cell,
                fill=fill,
                font_color=COLOR_TEXT,
                bold=False,
                font_size=body_font_size,
                align=PP_ALIGN.CENTER if c != 0 else PP_ALIGN.LEFT,
            )


def add_process_box(
    slide,
    left,
    top,
    width,
    height,
    text: str,
    *,
    fill: RGBColor = COLOR_CARD_BG,
    line_color: RGBColor = COLOR_BORDER,
    text_color: RGBColor = COLOR_TEXT,
    font_size: int = 16,
) -> None:
    box = slide.shapes.add_shape(MSO_AUTO_SHAPE_TYPE.ROUNDED_RECTANGLE, left, top, width, height)
    box.fill.solid()
    box.fill.fore_color.rgb = fill
    box.line.color.rgb = line_color

    tf = box.text_frame
    tf.word_wrap = True
    tf.auto_size = MSO_AUTO_SIZE.NONE
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf.margin_left = DEFAULT_MARGIN
    tf.margin_right = DEFAULT_MARGIN
    tf.margin_top = 0
    tf.margin_bottom = 0

    p = tf.paragraphs[0]
    p.text = text
    _style_paragraph(
        p,
        font_name=FONT_MAIN,
        font_size=font_size,
        bold=True,
        color=text_color,
        align=PP_ALIGN.CENTER,
    )


def add_flow_row(
    slide,
    labels: Iterable[str],
    *,
    left,
    top,
    box_w,
    box_h,
    gap,
    arrow_color: RGBColor,
    fills: Optional[Iterable[Tuple[RGBColor, RGBColor]]] = None,
    font_size: int = 16,
) -> None:
    labels = list(labels)
    fill_specs = list(fills) if fills is not None else [(COLOR_CARD_BG, COLOR_BORDER)] * len(labels)
    for i, label in enumerate(labels):
        fill, border = fill_specs[i]
        add_process_box(
            slide,
            left + i * (box_w + gap),
            top,
            box_w,
            box_h,
            label,
            fill=fill,
            line_color=border,
            font_size=font_size,
        )
        if i < len(labels) - 1:
            arrow = slide.shapes.add_shape(
                MSO_AUTO_SHAPE_TYPE.RIGHT_ARROW,
                left + i * (box_w + gap) + box_w,
                top + (box_h / 2) - Inches(0.17),
                gap,
                Inches(0.34),
            )
            arrow.fill.solid()
            arrow.fill.fore_color.rgb = arrow_color
            arrow.line.fill.background()


def main() -> int:
    report_dir = ROOT / "BBC6521_Final_Report_LaTeX_Template_25_26"
    figures_dir = report_dir / "figures"
    logos_dir = report_dir / "logo"

    assets = {
        "logo_bupt": _ensure_exists(logos_dir / "logo_BUPT.jpg"),
        "logo_qm": _ensure_exists(logos_dir / "logo_QM.png"),
        "arch": _ensure_exists(figures_dir / "1.png"),
        "latency_cdf": _ensure_exists(figures_dir / "latency_compare_cdf.jpg"),
        "latency_mqtt_ts": _ensure_exists(figures_dir / "latency_mqtt_timeseries.jpg"),
        "latency_zigbee_ts": _ensure_exists(figures_dir / "latency_zigbee_timeseries.jpg"),
    }

    prs = Presentation()
    prs.slide_width = SLIDE_W
    prs.slide_height = SLIDE_H
    blank = prs.slide_layouts[6]
    total = 13

    # Slide 1
    s1 = prs.slides.add_slide(blank)
    add_picture_fit(s1, assets["logo_bupt"], Inches(0.8), Inches(0.35), Inches(3.2), Inches(1.1))
    add_picture_fit(s1, assets["logo_qm"], Inches(9.5), Inches(0.35), Inches(3.2), Inches(1.1))
    add_textbox(
        s1,
        Inches(0.8),
        Inches(2.0),
        Inches(11.8),
        Inches(1.5),
        ["Local-First Smart Home Hub", "Latency Benchmark and Guided Automation"],
        font_size=40,
        bold=True,
        color=COLOR_TITLE,
        align=PP_ALIGN.CENTER,
        line_spacing=1.05,
    )
    add_textbox(
        s1,
        Inches(0.8),
        Inches(3.7),
        Inches(11.8),
        Inches(0.6),
        ["Building a Local MQTT Hub with Home Assistant Integration"],
        font_size=20,
        color=COLOR_MUTED,
        align=PP_ALIGN.CENTER,
    )
    add_textbox(
        s1,
        Inches(0.8),
        Inches(5.35),
        Inches(11.8),
        Inches(1.1),
        ["Yue TAN  |  Telecommunications Engineering and Management", "2026.04"],
        font_size=18,
        align=PP_ALIGN.CENTER,
        line_spacing=1.2,
    )
    add_slide_number(s1, 1, total)

    # Slide 2
    s2 = prs.slides.add_slide(blank)
    add_title(s2, "Why These Results Matter")
    add_textbox(
        s2,
        Inches(0.95),
        Inches(1.65),
        Inches(3.35),
        Inches(1.5),
        [
            "The project is a local smart home hub,",
            "and the strongest evidence is now twofold:",
            "measured latency plus guided automation design inside Home Assistant.",
        ],
        font_size=19,
        bold=True,
        color=COLOR_TITLE,
        line_spacing=1.05,
    )
    add_card(
        s2,
        Inches(0.85),
        Inches(4.0),
        Inches(3.7),
        Inches(2.0),
        "Project context",
        [
            "Raspberry Pi hub with Mosquitto, Home Assistant, and Zigbee",
            "Two local paths: MQTT over Wi-Fi and Zigbee",
        ],
        accent=COLOR_ACCENT,
        title_font_size=18,
        body_font_size=15,
    )
    add_card(
        s2,
        Inches(4.75),
        Inches(1.65),
        Inches(3.9),
        Inches(2.15),
        "Why this matters",
        [
            "The benchmark shows responsiveness and trade-offs with evidence",
            "The automation extension turns entity integration into reusable design support",
        ],
        accent=COLOR_ACCENT,
        title_font_size=18,
        body_font_size=15,
    )
    add_card(
        s2,
        Inches(8.85),
        Inches(4.0),
        Inches(3.75),
        Inches(2.0),
        "What it lets me argue",
        [
            "Compare typical delay and tail behavior",
            "Explain why a hybrid design and blueprint-based automation make sense in practice",
        ],
        accent=COLOR_TITLE,
        title_font_size=18,
        body_font_size=15,
    )
    for i, label in enumerate(["Same LAN", "Same hub", "300 trials / path", "End-to-end evidence"]):
        add_tag(s2, Inches(0.95 + 3.02 * i), Inches(6.25), label, width=Inches(2.45), font_size=12)
    add_slide_number(s2, 2, total)

    # Slide 3
    s3 = prs.slides.add_slide(blank)
    add_title(s3, "System Under Test")
    add_picture_fit(s3, assets["arch"], Inches(0.8), Inches(1.35), Inches(12.0), Inches(5.0), add_border=True)
    add_card(
        s3,
        Inches(0.95),
        Inches(6.0),
        Inches(11.9),
        Inches(0.78),
        "Shared benchmark platform",
        [
            "Raspberry Pi runs Mosquitto, Home Assistant, and the Zigbee coordinator; MQTT uses an ESP8266/Tasmota node and Zigbee uses an ESP32-C6 endpoint.",
        ],
        accent=COLOR_TITLE,
        title_font_size=16,
        body_font_size=14,
        body_line_spacing=1.0,
    )
    add_slide_number(s3, 3, total)

    # Slide 4
    s4 = prs.slides.add_slide(blank)
    add_title(s4, "New Result: Device-Aware Automation Advisor")
    add_textbox(
        s4,
        Inches(0.9),
        Inches(1.45),
        Inches(11.9),
        Inches(0.9),
        [
            "The platform now supports not only local rule execution,",
            "but also guided automation authoring based on the detected device mix.",
        ],
        font_size=21,
        bold=True,
        color=COLOR_TITLE,
        line_spacing=1.05,
    )
    add_card(
        s4,
        Inches(0.9),
        Inches(2.35),
        Inches(3.7),
        Inches(2.0),
        "What was added",
        [
            "Automation Advisor custom panel inside Home Assistant",
            "Reusable blueprint library for common smart-home scenarios",
        ],
        accent=COLOR_TITLE,
        title_font_size=18,
        body_font_size=15,
    )
    add_card(
        s4,
        Inches(4.95),
        Inches(2.35),
        Inches(3.7),
        Inches(2.0),
        "How matching works",
        [
            "Entity types such as motion, opening, temperature, humidity, person, fan, switch, and light are detected",
            "Predefined rules then surface compatible automation suggestions",
        ],
        accent=COLOR_ACCENT,
        title_font_size=18,
        body_font_size=15,
    )
    add_card(
        s4,
        Inches(9.0),
        Inches(2.35),
        Inches(3.8),
        Inches(2.0),
        "Why it matters",
        [
            "Extends the system from one-off rule execution to guided automation design",
            "Makes the platform easier to scale to more devices and rooms",
        ],
        accent=COLOR_TITLE,
        title_font_size=18,
        body_font_size=15,
    )
    add_simple_table(
        s4,
        Inches(0.9),
        Inches(4.7),
        Inches(11.9),
        Inches(1.75),
        ["Implemented result", "Examples"],
        [
            ["Blueprint-backed suggestions", "motion + light; motion + switch; opening + light; opening alert; temperature control; humidity control; combined temp/humidity; home/away mode"],
            ["Recommendation-only cards", "window-open climate pause; Tasmota temperature/humidity with fan and OLED coordination"],
        ],
        col_widths=[Inches(3.1), Inches(8.8)],
        header_font_size=15,
        body_font_size=13,
    )
    add_slide_number(s4, 4, total)

    # Slide 5
    s5 = prs.slides.add_slide(blank)
    add_title(s5, "Benchmark Design Logic")
    add_card(
        s5,
        Inches(0.9),
        Inches(1.6),
        Inches(5.8),
        Inches(1.7),
        "1. Same deployment for both paths",
        [
            "Both measurements stay inside the same LAN",
            "The Raspberry Pi is the common hub platform",
        ],
        accent=COLOR_TITLE,
        title_font_size=18,
        body_font_size=15,
    )
    add_card(
        s5,
        Inches(7.0),
        Inches(1.6),
        Inches(5.8),
        Inches(1.7),
        "2. Repeatable and scriptable",
        [
            "Numbered requests, fixed intervals, direct CSV logging",
            "No manual stopwatch and no hand-written records",
        ],
        accent=COLOR_ACCENT,
        title_font_size=18,
        body_font_size=15,
    )
    add_card(
        s5,
        Inches(0.9),
        Inches(3.65),
        Inches(5.8),
        Inches(1.7),
        "3. Explicit acknowledgement event",
        [
            "Each request must have a visible completion signal",
            "This is essential for RTT-style measurement",
        ],
        accent=COLOR_TITLE,
        title_font_size=18,
        body_font_size=15,
    )
    add_card(
        s5,
        Inches(7.0),
        Inches(3.65),
        Inches(5.8),
        Inches(1.7),
        "4. Distribution-level analysis",
        [
            "Mean, median, P95, P99, max, and time-series were all examined",
            "This captures typical behavior and tail risk together",
        ],
        accent=COLOR_ACCENT,
        title_font_size=18,
        body_font_size=15,
    )
    add_card(
        s5,
        Inches(0.9),
        Inches(5.85),
        Inches(11.9),
        Inches(0.95),
        "Interpretation rule",
        [
            "This is a system-level end-to-end benchmark of the deployed smart home stack, not a raw physical-layer protocol shootout.",
        ],
        accent=COLOR_TITLE,
        title_font_size=17,
        body_font_size=15,
        body_line_spacing=1.0,
    )
    add_slide_number(s5, 5, total)

    # Slide 6
    s6 = prs.slides.add_slide(blank)
    add_title(s6, "Measurement Path 1: MQTT RTT")
    add_flow_row(
        s6,
        ["PC script", "Mosquitto", "ESP8266\n(Tasmota)", "Mosquitto", "PC script"],
        left=Inches(0.9),
        top=Inches(2.05),
        box_w=Inches(2.05),
        box_h=Inches(1.05),
        gap=Inches(0.27),
        arrow_color=COLOR_TITLE,
        font_size=16,
    )
    add_card(
        s6,
        Inches(0.9),
        Inches(4.0),
        Inches(5.85),
        Inches(2.55),
        "Why this path is clean to measure",
        [
            "The MQTT node already supports a request/response pattern through ping/pong topics",
            "This gives a direct acknowledgement event for every request",
        ],
        accent=COLOR_TITLE,
        title_font_size=18,
        body_font_size=15,
    )
    add_card(
        s6,
        Inches(6.95),
        Inches(4.0),
        Inches(5.85),
        Inches(2.55),
        "What the script logs",
        [
            "High-resolution timestamps with time.perf_counter_ns()",
            "Request id, send time, RTT in ms, and success status",
        ],
        accent=COLOR_ACCENT,
        title_font_size=18,
        body_font_size=15,
    )
    add_slide_number(s6, 6, total)

    # Slide 7
    s7 = prs.slides.add_slide(blank)
    add_title(s7, "Measurement Path 2: Zigbee via Home Assistant")
    add_flow_row(
        s7,
        ["PC script", "HA REST", "ZHA", "ESP32-C6\non/off", "HA state", "PC script"],
        left=Inches(0.52),
        top=Inches(2.0),
        box_w=Inches(1.9),
        box_h=Inches(1.0),
        gap=Inches(0.14),
        arrow_color=COLOR_ACCENT,
        fills=[
            (COLOR_CARD_BG, COLOR_BORDER),
            (COLOR_LIGHT_BLUE, COLOR_TITLE),
            (COLOR_LIGHT_BLUE, COLOR_TITLE),
            (COLOR_CARD_BG, COLOR_BORDER),
            (COLOR_CARD_BG, COLOR_BORDER),
            (COLOR_CARD_BG, COLOR_BORDER),
        ],
        font_size=15,
    )
    add_card(
        s7,
        Inches(0.9),
        Inches(4.0),
        Inches(5.9),
        Inches(2.55),
        "Why I used a dedicated on/off endpoint",
        [
            "A sensor-style update_entity pilot produced only timeouts",
            "An on/off entity gives a forced, observable acknowledgement path",
        ],
        accent=COLOR_ACCENT,
        title_font_size=18,
        body_font_size=15,
    )
    add_card(
        s7,
        Inches(6.95),
        Inches(4.0),
        Inches(5.85),
        Inches(2.55),
        "How to interpret this Zigbee baseline",
        [
            "It measures the Zigbee control chain as deployed through HA and ZHA",
            "So orchestration overhead is part of the real end-to-end result",
        ],
        accent=COLOR_TITLE,
        title_font_size=18,
        body_font_size=15,
    )
    add_slide_number(s7, 7, total)

    # Slide 8
    s8 = prs.slides.add_slide(blank)
    add_title(s8, "Fairness, Scope, and Caveats")
    add_simple_table(
        s8,
        Inches(0.8),
        Inches(1.7),
        Inches(12.0),
        Inches(3.65),
        ["Aspect", "MQTT path", "Zigbee path"],
        [
            ["Common environment", "Same LAN and Raspberry Pi hub", "Same LAN and Raspberry Pi hub"],
            ["Acknowledgement event", "pong response topic", "target state visible in Home Assistant"],
            ["Why this matters", "Direct RTT for the Wi-Fi control path", "Observable RTT for the HA/ZHA control path"],
            ["What is included", "Broker and device handling", "REST call, HA service, ZHA, and state propagation"],
        ],
        col_widths=[Inches(2.2), Inches(4.85), Inches(4.95)],
        header_font_size=15,
        body_font_size=14,
    )
    add_card(
        s8,
        Inches(0.9),
        Inches(5.55),
        Inches(11.8),
        Inches(1.05),
        "Bottom line",
        [
            "This is fair for discussing real smart-home control responsiveness, but it should not be oversold as a pure radio microbenchmark.",
        ],
        accent=COLOR_TITLE,
        title_font_size=17,
        body_font_size=14,
        body_line_spacing=1.0,
    )
    add_slide_number(s8, 8, total)

    # Slide 9
    s9 = prs.slides.add_slide(blank)
    add_title(s9, "Results Overview: Statistics")
    add_simple_table(
        s9,
        Inches(0.8),
        Inches(1.75),
        Inches(12.0),
        Inches(2.55),
        ["Path", "Trials", "Loss", "Mean", "Median", "P95", "P99", "Max"],
        [
            ["MQTT RTT", "300", "0.0%", "94.5 ms", "76.2 ms", "165.0 ms", "1083.7 ms", "1481.7 ms"],
            ["Zigbee ZHA on/off", "300", "0.0%", "140.1 ms", "54.1 ms", "139.2 ms", "2596.8 ms", "3051.7 ms"],
        ],
        col_widths=[
            Inches(2.45),
            Inches(0.8),
            Inches(0.8),
            Inches(1.15),
            Inches(1.15),
            Inches(1.15),
            Inches(1.35),
            Inches(1.35),
        ],
        header_font_size=14,
        body_font_size=13,
    )
    add_card(
        s9,
        Inches(0.9),
        Inches(4.75),
        Inches(3.7),
        Inches(1.55),
        "Observation 1",
        ["Both paths completed 300 trials with 0% loss."],
        accent=COLOR_TITLE,
        title_font_size=17,
        body_font_size=15,
    )
    add_card(
        s9,
        Inches(4.95),
        Inches(4.75),
        Inches(3.7),
        Inches(1.55),
        "Observation 2",
        ["Zigbee is slightly faster in median and P95."],
        accent=COLOR_ACCENT,
        title_font_size=17,
        body_font_size=15,
    )
    add_card(
        s9,
        Inches(9.0),
        Inches(4.75),
        Inches(3.7),
        Inches(1.55),
        "Observation 3",
        ["MQTT is much tighter at P99 and max."],
        accent=COLOR_TITLE,
        title_font_size=17,
        body_font_size=15,
    )
    add_slide_number(s9, 9, total)

    # Slide 10
    s10 = prs.slides.add_slide(blank)
    add_title(s10, "CDF View: Typical Response vs Tail")
    add_picture_fit(s10, assets["latency_cdf"], Inches(0.8), Inches(1.55), Inches(8.05), Inches(5.55), add_border=True)
    add_card(
        s10,
        Inches(9.15),
        Inches(1.7),
        Inches(3.7),
        Inches(2.0),
        "What the left side means",
        [
            "Both curves rise steeply below 200 ms",
            "So typical response is fast for both paths",
        ],
        accent=COLOR_TITLE,
        title_font_size=17,
        body_font_size=15,
    )
    add_card(
        s10,
        Inches(9.15),
        Inches(3.95),
        Inches(3.7),
        Inches(2.0),
        "What the tail reveals",
        [
            "MQTT reaches completion much earlier",
            "Zigbee stretches right because of a few multi-second outliers",
        ],
        accent=COLOR_ACCENT,
        title_font_size=17,
        body_font_size=15,
    )
    add_card(
        s10,
        Inches(9.15),
        Inches(5.98),
        Inches(3.25),
        Inches(0.82),
        "Takeaway",
        ["Tail risk matters more than median alone."],
        accent=COLOR_TITLE,
        title_font_size=15,
        body_font_size=12,
        body_line_spacing=1.0,
    )
    add_slide_number(s10, 10, total)

    # Slide 11
    s11 = prs.slides.add_slide(blank)
    add_title(s11, "Time-Series View: Where the Outliers Appear")
    add_picture_fit(s11, assets["latency_mqtt_ts"], Inches(0.8), Inches(1.55), Inches(5.8), Inches(4.4), add_border=True)
    add_picture_fit(s11, assets["latency_zigbee_ts"], Inches(6.95), Inches(1.55), Inches(5.8), Inches(4.4), add_border=True)
    add_tag(s11, Inches(2.05), Inches(5.86), "MQTT: mostly low, few spikes", width=Inches(3.1), font_size=12)
    add_tag(s11, Inches(8.2), Inches(5.86), "Zigbee: several large excursions", width=Inches(3.3), font_size=12)
    add_card(
        s11,
        Inches(0.9),
        Inches(6.38),
        Inches(11.9),
        Inches(0.62),
        "Outlier counts",
        [
            "Zigbee: 9/300 > 2 s; MQTT: 4/300 > 1 s; MQTT: 0/300 > 2 s.",
        ],
        accent=COLOR_TITLE,
        title_font_size=17,
        body_font_size=13,
        body_line_spacing=1.0,
    )
    add_slide_number(s11, 11, total)

    # Slide 12
    s12 = prs.slides.add_slide(blank)
    add_title(s12, "Result Analysis: What the Logs Suggest")
    add_card(
        s12,
        Inches(0.9),
        Inches(1.65),
        Inches(3.6),
        Inches(2.15),
        "Reading 1",
        [
            "MQTT is not simply faster everywhere.",
            "Its real advantage is a more stable tail.",
        ],
        accent=COLOR_TITLE,
        title_font_size=17,
        body_font_size=15,
    )
    add_card(
        s12,
        Inches(4.85),
        Inches(1.65),
        Inches(3.95),
        Inches(2.15),
        "Reading 2",
        [
            "Zigbee median is 54.1 ms, so the typical case is competitive and even faster than MQTT median.",
        ],
        accent=COLOR_ACCENT,
        title_font_size=17,
        body_font_size=15,
    )
    add_card(
        s12,
        Inches(9.1),
        Inches(1.65),
        Inches(3.2),
        Inches(2.15),
        "Reading 3",
        [
            "The difference is consistency.",
            "A few very slow Zigbee samples pull the mean upward.",
        ],
        accent=COLOR_TITLE,
        title_font_size=17,
        body_font_size=15,
    )
    add_card(
        s12,
        Inches(0.9),
        Inches(4.2),
        Inches(5.85),
        Inches(2.45),
        "Extra clue from detailed Zigbee logs",
        [
            "Median service-call portion: 45.7 ms",
            "Median post-service state update: 6.2 ms",
            "Post-service P95: 42.6 ms",
        ],
        accent=COLOR_ACCENT,
        title_font_size=18,
        body_font_size=15,
    )
    add_card(
        s12,
        Inches(6.95),
        Inches(4.2),
        Inches(5.85),
        Inches(2.45),
        "Interpretation",
        [
            "Variance accumulates mainly in the Home Assistant / ZHA service chain, not only in the final state polling step.",
            "So this benchmark explains the deployed stack, not only the wireless link.",
        ],
        accent=COLOR_TITLE,
        title_font_size=18,
        body_font_size=15,
    )
    add_slide_number(s12, 12, total)

    # Slide 13
    s13 = prs.slides.add_slide(blank)
    add_title(s13, "Conclusion & Q&A")
    add_textbox(
        s13,
        Inches(1.0),
        Inches(1.55),
        Inches(11.3),
        Inches(0.7),
        ["Why these results matter for the whole project"],
        font_size=22,
        bold=True,
        color=COLOR_TITLE,
    )
    add_card(
        s13,
        Inches(1.0),
        Inches(2.2),
        Inches(11.3),
        Inches(2.7),
        "Takeaways",
        [
            "The project moves beyond a working demo because the latency comparison is reproducible and evidence-based.",
            "The platform now also supports device-aware automation recommendation and reusable blueprints inside Home Assistant.",
            "MQTT and Zigbee are both responsive locally, but they show different distribution profiles.",
            "MQTT is the more predictable control path; Zigbee remains attractive for low-power smart-home devices.",
        ],
        accent=COLOR_ACCENT,
        title_font_size=19,
        body_font_size=15,
    )
    add_card(
        s13,
        Inches(1.0),
        Inches(5.25),
        Inches(11.3),
        Inches(1.25),
        "Limitations to state clearly in the defense",
        [
            "This is an end-to-end benchmark on a small deployed system; the Zigbee baseline uses a ZHA on/off endpoint rather than raw radio timing; some recommendation cards remain installation-specific rather than fully generic blueprints.",
        ],
        accent=COLOR_TITLE,
        title_font_size=17,
        body_font_size=14,
        body_line_spacing=1.0,
    )
    add_textbox(
        s13,
        Inches(1.0),
        Inches(6.45),
        Inches(11.0),
        Inches(0.45),
        ["Thank you! Questions?"],
        font_size=28,
        bold=True,
        color=COLOR_TITLE,
        align=PP_ALIGN.CENTER,
        line_spacing=1.0,
    )
    add_slide_number(s13, 13, total)

    out_path = ROOT / "PPT" / "Final_Defense_Presentation.pptx"
    prs.save(str(out_path))
    print(f"Saved: {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
