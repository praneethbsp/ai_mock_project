const API_BASE = ""; // relative: same origin locally and on Azure

async function checkHealth() {
  const el = document.getElementById("health-status");
  try {
    const res = await fetch(`${API_BASE}/health`);
    const body = await res.json();
    console.log("health", body);
    el.textContent = body.status === "ok" ? `API ok · ${body.docs_indexed} docs` : "API degraded";
  } catch (err) {
    console.error("health check failed", err);
    el.textContent = "API unreachable";
  }
}

checkHealth();
