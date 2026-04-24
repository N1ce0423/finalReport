# Defense Presentation Speech Script

Project: **Building a Local MQTT Hub with Home Assistant Integration**  
Deck: `E:\FinalReport\PPT\Final_Defense_Presentation.pptx`  
Focus: **Latency benchmark of MQTT and Zigbee**  
Target duration: **about 12 to 15 minutes**

---

## Opening

Good afternoon. Today I will present my undergraduate project on a **local-first smart home hub**.

The main technical highlight I want to emphasize is the **end-to-end latency benchmark** that compares **MQTT over Wi-Fi** and **Zigbee**, because this part turns the project from a working prototype into an **evidence-based system study**.

---

## Slide 1 - Title

This project builds a local smart home hub based on **Raspberry Pi, Mosquitto, Home Assistant, MQTT, and Zigbee**.

The presentation will focus especially on **how I designed the latency comparison**, **what exactly was measured**, and **what the results mean for smart home system design**.

---

## Slide 2 - Why the Latency Benchmark Matters

The overall project goal is to build a **local-first smart home platform** that avoids cloud dependence, improves privacy, and supports heterogeneous devices.

However, if I only show that devices can connect and data can appear in Home Assistant, that is still only a functional demonstration.

The latency benchmark is important because it answers a stronger question:

**How responsive are the two local communication paths in the deployed system, and what trade-offs do they show?**

So this benchmark is a key contribution because it lets me compare:
- typical response,
- tail behavior,
- and practical design implications.

---

## Slide 3 - System Under Test

This slide shows the system being measured.

The **Raspberry Pi** is the central hub. It runs:
- **Mosquitto**,
- **Home Assistant**,
- and the **Zigbee coordinator**.

On the MQTT side, I use an **ESP8266 running Tasmota**.

On the Zigbee side, I use an **ESP32-C6** configured as a Zigbee device.

So the benchmark compares two paths inside the same local smart home platform, not two unrelated test setups.

---

## Slide 4 - Benchmark Design Logic

There are four key design ideas behind the benchmark.

First, both paths are measured in the **same LAN** and share the **same Raspberry Pi hub**.

Second, the runs are **repeatable**. I use scripts, numbered requests, fixed intervals, and CSV logging.

Third, each request needs an **explicit acknowledgement event**, so every sample has a clear completion signal.

Fourth, I analyze the **distribution**, not only the average. That means I look at mean, median, P95, P99, max, and time-series behavior.

The important interpretation is that this is a **system-level end-to-end benchmark**, not a pure physical-layer comparison.

---

## Slide 5 - Measurement Path 1: MQTT RTT

For the MQTT side, the path is:

**PC script -> Mosquitto -> ESP8266 -> Mosquitto -> PC**

This is a natural RTT path because the device supports a **ping/pong style request-response pattern** through MQTT topics.

That makes the acknowledgement event very clear.

The script records:
- request id,
- send time,
- RTT in milliseconds,
- and success status.

So the MQTT side is relatively straightforward to measure and gives a clean end-to-end RTT path inside the LAN.

---

## Slide 6 - Measurement Path 2: Zigbee via Home Assistant

For the Zigbee side, the path is:

**PC script -> Home Assistant REST API -> ZHA -> Zigbee device -> Home Assistant state update -> PC**

This path is different because the main Zigbee sensor path is event-driven and does not naturally provide an immediate reply for repeated RTT probing.

I first tried a sensor-style refresh method, but it produced only timeouts.

So I used a **dedicated ZHA on/off endpoint**, because it provides a forced and observable acknowledgement event.

This is important to explain clearly in the defense:

the Zigbee baseline measures the **real HA/ZHA control chain**, not just the radio hop by itself.

---

## Slide 7 - Fairness, Scope, and Caveats

This slide explains how the comparison should be interpreted fairly.

Both sides share:
- the same LAN,
- the same Raspberry Pi hub,
- and a scripted repeated-test workflow.

But the acknowledgement events are different:
- MQTT uses a **pong response topic**,
- Zigbee uses the **target state becoming visible in Home Assistant**.

So this is fair for discussing **real smart home control responsiveness**.

At the same time, I should not overclaim it as a pure radio microbenchmark, because the Zigbee result includes **REST, Home Assistant, ZHA, and state propagation overhead**.

---

## Slide 8 - Results Overview: Statistics

Now we move to the quantitative results.

Both paths completed **300 trials** with **0% loss**.

For MQTT RTT:
- mean is **94.5 ms**,
- median is **76.2 ms**,
- P95 is **165.0 ms**,
- P99 is **1083.7 ms**.

For Zigbee ZHA on/off:
- mean is **140.1 ms**,
- median is **54.1 ms**,
- P95 is **139.2 ms**,
- P99 is **2596.8 ms**.

So at first glance, the interesting point is that Zigbee is actually **competitive in the typical case**, but MQTT is much stronger in the **tail**.

---

## Slide 9 - CDF View: Typical Response vs Tail

The CDF makes this easier to see.

On the left side of the graph, both curves rise steeply below **200 ms**, which means both paths are usually responsive.

But at the tail, the separation becomes clear:
- the MQTT curve completes much earlier,
- while the Zigbee curve extends to the right because of a few multi-second outliers.

So the CDF tells us that looking only at median or even P95 can be misleading.

In smart homes, **tail behavior matters**, because users notice occasional slow responses very strongly.

---

## Slide 10 - Time-Series View: Where the Outliers Appear

The time-series plots show the same story in another way.

For MQTT, most samples remain low, with only a few isolated spikes.

For Zigbee, there are several much larger excursions approaching **3 seconds**.

In the baseline dataset:
- **9 out of 300** Zigbee trials exceeded **2 seconds**,
- while MQTT had **4 out of 300** above **1 second**,
- and **none** above **2 seconds**.

So Zigbee is not usually slow, but it is more vulnerable to occasional severe delay events in this deployed control chain.

---

## Slide 11 - Result Analysis: What the Logs Suggest

This slide is the key interpretation.

First, MQTT is **not simply faster everywhere**. Its main advantage is **stability of the tail**.

Second, Zigbee median latency is **54.1 ms**, which shows that the typical case is actually competitive.

Third, detailed Zigbee logs give more insight:
- median service-call portion is **45.7 ms**,
- median post-service state update is only **6.2 ms**,
- and post-service P95 is **42.6 ms**.

This suggests that much of the variance is introduced in the **Home Assistant / ZHA service chain**, not only in the final state polling step.

That means the benchmark is useful because it explains the **behavior of the deployed stack**, not just the wireless protocol in isolation.

---

## Slide 12 - Conclusion & Q&A

To conclude, the latency benchmark strengthens the whole project in three ways.

First, it moves the project beyond a working demo by providing **reproducible quantitative evidence**.

Second, it shows that both MQTT and Zigbee are responsive locally, but they have **different distribution profiles**.

Third, it supports a practical design conclusion:
- **MQTT** is the more predictable control path,
- while **Zigbee** remains attractive for low-power smart home devices.

I would also state the limitation clearly:

this is an **end-to-end benchmark on a small deployed system**, and the Zigbee baseline uses a **ZHA on/off endpoint** rather than raw radio timing.

Thank you. I am happy to answer any questions.
