const configForm = document.getElementById("config-form");
const maskedConfig = document.getElementById("masked-config");
const configState = document.getElementById("config-state");
const configMessage = document.getElementById("config-message");
const saveConfigButton = document.getElementById("save-config-button");

function setPillState(element, text, kind = "neutral") {
  element.textContent = text;
  element.className = `pill${kind === "neutral" ? " neutral" : kind === "error" ? " error" : ""}`;
}

function setConfigStatus(text, kind = "neutral") {
  configMessage.textContent = text;
  setPillState(configState, kind === "success" ? "成功" : kind === "error" ? "失败" : kind === "loading" ? "保存中" : "待保存", kind === "success" ? "success" : kind === "error" ? "error" : "neutral");
}

function renderMaskedConfig(data) {
  maskedConfig.innerHTML = "";
  Object.entries(data).forEach(([key, value]) => {
    const item = document.createElement("li");
    item.textContent = `${key}: ${value || "(空)"}`;
    maskedConfig.appendChild(item);
  });
}

async function loadConfig() {
  try {
    const response = await fetch("/api/config");
    const payload = await response.json();
    if (!response.ok || !payload.success) {
      throw new Error(payload.message || "读取配置失败");
    }
    const data = payload.data;
    renderMaskedConfig(data);
    document.getElementById("APP_HOST").value = data.APP_HOST || "";
    document.getElementById("APP_PORT").value = data.APP_PORT || "";
    document.getElementById("APP_DEBUG").value = data.APP_DEBUG || "false";
    document.getElementById("UPLOAD_FOLDER").value = data.UPLOAD_FOLDER || "";
    document.getElementById("MINERU_API_BASE").value = data.MINERU_API_BASE || "";
  } catch (error) {
    maskedConfig.innerHTML = "<li>配置加载失败</li>";
    setConfigStatus(error.message || "配置加载失败。", "error");
  }
}

async function saveConfig(event) {
  event.preventDefault();
  saveConfigButton.disabled = true;
  setConfigStatus("正在写入 `.env.local`。", "loading");

  const payload = {};
  ["APP_HOST", "APP_PORT", "APP_DEBUG", "UPLOAD_FOLDER", "MINERU_API_BASE"].forEach((key) => {
    const value = document.getElementById(key).value.trim();
    payload[key] = value;
  });

  ["MINERU_TOKEN", "BAIDU_OCR_API_KEY"].forEach((key) => {
    const value = document.getElementById(key).value.trim();
    if (value) {
      payload[key] = value;
    }
  });

  try {
    const response = await fetch("/api/config", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const result = await response.json();
    if (!response.ok || !result.success) {
      throw new Error(result.message || "保存失败");
    }
    setConfigStatus(result.message || "配置已保存。", "success");
    document.getElementById("MINERU_TOKEN").value = "";
    document.getElementById("BAIDU_OCR_API_KEY").value = "";
    await loadConfig();
  } catch (error) {
    setConfigStatus(error.message || "保存失败。", "error");
  } finally {
    saveConfigButton.disabled = false;
  }
}

configForm.addEventListener("submit", saveConfig);
loadConfig();
