/* NEXUS OS 2.0 Shared Application Shell, Auth Guard, CSRF Fetch & UI Utilities */

window.NEXUS = {
    csrfToken: null,
    user: null,
    settings: {
        theme: "clean-light",
        refresh_interval_sec: 2,
        cpu_threshold: 85,
        memory_threshold: 85,
        disk_threshold: 90,
    },
};

const NEXUS_LOGO_SVG = `
<svg class="brand-mark" viewBox="0 0 40 40" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
    <rect x="2" y="2" width="36" height="36" rx="10" fill="#0F8B83" fill-opacity="0.10" stroke="#0F8B83" stroke-width="1.6"/>
    <path d="M12 28V12L28 28V12" stroke="#202D36" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/>
    <circle cx="12" cy="12" r="2.7" fill="#0F8B83"/>
    <circle cx="12" cy="28" r="2.7" fill="#202D36"/>
    <circle cx="28" cy="12" r="2.7" fill="#202D36"/>
    <circle cx="28" cy="28" r="2.7" fill="#0F8B83"/>
</svg>`;

const NAV_ITEMS = [
    { key: "dashboard", label: "Overview", href: "/app/dashboard", group: "Monitor", icon: '<rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/><rect x="14" y="14" width="7" height="7" rx="1.5"/>' },
    { key: "monitoring", label: "Live Monitoring", href: "/app/monitoring", group: "Monitor", icon: '<polyline points="22 12 18 12 15 21 9 3 6 12 2 12"/>' },
    { key: "processes", label: "Process Manager", href: "/app/processes", group: "Monitor", icon: '<line x1="8" y1="6" x2="21" y2="6"/><line x1="8" y1="12" x2="21" y2="12"/><line x1="8" y1="18" x2="21" y2="18"/><circle cx="4" cy="6" r="1"/><circle cx="4" cy="12" r="1"/><circle cx="4" cy="18" r="1"/>' },
    { key: "scheduling", label: "CPU Scheduling Lab", href: "/app/scheduling", group: "OS Laboratories", icon: '<rect x="4" y="4" width="16" height="16" rx="2"/><rect x="9" y="9" width="6" height="6"/><line x1="9" y1="1" x2="9" y2="4"/><line x1="15" y1="1" x2="15" y2="4"/><line x1="9" y1="20" x2="9" y2="23"/><line x1="15" y1="20" x2="15" y2="23"/>' },
    { key: "memory", label: "Memory Management", href: "/app/memory", group: "OS Laboratories", icon: '<rect x="3" y="4" width="18" height="6" rx="1.5"/><rect x="3" y="14" width="18" height="6" rx="1.5"/><line x1="7" y1="7" x2="7.01" y2="7"/><line x1="7" y1="17" x2="7.01" y2="17"/>' },
    { key: "deadlock", label: "Deadlock Analyzer", href: "/app/deadlock", group: "OS Laboratories", icon: '<circle cx="6" cy="6" r="3"/><circle cx="18" cy="18" r="3"/><circle cx="18" cy="6" r="3"/><path d="M8.6 7.4L15.4 16.6"/><path d="M18 9v6"/>' },
    { key: "filesystem", label: "File System Explorer", href: "/app/filesystem", group: "System & Data", icon: '<path d="M22 19a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h5l2 3h9a2 2 0 0 1 2 2z"/>' },
    { key: "analytics", label: "Performance Analytics", href: "/app/analytics", group: "System & Data", icon: '<line x1="18" y1="20" x2="18" y2="10"/><line x1="12" y1="20" x2="12" y2="4"/><line x1="6" y1="20" x2="6" y2="14"/>' },
    { key: "insights", label: "Intelligent Insights", href: "/app/insights", group: "System & Data", icon: '<path d="M12 2a7 7 0 0 1 7 7c0 2.5-1.3 4.7-3.2 6l-.8 3H9l-.8-3A7 7 0 0 1 12 2z"/><line x1="9" y1="21" x2="15" y2="21"/>' },
    { key: "system", label: "System Information", href: "/app/system", group: "Administration", icon: '<rect x="2" y="3" width="20" height="14" rx="2"/><line x1="8" y1="21" x2="16" y2="21"/><line x1="12" y1="17" x2="12" y2="21"/>' },
    { key: "reports", label: "Reports", href: "/app/reports", group: "Administration", icon: '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="16" y1="13" x2="8" y2="13"/><line x1="16" y1="17" x2="8" y2="17"/>' },
    { key: "settings", label: "Settings", href: "/app/settings", group: "Administration", icon: '<circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-4 0v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1 0-4h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z"/>' },
];

