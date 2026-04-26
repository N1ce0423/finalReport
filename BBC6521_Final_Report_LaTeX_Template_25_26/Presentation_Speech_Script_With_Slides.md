# Presentation Speech Script With Slide Mapping

Project: **Building a Local MQTT Hub with Home Assistant Integration**  
Suggested speaking time: **12-15 minutes**

This script is written to match the PowerPoint file `Final_Defense_Presentation.pptx`.

---

## Slide 1 - Title

**PPT title:** `Building a Local MQTT Hub with Home Assistant Integration`

**Script:**

My project is titled **Building a Local MQTT Hub with Home Assistant Integration**.

This project focuses on designing and implementing a **local-first smart home hub** that can operate independently of external cloud services.

In the updated defense version, I highlight **two major outcomes**. The first is a reproducible **latency benchmark** comparing MQTT and Zigbee in the deployed system. The second is a **device-aware automation recommendation layer** inside Home Assistant that suggests reusable automation patterns from the connected device mix.

So the presentation now covers both **system performance evidence** and **practical automation design support**.

---

## Slide 2 - Why These Results Matter

**PPT title:** `Why These Results Matter`

**Script:**

The overall goal of the project is to build a **local-first smart home platform** that avoids cloud dependence, improves privacy, and supports heterogeneous devices.

If I only show that devices connect and data appears in Home Assistant, the result is still mainly a functional demonstration.

The latency benchmark answers a stronger question: **how responsive are the two local communication paths in the deployed system, and what trade-offs do they show?**

The automation extension answers another practical question: **once devices are integrated, can the platform help users create automation more efficiently?**

So the updated project contributes both **quantitative system evidence** and **improved automation usability**.

---

## Slide 3 - System Under Test

**PPT title:** `System Under Test`

**Script:**

This slide shows the shared system platform.

The **Raspberry Pi** is the central hub. It hosts **Mosquitto**, **Home Assistant**, and access to the **Zigbee coordinator**.

On the MQTT side, I use an **ESP8266** running **Tasmota**.

On the Zigbee side, I use an **ESP32-C6** configured as a Zigbee endpoint.

This shared platform is important because both the benchmark and the automation recommendation function are built on the same entity model generated inside Home Assistant.

---

## Slide 4 - New Result: Device-Aware Automation Advisor

**PPT title:** `New Result: Device-Aware Automation Advisor`

**Script:**

This slide presents the main new automation result.

The system now includes an **Automation Advisor** panel inside Home Assistant.

The panel detects available entity categories, such as:
- motion sensors,
- opening sensors,
- temperature sensors,
- humidity sensors,
- lights,
- switches,
- fans,
- climate entities,
- and person entities.

When compatible combinations are found, the panel shows predefined suggestions and links them to reusable **Blueprints**.

Blueprint-backed examples include:
- motion-activated lighting,
- motion-triggered relay control,
- opening-triggered night lighting,
- opening-sensor alert notification,
- temperature-threshold control,
- humidity-threshold control,
- combined temperature and humidity control,
- and home or away mode.

For more installation-specific cases, such as **Tasmota temperature and humidity with fan and OLED coordination**, or **window-open climate pause**, the platform provides recommendation cards instead of forcing a fully generic template.

This is an important extension because it moves the system from **executing automation** to also **supporting automation authoring**.

---

## Slide 5 - Benchmark Design Logic

**PPT title:** `Benchmark Design Logic`

**Script:**

There are four key design ideas behind the benchmark.

First, both paths are measured in the **same LAN** and share the **same Raspberry Pi hub**.

Second, the runs are **repeatable**. I use scripts, numbered requests, fixed intervals, and CSV logging.

Third, every request needs an **explicit acknowledgement event**, so each sample has a clear completion signal.

Fourth, I analyze the **distribution**, not only the average. This includes mean, median, P95, P99, max, and time-series behavior.

The benchmark should therefore be interpreted as a **system-level end-to-end evaluation** of the deployed stack.

---

## Slide 6 - Measurement Path 1: MQTT RTT

**PPT title:** `Measurement Path 1: MQTT RTT`

**Script:**

For the MQTT side, the path is:

**PC script -> Mosquitto -> ESP8266 -> Mosquitto -> PC**

This path is clean to measure because the MQTT node supports a **ping and pong style request-response pattern** through MQTT topics.

The script records request id, send time, RTT in milliseconds, and success status.

So the MQTT path gives a straightforward end-to-end RTT measurement inside the LAN.

---

## Slide 7 - Measurement Path 2: Zigbee via Home Assistant

**PPT title:** `Measurement Path 2: Zigbee via Home Assistant`

**Script:**

For the Zigbee side, the path is:

**PC script -> Home Assistant REST API -> ZHA -> Zigbee device -> Home Assistant state update -> PC**

The main Zigbee sensor path does not naturally provide an immediate reply for repeated RTT probing.

I first tried a sensor-style refresh method, but it produced only timeouts.

