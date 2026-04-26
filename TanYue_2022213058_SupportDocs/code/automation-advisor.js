class AutomationAdvisorPanel extends HTMLElement {
  set hass(hass) {
    this._hass = hass;
    this._render();
  }

  connectedCallback() {
    this._render();
  }

  _escape(text) {
    return String(text ?? "")
      .replaceAll("&", "&amp;")
      .replaceAll("<", "&lt;")
      .replaceAll(">", "&gt;")
      .replaceAll('"', "&quot;")
      .replaceAll("'", "&#39;");
  }

  _friendly(entity) {
    return entity.attributes.friendly_name || entity.entity_id;
  }

  _filterStates(predicate) {
    return Object.values(this._hass?.states || {}).filter(predicate);
  }

  _looksLikeTasmotaEntity(entity) {
    const text = `${entity.entity_id} ${entity.attributes.friendly_name || ""}`.toLowerCase();
    return ["tasmota", "sonoff", "esp", "esp8266", "dht"].some((keyword) => text.includes(keyword));
  }

  _collectSummary() {
    const lights = this._filterStates((state) => state.entity_id.startsWith("light."));
    const switches = this._filterStates((state) => state.entity_id.startsWith("switch."));
    const fans = this._filterStates((state) => state.entity_id.startsWith("fan."));
    const climates = this._filterStates((state) => state.entity_id.startsWith("climate."));
    const persons = this._filterStates((state) => state.entity_id.startsWith("person."));

    const motionSensors = this._filterStates((state) => {
      if (!state.entity_id.startsWith("binary_sensor.")) return false;
      const cls = state.attributes.device_class;
      return ["motion", "occupancy", "presence"].includes(cls);
    });

    const openingSensors = this._filterStates((state) => {
      if (!state.entity_id.startsWith("binary_sensor.")) return false;
      const cls = state.attributes.device_class;
      return ["door", "window", "opening"].includes(cls);
    });

    const temperatureSensors = this._filterStates((state) => {
      if (!state.entity_id.startsWith("sensor.")) return false;
      const cls = state.attributes.device_class;
      const unit = state.attributes.unit_of_measurement;
      return cls === "temperature" || unit === "°C" || unit === "°F";
    });

    const humiditySensors = this._filterStates((state) => {
      if (!state.entity_id.startsWith("sensor.")) return false;
      const cls = state.attributes.device_class;
      const unit = state.attributes.unit_of_measurement;
      return cls === "humidity" || unit === "%";
    });

    const tasmotaTemperatureSensors = temperatureSensors.filter((state) => this._looksLikeTasmotaEntity(state));
    const tasmotaHumiditySensors = humiditySensors.filter((state) => this._looksLikeTasmotaEntity(state));

    return {
      lights,
      switches,
      fans,
      climates,
      persons,
      motionSensors,
      openingSensors,
      temperatureSensors,
      humiditySensors,
      tasmotaTemperatureSensors,
      tasmotaHumiditySensors,
    };
  }

  _sampleNames(entities, limit = 3) {
    return entities
      .slice(0, limit)
      .map((entity) => this._escape(this._friendly(entity)))
      .join(" / ");
  }

  _buildSuggestions(summary) {
    const allActuators = summary.fans.concat(summary.switches);
    const actuatorCount = allActuators.length;
    const suggestions = [];

    if (summary.motionSensors.length && summary.lights.length) {
      suggestions.push({
        title: "人体移动时自动开灯",
        blueprint: "Built-in: Motion-activated Light",
        why: `检测到 ${summary.motionSensors.length} 个移动传感器和 ${summary.lights.length} 盏灯。`,
        entities: `${this._sampleNames(summary.motionSensors)} -> ${this._sampleNames(summary.lights)}`,
        description:
          "适合走廊、卫生间、玄关等区域。有人移动时亮灯，无人后延时关闭。",
      });
    }

    if (summary.openingSensors.length && summary.lights.length) {
      suggestions.push({
        title: "门窗打开后在夜间自动开灯",
        blueprint: "Codex: Door opens after sunset turns on light",
        why: `检测到 ${summary.openingSensors.length} 个门窗传感器和 ${summary.lights.length} 盏灯。`,
        entities: `${this._sampleNames(summary.openingSensors)} -> ${this._sampleNames(summary.lights)}`,
        description:
          "适合入户门、阳台门或窗边场景。夜间开门时自动亮灯，关闭后延时熄灭。",
      });
    }

    if (summary.temperatureSensors.length && actuatorCount) {
      suggestions.push({
        title: "温度超过阈值时自动开启风扇或开关",
        blueprint: "Codex: Temperature threshold controls fan or switch",
        why: `检测到 ${summary.temperatureSensors.length} 个温度传感器，以及 ${actuatorCount} 个可控风扇/开关。`,
        entities: `${this._sampleNames(summary.temperatureSensors)} -> ${this._sampleNames(allActuators)}`,
        description:
          "适合风扇、排风扇、继电器或散热设备。支持高阈值开启、低阈值关闭。",
      });
    }

    if (summary.humiditySensors.length && actuatorCount) {
      suggestions.push({
        title: "湿度过高时自动开启排风或除湿设备",
        blueprint: "Codex: Humidity threshold controls fan or switch",
        why: `检测到 ${summary.humiditySensors.length} 个湿度传感器，以及 ${actuatorCount} 个可控风扇/开关。`,
        entities: `${this._sampleNames(summary.humiditySensors)} -> ${this._sampleNames(allActuators)}`,
        description:
          "适合卫生间、厨房、储物间等区域。支持高阈值开启、低阈值关闭。",
      });
    }

    if (summary.temperatureSensors.length && summary.humiditySensors.length && actuatorCount) {
      suggestions.push({
        title: "温湿度过高时联动风扇或开关",
        blueprint: "Codex: Temperature or humidity threshold controls fan or switch",
        why: `检测到 ${summary.temperatureSensors.length} 个温度传感器、${summary.humiditySensors.length} 个湿度传感器，以及 ${actuatorCount} 个可控风扇/开关。`,
        entities: `温度: ${this._sampleNames(summary.temperatureSensors)} | 湿度: ${this._sampleNames(summary.humiditySensors)} -> ${this._sampleNames(allActuators)}`,
        description:
          "适合卧室、实验箱、储物空间等同时受温度和湿度影响的场景。任一指标过高时开启设备，恢复正常后再关闭。",
      });
    }

    if (summary.motionSensors.length && summary.switches.length) {
      suggestions.push({
        title: "人体移动时自动开启插座或继电器",
        blueprint: "Codex: Motion controls switch or relay",
        why: `检测到 ${summary.motionSensors.length} 个移动传感器和 ${summary.switches.length} 个 switch 实体。`,
        entities: `${this._sampleNames(summary.motionSensors)} -> ${this._sampleNames(summary.switches)}`,
        description:
          "适合小夜灯插座、香薰机、排风继电器等设备。检测到人体时自动开启，无人后延时关闭。",
      });
    }

    if (summary.openingSensors.length) {
      suggestions.push({
        title: "门磁触发报警通知",
        blueprint: "Codex: Opening sensor alert notification",
        why: `检测到 ${summary.openingSensors.length} 个门窗传感器。`,
        entities: this._sampleNames(summary.openingSensors),
        description:
          "适合门磁、窗磁等场景。门窗被打开时在 Home Assistant 中生成报警通知，便于后续扩展为联动告警。",
      });
    }

    if (summary.openingSensors.length && summary.climates.length) {
      suggestions.push({
        title: "门窗打开时暂停空调",
        blueprint: "Idea only",
        why: `检测到 ${summary.openingSensors.length} 个门窗传感器和 ${summary.climates.length} 个 climate 实体。`,
        entities: `${this._sampleNames(summary.openingSensors)} -> ${this._sampleNames(summary.climates)}`,
        description:
          "适合节能场景。门窗打开时暂停空调，关闭后再恢复运行。",
      });
    }

    if (summary.tasmotaTemperatureSensors.length && summary.tasmotaHumiditySensors.length && actuatorCount) {
      suggestions.push({
        title: "Tasmota 温湿度设备与风扇/OLED 联动",
        blueprint: "Idea only",
        why: `检测到 ${summary.tasmotaTemperatureSensors.length} 个 Tasmota/ESP 风格温度传感器、${summary.tasmotaHumiditySensors.length} 个 Tasmota/ESP 风格湿度传感器，以及 ${actuatorCount} 个可控风扇/开关。`,
        entities: `温度: ${this._sampleNames(summary.tasmotaTemperatureSensors)} | 湿度: ${this._sampleNames(summary.tasmotaHumiditySensors)} -> ${this._sampleNames(allActuators)}`,
        description:
          "适合你的 Tasmota 温湿度节点。可在温湿度异常时联动风扇，并进一步通过 MQTT/Tasmota 显示命令更新 OLED 内容。",
      });
    }

    if (summary.persons.length && actuatorCount) {
      suggestions.push({
        title: "离家/回家模式",
        blueprint: "Codex: Home away mode controls selected devices",
        why: `检测到 ${summary.persons.length} 个 person 实体，以及 ${actuatorCount} 个可控风扇/开关。`,
        entities: `${this._sampleNames(summary.persons)} -> ${this._sampleNames(allActuators)}`,
        description:
          "适合离家自动关闭设备、回家自动恢复的场景。可以用于灯、插座、风扇等常见负载。",
      });
    }

    return suggestions;
  }

  _stat(label, value) {
    return `<div class="stat"><div class="stat-label">${label}</div><div class="stat-value">${value}</div></div>`;
  }

  _render() {
    if (!this._hass) return;

    const summary = this._collectSummary();
    const suggestions = this._buildSuggestions(summary);
    const stats = [
      ["灯", summary.lights.length],
      ["开关", summary.switches.length],
      ["风扇", summary.fans.length],
      ["空调", summary.climates.length],
      ["人员", summary.persons.length],
      ["人体传感器", summary.motionSensors.length],
      ["门窗传感器", summary.openingSensors.length],
      ["温度传感器", summary.temperatureSensors.length],
      ["湿度传感器", summary.humiditySensors.length],
    ];

    const suggestionHtml = suggestions.length
      ? suggestions
          .map(
            (item, index) => `
              <div class="card">
                <div class="card-index">建议 ${index + 1}</div>
                <h2>${this._escape(item.title)}</h2>
                <div class="meta"><strong>推荐原因：</strong>${this._escape(item.why)}</div>
                <div class="meta"><strong>匹配实体：</strong>${item.entities || "未列出"}</div>
                <div class="meta"><strong>建议模板：</strong>${this._escape(item.blueprint)}</div>
                <p>${this._escape(item.description)}</p>
              </div>
            `
          )
          .join("")
      : `
        <div class="card empty">
          <h2>暂时没有可推荐的预设</h2>
          <p>当前设备组合还不足以匹配预设规则。接入更多传感器或执行器后，这里会自动出现建议。</p>
        </div>
      `;

    this.innerHTML = `
      <style>
        :host {
          display: block;
          padding: 24px;
          box-sizing: border-box;
          background: var(--primary-background-color);
          color: var(--primary-text-color);
        }
        .wrap {
          max-width: 1100px;
          margin: 0 auto;
        }
        .hero {
          background: linear-gradient(135deg, rgba(33, 150, 243, 0.16), rgba(0, 150, 136, 0.12));
          border: 1px solid var(--divider-color);
          border-radius: 20px;
          padding: 24px;
          margin-bottom: 20px;
        }
        h1 {
          margin: 0 0 8px;
          font-size: 28px;
          line-height: 1.2;
        }
        p {
          line-height: 1.6;
        }
        .stats {
          display: grid;
          grid-template-columns: repeat(auto-fit, minmax(120px, 1fr));
          gap: 12px;
          margin: 20px 0 24px;
        }
        .stat {
          background: var(--card-background-color);
          border: 1px solid var(--divider-color);
          border-radius: 16px;
          padding: 14px;
        }
        .stat-label {
          font-size: 13px;
          color: var(--secondary-text-color);
          margin-bottom: 6px;
        }
        .stat-value {
          font-size: 28px;
          font-weight: 700;
        }
        .grid {
          display: grid;
          grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
          gap: 16px;
        }
        .card {
          background: var(--card-background-color);
          border: 1px solid var(--divider-color);
          border-radius: 18px;
          padding: 18px;
          box-shadow: var(--ha-card-box-shadow, none);
        }
        .card-index {
          display: inline-block;
          font-size: 12px;
          font-weight: 700;
          letter-spacing: 0.04em;
          text-transform: uppercase;
          color: var(--primary-color);
          margin-bottom: 10px;
        }
        .card h2 {
          margin: 0 0 10px;
          font-size: 20px;
          line-height: 1.3;
        }
        .meta {
          margin-bottom: 8px;
          line-height: 1.5;
        }
        .hint {
          margin-top: 20px;
          background: var(--card-background-color);
          border: 1px dashed var(--divider-color);
          border-radius: 16px;
          padding: 16px;
        }
        code {
          background: rgba(127, 127, 127, 0.16);
          padding: 2px 6px;
          border-radius: 8px;
          font-family: ui-monospace, SFMono-Regular, Consolas, monospace;
        }
      </style>
      <div class="wrap">
        <div class="hero">
          <h1>Automation Advisor</h1>
          <p>这个页面会根据你当前已经接入 Home Assistant 的设备类型，自动推荐适合的自动化模板。</p>
        </div>
        <div class="stats">
          ${stats.map(([label, value]) => this._stat(this._escape(label), value)).join("")}
        </div>
        <div class="grid">
          ${suggestionHtml}
        </div>
        <div class="hint">
          <p><strong>使用方式：</strong>先在这个页面查看建议，再进入 <code>Settings -> Automations & scenes -> Blueprints</code>，选择对应模板创建自动化。</p>
          <p><strong>说明：</strong>内置的 <code>Motion-activated Light</code> 已经存在。</p>
        </div>
      </div>
    `;
  }
}

customElements.define("automation-advisor-panel", AutomationAdvisorPanel);