function escapeHtml(value) {
    const str = String(value ?? "");
    return str
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#39;");
}

function showToast(message, type = "info") {
    let stack = document.getElementById("nexusToastStack");
    if (!stack) {
        stack = document.createElement("div");
        stack.id = "nexusToastStack";
        stack.className = "toast-stack";
        document.body.appendChild(stack);
    }
    const toast = document.createElement("div");
    toast.className = `toast ${type}`;
    toast.textContent = message;
    stack.appendChild(toast);
    setTimeout(() => {
        toast.remove();
    }, 3600);
}

async function ensureCsrfToken() {
    if (window.NEXUS.csrfToken) return window.NEXUS.csrfToken;
    const res = await fetch("/api/auth/csrf-token", { credentials: "same-origin" });
    if (res.ok) {
        const data = await res.json();
        window.NEXUS.csrfToken = data.csrf_token;
    }
    return window.NEXUS.csrfToken;
}

async function apiFetch(url, options = {}) {
    const method = (options.method || "GET").toUpperCase();
    const headers = new Headers(options.headers || {});
    if (["POST", "PUT", "PATCH", "DELETE"].includes(method)) {
        const token = await ensureCsrfToken();
        if (token) headers.set("X-CSRF-Token", token);
        if (options.body && !headers.has("Content-Type")) {
            headers.set("Content-Type", "application/json");
        }
    }
    const response = await fetch(url, {
        ...options,
        method,
        headers,
        credentials: "same-origin",
    });
    if (response.status === 401 && !url.includes("/api/auth/")) {
        window.location.href = `/login?next=${encodeURIComponent(window.location.pathname)}`;
        throw new Error("Session expired. Redirecting to login.");
    }
    return response;
}

function formatUptime(seconds) {
    const s = Math.max(0, Math.floor(Number(seconds || 0)));
    const d = Math.floor(s / 86400);
    const h = Math.floor((s % 86400) / 3600);
    const m = Math.floor((s % 3600) / 60);
    const sec = s % 60;
    if (d > 0) return `${d}d ${h}h ${m}m`;
    if (h > 0) return `${h}h ${m}m ${sec}s`;
    return `${m}m ${sec}s`;
}

function formatBytes(bytes) {
    const b = Number(bytes || 0);
    if (b < 1024) return `${b} B`;
    if (b < 1024 ** 2) return `${(b / 1024).toFixed(1)} KB`;
    if (b < 1024 ** 3) return `${(b / 1024 ** 2).toFixed(2)} MB`;
    return `${(b / 1024 ** 3).toFixed(2)} GB`;
}

function renderSidebar(activeKey) {
    const groups = [];
    let currentGroup = null;
    NAV_ITEMS.forEach((item) => {
        if (item.group !== currentGroup) {
            currentGroup = item.group;
            groups.push(`<div class="nav-section-label">${escapeHtml(currentGroup)}</div>`);
        }
        const activeClass = item.key === activeKey ? "active" : "";
        groups.push(`
            <a class="sidebar-link ${activeClass}" href="${item.href}" title="${escapeHtml(item.label)}">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">${item.icon}</svg>
                <span>${escapeHtml(item.label)}</span>
            </a>
        `);
    });

    return `
        <aside class="app-sidebar" aria-label="Primary Sidebar Navigation">
            <div class="sidebar-header">
                <a href="/app/dashboard" class="brand-lockup">
                    ${NEXUS_LOGO_SVG}
                    <div class="brand-text">
                        <span class="brand-title">NEXUS OS 2.0</span>
                        <span class="brand-sub">System Intelligence</span>
                    </div>
                </a>
                <button id="sidebarCollapseBtn" class="sidebar-toggle-btn" type="button" title="Toggle sidebar">⇄</button>
            </div>
            <nav class="sidebar-nav">${groups.join("")}</nav>
            <div class="sidebar-footer">
                <div><span id="sidebarConnDot" class="status-dot"></span><span class="sidebar-footer-text" id="sidebarConnText">Telemetry Connected</span></div>
                <div class="sidebar-footer-text" style="margin-top:4px;">v2.0.0 · Linux / WSL2</div>
            </div>
        </aside>
        <div class="sidebar-backdrop" id="sidebarBackdrop"></div>
    `;
}

