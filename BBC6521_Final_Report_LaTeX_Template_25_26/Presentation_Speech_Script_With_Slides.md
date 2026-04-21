# Presentation Speech Script With Slide Mapping

Project: **Building a Local MQTT Hub with Home Assistant Integration**  
Suggested speaking time: **10-15 minutes**

This script is written to match the PowerPoint file `Final_Project_Presentation.pptx`.

---

## Slide 1 - Title

**PPT title:** `Building a Local MQTT Hub with Home Assistant Integration`

**Script:**

My project is titled **Building a Local MQTT Hub with Home Assistant Integration**.

This project focuses on designing and implementing a **local-first smart home hub** that can operate independently of external cloud services. Instead of relying on vendor platforms or remote servers, the aim is to keep sensing, communication, monitoring, and automation inside the local network.

In this presentation, I will give a clear overview of the project, including my aims, the progress made so far, the main findings and results, and my plan for completing the remaining work.

---

## Slide 2 - Motivation and Project Aims

**PPT title:** `1. Motivation and Project Aims`

**Script:**

The motivation for this project comes from several weaknesses in many commercial smart home systems.

First, many of them depend heavily on cloud services. This can increase control latency and reduce reliability when the internet connection is unstable or unavailable.

Second, cloud-based processing raises privacy concerns, because domestic data such as temperature patterns, device usage, or occupancy-related behaviour may be processed outside the home network.

Third, many smart home ecosystems are fragmented and vendor-specific, which makes it harder to integrate heterogeneous devices.

Because of these issues, I wanted to explore whether it is possible to build a practical, low-cost, and privacy-oriented smart home platform using open-source software and commodity hardware.

So the project had four main aims.

The first aim was to build a **local-first system**, where the essential functions remain available even during internet outages.

The second aim was to support **heterogeneous device integration**, especially both **MQTT over Wi-Fi** and **Zigbee**.

The third aim was to enable **real-time monitoring and local automation** with low-latency communication.

And the fourth aim was to ensure that the system remains **extensible, resilient, and privacy-aware**.

---

## Slide 3 - Overall System Architecture

**PPT title:** `2. Overall System Architecture`

**Script:**

This slide shows the overall architecture of the system.

At the center is the **Raspberry Pi**, which acts as the local hub. It hosts three key functions: the **Mosquitto MQTT broker**, **Home Assistant**, and access to the **Zigbee coordinator** through a Zigbee USB dongle.

On the Wi-Fi side, I used an **ESP8266** running **Tasmota**. This node is connected to a **DHT11 temperature and humidity sensor** and an **SSD1306 OLED display**. It collects sensor data and publishes telemetry to the MQTT broker.

On the Zigbee side, I used an **ESP32-C6** configured as a **Zigbee end device**. This node transmits sensor data through the Zigbee network to the coordinator on the Raspberry Pi.

In the current prototype, these two boards mainly serve as **representative demo nodes**—one MQTT node and one Zigbee node—to validate end-to-end integration. Because the hub is built on standard protocols and Home Assistant, the same architecture can interoperate with **many other MQTT and Zigbee smart-home devices**, such as sensors, switches, plugs, and lights.

At the application layer, **Home Assistant** receives data from both communication paths, converts them into entities, visualizes them through a dashboard, and uses them in local automation logic.

So overall, the architecture combines **two communication paths** within **one local control platform**.

---

## Slide 4 - Progress and Implementation So Far

**PPT title:** `3. Progress and Implementation So Far`

**Script:**

In terms of progress, the project has moved from concept to a working integrated prototype.

The first major stage was **infrastructure deployment**. I configured the Raspberry Pi as the host platform and deployed both Mosquitto and Home Assistant.

The second stage was **broker configuration and reliability support**. I enabled authentication, controlled topic access, retained messages, and Last Will and Testament messages to improve security and state awareness.

The third stage was the **Wi-Fi MQTT subsystem**. I flashed Tasmota onto the ESP8266, configured the DHT11 sensor and OLED display, connected the device to the local Wi-Fi network, and set it to publish telemetry to the MQTT broker.

The fourth stage was the **Zigbee integration**, which was one of the most important developments in the project. I added a Zigbee USB dongle to the Raspberry Pi as the coordinator and configured the ESP32-C6 as a Zigbee end device.

The fifth stage was **application-layer integration** in Home Assistant. I mapped the MQTT and Zigbee data into entities and created a dashboard for local monitoring.

Finally, I implemented **local automation logic**, so that sensor values can trigger actions locally through Home Assistant.

So at this stage, the core system is already implemented and functional.

---

## Slide 5 - Demonstration of the Integrated Platform

**PPT title:** `4. Demonstration of the Integrated Platform`

**Script:**

This slide shows the Home Assistant dashboard used in the final system.

One important point here is that the dashboard presents data from both the MQTT-based Wi-Fi path and the Zigbee path in one local interface.

This means the platform is not just receiving packets at a low level. Instead, it is converting the incoming telemetry into meaningful Home Assistant entities that can be monitored and used in automation.

