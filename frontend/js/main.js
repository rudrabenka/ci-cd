// Landing page logic: poll GET /health (proxied by Caddy to FastAPI)
// and show live backend status, version and uptime on the page.

const HEALTH_ENDPOINT = "/health";
const REFRESH_MS = 30_000; // refresh every 30 seconds

function setText(id, text) {
  const el = document.getElementById(id);
  if (el) el.textContent = text;
}

function formatUptime(totalSeconds) {
  const s = Math.floor(totalSeconds);
  const days = Math.floor(s / 86400);
  const hours = Math.floor((s % 86400) / 3600);
  const minutes = Math.floor((s % 3600) / 60);
  const seconds = s % 60;

  if (days > 0) return `${days}d ${hours}h`;
  if (hours > 0) return `${hours}h ${minutes}m`;
  if (minutes > 0) return `${minutes}m ${seconds}s`;
  return `${seconds}s`;
}

async function refreshHealth() {
  const badge = document.getElementById("api-status");
  try {
    const res = await fetch(HEALTH_ENDPOINT, { cache: "no-store" });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const data = await res.json();

    if (badge) {
      badge.textContent = `API online · v${data.version}`;
      badge.className = "badge text-bg-success";
    }
    setText("api-state", data.status === "ok" ? "✅ online" : `⚠️ ${data.status}`);
    setText("api-version", data.version ?? "–");
    setText("api-uptime", formatUptime(data.uptime_seconds ?? 0));
    setText("footer-version", data.version ?? "–");
  } catch (err) {
    console.warn("Health check failed:", err.message);
    if (badge) {
      badge.textContent = "API unreachable";
      badge.className = "badge text-bg-danger";
    }
    setText("api-state", "❌ unreachable");
    setText("api-version", "–");
    setText("api-uptime", "–");
  }
}

// Footer year + first load, then poll.
setText("year", String(new Date().getFullYear()));
refreshHealth();
setInterval(refreshHealth, REFRESH_MS);