function renderTopbar(pageTitle, sectionGroup) {
    return `
        <header class="app-topbar">
            <div class="topbar-left">
                <button id="mobileMenuBtn" class="mobile-menu-btn" type="button" aria-label="Open navigation">☰</button>
                <nav class="breadcrumbs" aria-label="Breadcrumb">
                    <a href="/app/dashboard">NEXUS OS 2.0</a>
                    <span>/</span>
                    <span>${escapeHtml(sectionGroup)}</span>
                    <span>/</span>
                    <span class="crumb-current">${escapeHtml(pageTitle)}</span>
                </nav>
            </div>
            <div class="topbar-right">
                <span id="topbarLivePill" class="live-pill"><span class="status-dot"></span> LIVE</span>
                <button id="notifBtn" class="icon-btn" type="button" aria-label="Notifications" title="System Alerts">
                    <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M18 8A6 6 0 0 0 6 8c0 7-3 9-3 9h18s-3-2-3-9"/><path d="M13.73 21a2 2 0 0 1-3.46 0"/></svg>
                    <span id="notifBadge" class="notif-badge">0</span>
                </button>
                <div id="notifPopover" class="dropdown-popover">
                    <div class="popover-title">
                        <span>System Alerts</span>
                        <a href="/app/insights" style="color:var(--teal);font-size:11.5px;">View Insights →</a>
                    </div>
                    <div id="notifList" style="max-height:260px;overflow-y:auto;">
                        <div class="empty-state" style="padding:16px;">Loading alerts...</div>
                    </div>
                </div>

                <button id="profileBtn" class="profile-trigger" type="button" aria-label="User Profile Menu">
                    <span id="profileInitials" class="profile-avatar">U</span>
                    <span id="profileNameLabel">Account</span>
                    <span style="font-size:10px;color:var(--text-secondary);">▼</span>
                </button>
                <div id="profilePopover" class="dropdown-popover profile-pop">
                    <div class="popover-title">
                        <div>
                            <div id="profileFullName" style="font-weight:700;">--</div>
                            <div id="profileRole" style="font-size:11px;color:var(--text-secondary);text-transform:uppercase;">--</div>
                        </div>
                    </div>
                    <a href="/app/settings" class="popover-menu-item">Profile &amp; Settings</a>
                    <a href="/app/reports" class="popover-menu-item">System Reports</a>
                    <button id="logoutBtn" type="button" class="popover-menu-item danger">Sign Out</button>
                </div>
            </div>
        </header>
    `;
}

function setConnectionStatus(online) {
    const dot = document.getElementById("sidebarConnDot");
    const txt = document.getElementById("sidebarConnText");
    const pill = document.getElementById("topbarLivePill");
    if (dot) dot.className = online ? "status-dot" : "status-dot offline";
    if (txt) txt.textContent = online ? "Telemetry Connected" : "Backend Disconnected";
    if (pill) {
        pill.className = online ? "live-pill" : "live-pill error";
        pill.innerHTML = online
            ? '<span class="status-dot"></span> LIVE'
            : '<span class="status-dot offline"></span> OFFLINE';
    }
}

async function refreshNotificationBell() {
    try {
        const res = await apiFetch("/api/insights");
        if (!res.ok) return;
        const data = await res.json();
        const active = (data.alert_history || []).filter((a) => !a.acknowledged);
        const badge = document.getElementById("notifBadge");
        const list = document.getElementById("notifList");
        if (badge) {
            badge.textContent = String(active.length);
            badge.classList.toggle("visible", active.length > 0);
        }
        if (list) {
            if (!active.length) {
                list.innerHTML = '<div class="empty-state" style="padding:14px;">No active unacknowledged alerts.</div>';
            } else {
                list.innerHTML = active
                    .slice(0, 6)
                    .map(
                        (a) => `
                    <div style="padding:8px 4px;border-bottom:1px solid var(--border);font-size:12px;">
                        <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:3px;">
                            <strong>${escapeHtml(a.title)}</strong>
                            <span class="badge ${a.severity === "critical" ? "badge-danger" : "badge-warning"}">${escapeHtml(a.severity)}</span>
                        </div>
                        <div style="color:var(--text-secondary);">${escapeHtml(a.explanation)}</div>
                    </div>`
                    )
                    .join("");
            }
        }
    } catch (_) {
        /* non-blocking */
    }
}