The dashboard therefore demonstrates successful end-to-end integration, from physical sensing, to local transmission, to entity creation, and finally to user-facing monitoring.

So this confirms that the project works as a usable **local smart home platform**, rather than just a collection of separate hardware experiments.

---

## Slide 6 - Main Findings and Results

**PPT title:** `5. Main Findings and Results`

**Script:**

There are four main findings that I would like to highlight.

First, the **MQTT-based Wi-Fi path** was successfully verified. The ESP8266 was able to collect temperature and humidity data from the DHT11 sensor and publish it reliably to the Mosquitto broker.

Second, the **Zigbee path** was also successfully verified. The ESP32-C6 joined the Zigbee network correctly and delivered sensor data through the coordinator on the Raspberry Pi.

Third, **Home Assistant entity integration** was successful. Data from both communication paths were normalized into the same entity model, which means the application layer could treat them as part of one unified smart home environment.

Fourth, the project successfully demonstrated a **local automation loop**. The system did not only monitor sensor values, but also used them to trigger control logic locally.

These results are important because they show that a **privacy-oriented, cloud-independent smart home platform** is technically feasible using low-cost hardware and open-source software.

Another important result is that **MQTT over Wi-Fi and Zigbee complemented each other well**. MQTT over Wi-Fi was very useful for flexible development and debugging, while Zigbee extended the system toward low-power sensing and more realistic smart home deployment.

---

## Slide 7 - Challenges and Current Limitations

**PPT title:** `6. Challenges and Current Limitations`

**Script:**

Although the project achieved its main objectives, several challenges were also observed.

The first challenge was **device reconnection delay** after reboot or power cycling, especially on the Wi-Fi side. Reconnection depends on Wi-Fi scanning, network negotiation, and MQTT socket re-establishment, so there can be a delay before the node becomes fully available again.

The second challenge was the **silent node or stale state problem**. During recovery, the platform may temporarily hold outdated assumptions about device state or availability.

The third limitation is that the current evaluation is mainly **functional rather than deeply quantitative**. In other words, the system clearly works, but I have not yet completed a more formal measurement of latency, reconnection time, or long-term delivery reliability.

The fourth limitation is that the current prototype is still relatively **small in scale**, with a limited number of nodes.

In other words, the current demonstration uses one representative MQTT node and one representative Zigbee node. Scaling to more commercial devices is mainly an engineering and evaluation task, rather than a redesign of the core architecture.

To mitigate some of these issues, I introduced **static IP assignment**, **MQTT retained messages**, and **Last Will and Testament messages**. These helped improve state recovery and device availability awareness.

So overall, the project is functional and convincing as a prototype, but reliability and recovery behaviour remain important refinement areas.

---

## Slide 8 - Plan for Completing the Remaining Work

**PPT title:** `7. Plan for Completing the Remaining Work`

**Script:**

The remaining work is not about building the system from scratch anymore, because the core architecture is already in place.

Instead, the next stage is about strengthening the project in several ways.

First, I plan to add **more quantitative evaluation**, including measurements of end-to-end latency, reconnection time, delivery reliability, and automation consistency.

Second, I plan to extend the system to **more devices and more rooms** in order to test scalability more thoroughly.

Third, I plan to improve **security hardening**, for example through tighter access control and more formalized device provisioning procedures.

Fourth, I plan to improve **reliability**, especially fault recovery and state synchronization during reconnection.

And finally, I plan to develop **richer automation logic**, moving beyond simple threshold-based rules toward multi-condition and context-aware automation.

So the remaining work mainly focuses on improving evidence, robustness, and scalability.

---

## Slide 9 - Conclusion

**PPT title:** `8. Conclusion`

**Script:**

To conclude, this project successfully designed and implemented a **local smart home hub** based on **Raspberry Pi, Mosquitto, Home Assistant, MQTT over Wi-Fi, and Zigbee**.

It achieved the main aims of the project by delivering local sensing, local message routing, dashboard visualization, and local automation in one integrated platform.

It also demonstrated that **multi-protocol integration** is feasible with low-cost open-source components, and that a local-first architecture can provide a practical alternative to cloud-dependent smart home systems.

At the same time, the project also highlighted important challenges, especially in reconnection behaviour, state consistency, and long-term robustness.

Overall, I believe this project makes a meaningful contribution both as a working implementation and as a feasibility study of a privacy-oriented local smart home architecture.

Thank you very much for listening. I would be happy to answer any questions.

---

## Quick Mapping Table

| PPT Slide | Slide Title | Script Section |
|---|---|---|
| 1 | Title | Introduction and presentation overview |
| 2 | Motivation and Project Aims | Motivation, problem statement, and project aims |
| 3 | Overall System Architecture | System components and architecture explanation |
| 4 | Progress and Implementation So Far | Work completed and implementation progress |
| 5 | Demonstration of the Integrated Platform | Dashboard and integrated platform demonstration |
| 6 | Main Findings and Results | Main results and significance |
| 7 | Challenges and Current Limitations | Limitations, challenges, and mitigation |
| 8 | Plan for Completing the Remaining Work | Next steps and future completion plan |
| 9 | Conclusion | Final summary and closing |