So I used a **dedicated ZHA on/off endpoint**, because it provides a forced and observable acknowledgement event.

This means the Zigbee baseline measures the **real HA/ZHA control chain**, not just the radio hop in isolation.

---

## Slide 8 - Fairness, Scope, and Caveats

**PPT title:** `Fairness, Scope, and Caveats`

**Script:**

This slide explains how the comparison should be interpreted fairly.

Both sides share the same LAN, the same Raspberry Pi hub, and the same scripted repeated-test workflow.

But the acknowledgement events are different:
- MQTT uses a **pong response topic**,
- Zigbee uses the **target state becoming visible in Home Assistant**.

So the benchmark is fair for discussing **real smart-home control responsiveness**.

However, I should not overclaim it as a pure radio microbenchmark, because the Zigbee result includes **REST, Home Assistant, ZHA, and state propagation overhead**.

---

## Slide 9 - Results Overview: Statistics

**PPT title:** `Results Overview: Statistics`

**Script:**

Both paths completed **300 trials** with **0% loss**.

For MQTT RTT:
- mean is **94.5 ms**,
- median is **76.2 ms**,
- P95 is **165.0 ms**,
- P99 is **1083.7 ms**.

For Zigbee ZHA on and off:
- mean is **140.1 ms**,
- median is **54.1 ms**,
- P95 is **139.2 ms**,
- P99 is **2596.8 ms**.

The key point is that Zigbee is competitive in the typical case, but MQTT is much stronger in the tail.

---

## Slide 10 - CDF View: Typical Response vs Tail

**PPT title:** `CDF View: Typical Response vs Tail`

**Script:**

The CDF makes this easier to interpret.

Both curves rise steeply below **200 milliseconds**, which means both paths are usually responsive.

But at the tail, the separation becomes clear:
- MQTT completes earlier,
- while Zigbee stretches to the right because of a few multi-second outliers.

So median alone is not enough. In smart homes, **tail behavior matters** because users notice occasional slow responses strongly.

---

## Slide 11 - Time-Series View: Where the Outliers Appear

**PPT title:** `Time-Series View: Where the Outliers Appear`

**Script:**

The time-series plots show the same story in another way.

For MQTT, most samples remain low, with only a few isolated spikes.

For Zigbee, there are several much larger excursions approaching **3 seconds**.

In the baseline dataset:
- **9 out of 300** Zigbee trials exceeded **2 seconds**,
- MQTT had **4 out of 300** above **1 second**,
- and **none** above **2 seconds**.

So Zigbee is not usually slow, but it is more vulnerable to occasional severe delay events in this deployed control chain.

---

## Slide 12 - Result Analysis: What the Logs Suggest

**PPT title:** `Result Analysis: What the Logs Suggest`

**Script:**

There are three key readings here.

First, MQTT is **not simply faster everywhere**. Its main advantage is **tail stability**.

Second, Zigbee median latency is **54.1 milliseconds**, which means the typical case is actually competitive.

Third, the detailed Zigbee logs suggest that much of the variance is introduced in the **Home Assistant and ZHA service chain**, not only in the final state polling step.

So the benchmark explains the **behaviour of the deployed stack**, not just the wireless protocol.

---

## Slide 13 - Conclusion & Q&A

**PPT title:** `Conclusion & Q&A`

**Script:**

To conclude, the updated project now has two strong outcomes.

First, the latency benchmark moves the project beyond a working demo by providing **reproducible quantitative evidence**.

Second, the platform now also supports **device-aware automation recommendation and reusable blueprints** inside Home Assistant.

So the project now demonstrates:
- local sensing,
- local communication,
- local automation execution,
- evidence-based latency evaluation,
- and guided automation design on the same integrated platform.

I would also state the limitations clearly.

The latency comparison is still an **end-to-end benchmark on a small deployed system**, and some automation suggestions remain **installation-specific recommendation cards** rather than fully generic blueprints.

Thank you very much for listening. I would be happy to answer any questions.

---

## Quick Mapping Table

| PPT Slide | Slide Title | Script Section |
|---|---|---|
| 1 | Title | Project introduction and presentation scope |
| 2 | Why These Results Matter | Motivation and significance of the updated results |
| 3 | System Under Test | Shared platform and integrated architecture |
| 4 | New Result: Device-Aware Automation Advisor | New automation recommendation contribution |
| 5 | Benchmark Design Logic | Benchmark methodology |
| 6 | Measurement Path 1: MQTT RTT | MQTT measurement path |
| 7 | Measurement Path 2: Zigbee via Home Assistant | Zigbee measurement path |
| 8 | Fairness, Scope, and Caveats | Fair interpretation of the comparison |
| 9 | Results Overview: Statistics | Summary metrics |
| 10 | CDF View: Typical Response vs Tail | Distribution interpretation |
| 11 | Time-Series View: Where the Outliers Appear | Outlier analysis |
| 12 | Result Analysis: What the Logs Suggest | Explanation of variance |
| 13 | Conclusion & Q&A | Final summary and closing |