async function initAppShell(activeKey) {
    const navMeta = NAV_ITEMS.find((i) => i.key === activeKey) || NAV_ITEMS[0];
    const shell = document.getElementById("appShell");
    const mainSlot = document.getElementById("appMainContent");

    if (shell && mainSlot) {
        const mainContent = document.createDocumentFragment();
        while (mainSlot.firstChild) {
            mainContent.appendChild(mainSlot.firstChild);
        }
        shell.innerHTML = `
            ${renderSidebar(activeKey)}
            <div class="app-main">
                ${renderTopbar(navMeta.label, navMeta.group)}
                <main class="app-content"></main>
                <footer class="app-footer">
                    <span>NEXUS OS 2.0 · Intelligent Control. Complete System Visibility.</span>
                    <span>Linux Resource Management &amp; OS Algorithm Platform</span>
                </footer>
            </div>
        `;
        shell.querySelector(".app-content")?.appendChild(mainContent);
    }

    if (localStorage.getItem("nexus_sidebar_collapsed") === "1") {
        shell?.classList.add("sidebar-collapsed");
    }

    document.getElementById("sidebarCollapseBtn")?.addEventListener("click", () => {
        shell?.classList.toggle("sidebar-collapsed");
        localStorage.setItem(
            "nexus_sidebar_collapsed",
            shell?.classList.contains("sidebar-collapsed") ? "1" : "0"
        );
    });

    document.getElementById("mobileMenuBtn")?.addEventListener("click", () => {
        shell?.classList.add("mobile-open");
    });

    document.getElementById("sidebarBackdrop")?.addEventListener("click", () => {
        shell?.classList.remove("mobile-open");
    });

    const notifBtn = document.getElementById("notifBtn");
    const notifPop = document.getElementById("notifPopover");
    const profileBtn = document.getElementById("profileBtn");
    const profilePop = document.getElementById("profilePopover");

    notifBtn?.addEventListener("click", (e) => {
        e.stopPropagation();
        profilePop?.classList.remove("open");
        notifPop?.classList.toggle("open");
    });

    profileBtn?.addEventListener("click", (e) => {
        e.stopPropagation();
        notifPop?.classList.remove("open");
        profilePop?.classList.toggle("open");
    });

    document.addEventListener("click", () => {
        notifPop?.classList.remove("open");
        profilePop?.classList.remove("open");
    });
    notifPop?.addEventListener("click", (e) => e.stopPropagation());
    profilePop?.addEventListener("click", (e) => e.stopPropagation());

    document.getElementById("logoutBtn")?.addEventListener("click", async () => {
        try {
            await apiFetch("/api/auth/logout", { method: "POST" });
        } finally {
            window.location.href = "/login";
        }
    });

    // Authenticate & hydrate user + settings
    const meRes = await apiFetch("/api/auth/me");
    if (!meRes.ok) {
        window.location.href = `/login?next=${encodeURIComponent(window.location.pathname)}`;
        throw new Error("Unauthorized");
    }
    const me = await meRes.json();
    window.NEXUS.user = me.user;
    window.NEXUS.settings = me.settings || window.NEXUS.settings;
    window.NEXUS.csrfToken = me.csrf_token;

    document.body.setAttribute("data-theme", window.NEXUS.settings.theme || "clean-light");
    const initials = (me.user.full_name || me.user.username || "U")
        .split(/\s+/)
        .map((w) => w[0])
        .join("")
        .slice(0, 2)
        .toUpperCase();
    document.getElementById("profileInitials").textContent = initials;
    document.getElementById("profileNameLabel").textContent = me.user.username;
    document.getElementById("profileFullName").textContent = me.user.full_name;
    document.getElementById("profileRole").textContent = me.user.role;

    refreshNotificationBell();
    return me;
}
