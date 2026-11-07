/**
 * PROYECTO FINAL: TRES PIPELINES DEVOPS EN AWS
 * Archivo: aplicacion/frontend/app.js
 * Descripción: Cliente JS que consume en tiempo real la API REST del Backend
 *              a través del Reverse Proxy de Nginx (/api/health, /api/pipelines, /api/services)
 */

const API_BASE = "/api";

const connBadge = document.getElementById("conn-badge");
const connText = document.getElementById("conn-text");
const btnRefresh = document.getElementById("btn-refresh");

const metricStatus = document.getElementById("metric-status");
const metricService = document.getElementById("metric-service");
const metricRegion = document.getElementById("metric-region");
const metricOrchestrator = document.getElementById("metric-orchestrator");
const metricHostname = document.getElementById("metric-hostname");
const metricPython = document.getElementById("metric-python");
const metricUptime = document.getElementById("metric-uptime");
const metricRequests = document.getElementById("metric-requests");

const pipelinesGrid = document.getElementById("pipelines-grid");
const servicesTbody = document.getElementById("services-tbody");
const servicesCountBadge = document.getElementById("services-count-badge");
const serviceForm = document.getElementById("service-form");
const healthJsonPreview = document.getElementById("health-json-preview");
const latencyBadge = document.getElementById("latency-badge");
const toastMsg = document.getElementById("toast-msg");

function showToast(text) {
  toastMsg.textContent = text;
  toastMsg.classList.remove("hidden");
  setTimeout(() => {
    toastMsg.classList.add("hidden");
  }, 3500);
}

/**
 * 1. Consulta GET /api/health y actualiza indicadores de telemetría
 */
async function fetchHealth() {
  const t0 = performance.now();
  try {
    const res = await fetch(`${API_BASE}/health`);
    const latency = Math.round(performance.now() - t0);
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const data = await res.json();

    connBadge.className = "badge badge-online";
    connText.textContent = "Backend API Conectado (200 OK)";
    latencyBadge.textContent = `${latency} ms`;

    metricStatus.textContent = data.status.toUpperCase();
    metricService.textContent = `${data.service} (v${data.version})`;
    metricRegion.textContent = data.region;
    metricOrchestrator.textContent = data.orchestrator;
    metricHostname.textContent = data.container_hostname;
    metricPython.textContent = `Python ${data.python_version} · FastAPI`;
    metricUptime.textContent = `${data.uptime_seconds}s`;
    metricRequests.textContent = `${data.total_requests_served} peticiones HTTP servidas`;

    healthJsonPreview.textContent = JSON.stringify(data, null, 2);
  } catch (err) {
    connBadge.className = "badge badge-offline";
    connText.textContent = "Error de conexión con Backend";
    metricStatus.textContent = "OFFLINE";
    healthJsonPreview.textContent = `Error contactando ${API_BASE}/health: ${err.message}`;
  }
}

/**
 * 2. Consulta GET /api/pipelines y pinta las tarjetas de los 3 Pipelines
 */
async function fetchPipelines() {
  try {
    const res = await fetch(`${API_BASE}/pipelines`);
    if (!res.ok) return;
    const data = await res.json();

    pipelinesGrid.innerHTML = data.pipelines
      .map(
        (p) => `
      <div class="pipeline-card">
        <div class="pipeline-card-top">
          <h3>${p.name}</h3>
          <span class="status-pill status-OPERATIONAL">${p.status}</span>
        </div>
        <div class="pipeline-tools">
          ${p.tools.map((t) => `<span class="tool-chip">${t}</span>`).join("")}
        </div>
        <ul class="pipeline-list">
          ${p.resources.map((r) => `<li>${r}</li>`).join("")}
        </ul>
      </div>
    `
      )
      .join("");
  } catch (err) {
    console.error("Error cargando pipelines:", err);
  }
}

/**
 * 3. Consulta GET /api/services y actualiza la tabla CRUD
 */
