const healthPill = document.getElementById("health-pill");
const mineruStatus = document.getElementById("mineru-status");
const ocrStatus = document.getElementById("ocr-status");
const filesInput = document.getElementById("files");
const fileList = document.getElementById("file-list");
const fileCount = document.getElementById("file-count");
const convertForm = document.getElementById("convert-form");
const submitButton = document.getElementById("submit-button");
const resultState = document.getElementById("result-state");
const resultMessage = document.getElementById("result-message");
const warningList = document.getElementById("warning-list");
const downloadLink = document.getElementById("download-link");

function setPillState(element, text, kind = "neutral") {
  element.textContent = text;
  element.className = `pill${kind === "neutral" ? " neutral" : kind === "error" ? " error" : ""}`;
}

async function loadHealth() {
  try {
    const response = await fetch("/api/health");
    const payload = await response.json();
    if (!response.ok || !payload.success) {
      throw new Error(payload.message || "Health check failed");
    }
    const data = payload.data;
    setPillState(healthPill, "在线", "success");
    mineruStatus.textContent = data.mineru_configured ? "已配置" : "未配置";
    ocrStatus.textContent = data.baidu_ocr_configured ? "已配置" : "未配置";
  } catch (error) {
    setPillState(healthPill, "异常", "error");
    mineruStatus.textContent = "无法获取";
    ocrStatus.textContent = "无法获取";
  }
}

function renderFiles() {
  const files = Array.from(filesInput.files || []);
  fileCount.textContent = `${files.length} 张图片`;
  fileList.innerHTML = "";
  if (!files.length) {
    fileList.innerHTML = "<li>尚未选择文件</li>";
    return;
  }
  files.forEach((file) => {
    const item = document.createElement("li");
    item.textContent = `${file.name} · ${Math.round(file.size / 1024)} KB`;
    fileList.appendChild(item);
  });
}

function setResult(text, kind = "neutral") {
  resultMessage.textContent = text;
  setPillState(resultState, kind === "success" ? "成功" : kind === "error" ? "失败" : kind === "loading" ? "处理中" : "待执行", kind === "success" ? "success" : kind === "error" ? "error" : "neutral");
}

function renderWarnings(warnings) {
  warningList.innerHTML = "";
  if (!warnings || !warnings.length) {
    return;
  }
  warnings.forEach((warning) => {
    const item = document.createElement("li");
    item.textContent = warning;
    warningList.appendChild(item);
  });
}

async function startConversion(event) {
  event.preventDefault();
  const files = Array.from(filesInput.files || []);
  if (!files.length) {
    setResult("请先选择至少一张图片。", "error");
    return;
  }

  submitButton.disabled = true;
  downloadLink.classList.add("hidden");
  renderWarnings([]);
  setResult("后端正在分析图片并生成 PPTX，请稍候。", "loading");

  const formData = new FormData();
  files.forEach((file) => formData.append("files", file));

  const filename = document.getElementById("filename").value.trim();
  const extractorMethod = document.getElementById("extractor_method").value;
  const inpaintMethod = document.getElementById("inpaint_method").value;
  const maxDepth = document.getElementById("max_depth").value;
  const maxWorkers = document.getElementById("max_workers").value;

  if (filename) {
    formData.append("filename", filename);
  }
  formData.append("extractor_method", extractorMethod);
  formData.append("inpaint_method", inpaintMethod);
  formData.append("max_depth", maxDepth);
  formData.append("max_workers", maxWorkers);

  try {
    const response = await fetch("/api/convert", {
      method: "POST",
      body: formData,
    });
    const payload = await response.json();
    if (!response.ok || !payload.success) {
      throw new Error(payload.message || "转换失败");
    }

    const { filename: exportedName, download_url: downloadUrl, warnings } = payload.data;
    renderWarnings(warnings);
    setResult(`已生成 ${exportedName}，浏览器将自动开始下载。`, "success");
    downloadLink.href = downloadUrl;
    downloadLink.download = exportedName;
    downloadLink.classList.remove("hidden");
    downloadLink.click();
  } catch (error) {
    setResult(error.message || "转换失败，请稍后再试。", "error");
  } finally {
    submitButton.disabled = false;
  }
}

filesInput.addEventListener("change", renderFiles);
convertForm.addEventListener("submit", startConversion);
loadHealth();
