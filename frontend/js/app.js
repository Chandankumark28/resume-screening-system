/* Shared frontend logic: JWT-aware API client, navigation, rendering helpers. */
const API = "/api";
const Auth = {
  get access() { return localStorage.getItem("access"); },
  get refresh() { return localStorage.getItem("refresh"); },
  get user() { try { return JSON.parse(localStorage.getItem("user")); } catch { return null; } },
  save(data) {
    if (data.access) localStorage.setItem("access", data.access);
    if (data.refresh) localStorage.setItem("refresh", data.refresh);
    if (data.user) localStorage.setItem("user", JSON.stringify(data.user));
  },
  clear() { ["access", "refresh", "user"].forEach(k => localStorage.removeItem(k)); },
};

class ApiError extends Error {
  constructor(status, data) { super(formatError(data)); this.status = status; this.data = data; }
}

function formatError(data) {
  if (!data) return "Request failed";
  if (typeof data === "string") return data;
  if (data.detail) return typeof data.detail === "string" ? data.detail : (data.detail.message || JSON.stringify(data.detail));
  return Object.entries(data).map(([k, v]) => `${k}: ${Array.isArray(v) ? v.join(" ") : (typeof v === "object" ? JSON.stringify(v) : v)}`).join(" | ");
}

async function refreshToken() {
  if (!Auth.refresh) return false;
  const r = await fetch(`${API}/auth/refresh/`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ refresh: Auth.refresh }) });
  if (!r.ok) return false;
  Auth.save(await r.json());
  return true;
}

/** fetch wrapper: adds the Bearer token, retries once after refreshing an expired token. */
async function api(path, { method = "GET", body, form, retry = true } = {}) {
  const headers = {};
  if (Auth.access) headers.Authorization = `Bearer ${Auth.access}`;
  let payload;
  if (form) payload = form;
  else if (body !== undefined) { headers["Content-Type"] = "application/json"; payload = JSON.stringify(body); }
  const res = await fetch(path.startsWith("http") ? path : API + path, { method, headers, body: payload });
  if (res.status === 401 && retry && Auth.refresh && await refreshToken()) return api(path, { method, body, form, retry: false });
  if (res.status === 401 && !path.startsWith("/auth/")) { Auth.clear(); location.href = "/login.html?next=" + encodeURIComponent(location.pathname + location.search); throw new ApiError(401, "Session expired"); }
  const text = await res.text();
  let data = null;
  try { data = text ? JSON.parse(text) : null; } catch { data = text; }
  if (!res.ok) throw new ApiError(res.status, data);
  return data;
}