async function fetchServices() {
  try {
    const res = await fetch(`${API_BASE}/services`);
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const items = await res.json();

    servicesCountBadge.textContent = `${items.length} componentes activos`;

    if (items.length === 0) {
      servicesTbody.innerHTML = `<tr><td colspan="5" class="empty-cell">No hay servicios registrados.</td></tr>`;
      return;
    }

    servicesTbody.innerHTML = items
      .map(
        (item) => `
      <tr>
        <td class="font-mono">#${item.id}</td>
        <td>
          <div class="svc-title">${escapeHtml(item.name)}</div>
          <div class="svc-meta">${escapeHtml(item.component_type)} · ${escapeHtml(item.owner)}</div>
        </td>
        <td>
          <div class="svc-title"><code>${escapeHtml(item.version_tag)}</code></div>
          <div class="svc-meta">${escapeHtml(item.cpu_Memory)}</div>
        </td>
        <td>
          <span class="status-pill status-${escapeHtml(item.status)}">${escapeHtml(item.status)}</span>
        </td>
        <td>
          <div class="actions-cell">
            <button class="btn btn-sm btn-toggle" onclick="cycleStatus(${item.id}, '${item.status}')" title="Cambiar Estado (PUT)">
              🔁 Estado
            </button>
            <button class="btn btn-sm btn-danger" onclick="deleteService(${item.id})" title="Eliminar (DELETE)">
              🗑️
            </button>
          </div>
        </td>
      </tr>
    `
      )
      .join("");
  } catch (err) {
    servicesTbody.innerHTML = `<tr><td colspan="5" class="empty-cell">Error al cargar servicios: ${err.message}</td></tr>`;
  }
}

/**
 * 4. Envía POST /api/services para crear un nuevo registro
 */
serviceForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  const payload = {
    name: document.getElementById("svc-name").value,
    component_type: document.getElementById("svc-type").value,
    version_tag: document.getElementById("svc-version").value,
    cpu_Memory: document.getElementById("svc-resources").value,
    status: document.getElementById("svc-status").value,
    owner: document.getElementById("svc-owner").value,
  };

  try {
    const res = await fetch(`${API_BASE}/services`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    document.getElementById("svc-name").value = "";
    showToast(`✅ Componente "${payload.name}" registrado en Backend API`);
    await Promise.all([fetchServices(), fetchHealth()]);
  } catch (err) {
    alert(`Error registrando servicio: ${err.message}`);
  }
});

/**
 * 5. Envía PUT /api/services/{id} para alternar el estado operativo
 */
window.cycleStatus = async function (id, currentStatus) {
  const order = ["OPERATIONAL", "DEPLOYING", "MAINTENANCE"];
  const nextStatus = order[(order.indexOf(currentStatus) + 1) % order.length];

  try {
    const res = await fetch(`${API_BASE}/services/${id}`, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ status: nextStatus }),
    });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    showToast(`🔁 Servicio #${id} actualizado a estado ${nextStatus}`);
    await Promise.all([fetchServices(), fetchHealth()]);
  } catch (err) {
    alert(`Error actualizando servicio #${id}: ${err.message}`);
  }
};

/**
 * 6. Envía DELETE /api/services/{id}
 */
window.deleteService = async function (id) {
  try {
    const res = await fetch(`${API_BASE}/services/${id}`, {
      method: "DELETE",
    });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    showToast(`🗑️ Servicio #${id} eliminado correctamente`);
    await Promise.all([fetchServices(), fetchHealth()]);
  } catch (err) {
    alert(`Error eliminando servicio #${id}: ${err.message}`);
  }
};

function escapeHtml(str) {
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

async function refreshAll() {
  await Promise.all([fetchHealth(), fetchPipelines(), fetchServices()]);
}

btnRefresh.addEventListener("click", refreshAll);

// Inicialización automática y polling cada 8 segundos
refreshAll();
setInterval(fetchHealth, 8000);