/* ---------------------------------------------------------------- helpers */
const $ = (sel, root = document) => root.querySelector(sel);
const esc = (v) => String(v ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const qs = (name) => new URLSearchParams(location.search).get(name);
const fmtDate = (d) => d ? new Date(d).toLocaleDateString(undefined, { year: "numeric", month: "short", day: "numeric" }) : "";
const money = (n) => n ? "₹" + Number(n).toLocaleString("en-IN") : "";

function scoreRing(score) {
  if (score === null || score === undefined) return `<div class="score"><span>–</span></div>`;
  const s = Math.round(score);
  const cls = s >= 65 ? "high" : s >= 40 ? "mid" : "low";
  return `<div class="score ${cls}" style="--p:${s}" title="Match score ${s}%"><span>${s}%</span></div>`;
}
const tags = (items, cls = "") => `<div class="tags">${(items || []).map(t => `<span class="tag ${cls}">${esc(t)}</span>`).join("") || '<span class="muted small">None</span>'}</div>`;
const badge = (status) => `<span class="badge badge-${esc(status)}">${esc(status)}</span>`;

/** Horizontal bar chart from [{label, value}] rows. */
function bars(rows, { color = "var(--primary)", suffix = "", max } = {}) {
  if (!rows || !rows.length) return '<div class="empty">No data yet</div>';
  const top = max ?? Math.max(...rows.map(r => Math.abs(r.value)), 1);
  return `<div class="bars">${rows.map(r => `
    <div class="bar-row"><span class="name" title="${esc(r.label)}">${esc(r.label)}</span>
      <div class="bar-track"><div class="bar-fill" style="width:${Math.max(2, 100 * Math.abs(r.value) / top)}%;background:${r.value < 0 ? "var(--success)" : color}"></div></div>
      <span class="val">${r.value}${suffix}</span></div>`).join("")}</div>`;
}

function showAlert(el, message, type = "error") {
  el.className = `alert alert-${type}`;
  el.textContent = message;
  el.classList.remove("hidden");
}

function setLoading(btn, loading, text) {
  if (loading) { btn.dataset.label = btn.innerHTML; btn.disabled = true; btn.innerHTML = `<span class="spinner"></span> ${text || "Working..."}`; }
  else { btn.disabled = false; btn.innerHTML = btn.dataset.label || btn.innerHTML; }
}

/* ------------------------------------------------------------- navigation */
const NAV = {
  candidate: [["candidate-dashboard", "Dashboard", "🏠"], ["resume-upload", "Upload", "📤"], ["resume-analysis", "Analysis", "🧠"],
              ["skill-gap", "Skill Gap", "🎯"], ["recommended-jobs", "Jobs for you", "✨"], ["applications", "Applications", "📋"]],
  recruiter: [["recruiter-dashboard", "Dashboard", "🏠"], ["job-management", "Jobs", "💼"], ["candidate-search", "Candidates", "🔎"], ["analytics", "Analytics", "📊"]],
  admin: [["recruiter-dashboard", "Dashboard", "🏠"], ["job-management", "Jobs", "💼"], ["candidate-search", "Candidates", "🔎"], ["analytics", "Analytics", "📊"]],
  guest: [["index", "Home", "🏠"], ["login", "Log in", "🔑"], ["register", "Sign up", "🚀"]],
};

function renderNav() {
  const user = Auth.user;
  const role = user ? user.role : "guest";
  const page = (location.pathname.replace(/^\//, "").replace(".html", "")) || "index";
  const links = NAV[role].map(([p, label, ico]) => `<a href="/${p === "index" ? "" : p + ".html"}" class="${p === page ? "active" : ""}"><span class="ico">${ico}</span>${label}</a>`).join("");
  const name = user ? (user.full_name || user.email) : "";
  const initials = name.split(/[\s@.]+/).filter(Boolean).slice(0, 2).map(w => w[0].toUpperCase()).join("");
  const right = user
    ? `<div class="avatar" title="${esc(name)}">${esc(initials)}</div><div class="user-meta"><b>${esc(name)}</b><span>${esc(user.role)}</span></div><button class="btn btn-ghost btn-sm" id="logoutBtn">Log out</button>`
    : "";
  const nav = document.createElement("nav");
  nav.className = "nav";
  nav.innerHTML = `<div class="nav-inner"><a class="brand" href="/"><span class="brand-mark">TM</span>TalentMatch <span class="ai">AI</span></a>
    <div class="nav-links">${links}</div><div class="nav-user">${right}</div></div>`;
  document.body.prepend(nav);
  const lo = $("#logoutBtn");
  if (lo) lo.onclick = async () => { try { await api("/auth/logout/", { method: "POST", body: { refresh: Auth.refresh } }); } catch (e) { /* token may already be invalid */ } Auth.clear(); location.href = "/login.html"; };
  const footer = document.createElement("footer");
  footer.className = "footer";
  footer.innerHTML = "© TalentMatch AI · Match scores and ML insights are experimental (trained on synthetic data) — decision aids, not hiring decisions.";
  document.body.append(footer);
}

/** Redirect to login unless the user has one of the allowed roles. */
function requireRole(...roles) {
  const user = Auth.user;
  if (!user || !Auth.access) { location.href = "/login.html?next=" + encodeURIComponent(location.pathname + location.search); return null; }
  if (roles.length && !roles.includes(user.role)) { location.href = homeFor(user.role); return null; }
  return user;
}
const homeFor = (role) => role === "candidate" ? "/candidate-dashboard.html" : "/recruiter-dashboard.html";

function pager(container, data, onPage) {
  const page = data._page || 1;
  const pages = Math.max(1, Math.ceil(data.count / (data._size || 10)));
  container.innerHTML = pages > 1 ? `<button class="btn btn-ghost btn-sm" ${data.previous ? "" : "disabled"} data-p="${page - 1}">‹ Prev</button>
    <span class="muted small">Page ${page} of ${pages} · ${data.count} results</span>
    <button class="btn btn-ghost btn-sm" ${data.next ? "" : "disabled"} data-p="${page + 1}">Next ›</button>` : `<span class="muted small">${data.count} results</span>`;
  container.querySelectorAll("button[data-p]").forEach(b => b.onclick = () => onPage(Number(b.dataset.p)));
}

function jobCard(job, score, extra = "") {
  const req = job.skills ? job.skills.required : [];
  return `<div class="card job-card">${score !== undefined ? scoreRing(score) : ""}
    <div class="body"><h3><a href="/job-details.html?id=${job.id}">${esc(job.title)}</a></h3>
      <div class="meta"><span>${esc(job.company)}</span><span>${esc(job.location || "")}</span><span>${esc(job.employment_type)}</span>
      <span>${Number(job.min_experience)}+ yrs</span>${job.salary_max ? `<span>${money(job.salary_min)} – ${money(job.salary_max)}</span>` : ""}</div>
      ${tags(req)}${extra}</div></div>`;
}

document.addEventListener("DOMContentLoaded", renderNav);
