/* Settings & Profile Controller */

async function loadSettingsPage() {
    const errBox = document.getElementById("setError");
    try {
        const res = await apiFetch("/api/settings");
        const data = await res.json();
        if (!res.ok) throw new Error(data.error || "Failed to load settings.");
        errBox.style.display = "none";

        const s = data.settings;
        const u = data.user;

        document.getElementById("setTheme").value = s.theme;
        document.getElementById("setRefresh").value = s.refresh_interval_sec;
        document.getElementById("setRetention").value = s.retention_days;
        document.getElementById("setCpuT").value = s.cpu_threshold;
        document.getElementById("setMemT").value = s.memory_threshold;
        document.getElementById("setDiskT").value = s.disk_threshold;
        document.getElementById("setTimeout").value = s.session_timeout_min;

        document.getElementById("profUsername").value = `${u.username} (${u.role})`;
        document.getElementById("profFullName").value = u.full_name;
        document.getElementById("profEmail").value = u.email;

        document.getElementById("appInfoList").innerHTML = `
            <div class="kv-row"><span>Product</span><strong>${escapeHtml(data.app_info.name)}</strong></div>
            <div class="kv-row"><span>Version</span><strong>v${escapeHtml(data.app_info.version)}</strong></div>
            <div class="kv-row"><span>Background Sampler Interval</span><strong>${data.app_info.sampler_interval_sec} seconds</strong></div>
            <div class="kv-row"><span>Account Created</span><strong>${new Date(u.created_at).toLocaleString()}</strong></div>
            <div class="kv-row"><span>Last Login</span><strong>${u.last_login_at ? new Date(u.last_login_at).toLocaleString() : "Current session"}</strong></div>
        `;

        const logs = data.activity_logs || [];
        document.getElementById("auditLogsBody").innerHTML = logs.length
            ? logs
                  .slice(0, 12)
                  .map(
                      (l) => `
                <tr>
                    <td style="font-size:11.5px;">${new Date(l.timestamp).toLocaleTimeString()}</td>
                    <td>${escapeHtml(l.username || "system")}</td>
                    <td class="mono">${escapeHtml(l.action)}</td>
                    <td class="mono" style="font-size:11.5px;">${escapeHtml(l.target || "—")}</td>
                    <td><span class="badge ${l.status === "success" ? "badge-success" : "badge-danger"}">${escapeHtml(l.status)}</span></td>
                </tr>`
                  )
                  .join("")
            : '<tr><td colspan="5" class="empty-state">No audit logs recorded yet.</td></tr>';
    } catch (err) {
        errBox.textContent = err.message;
        errBox.style.display = "block";
    }
}

(async () => {
    await initAppShell("settings");
    await loadSettingsPage();

    document.getElementById("settingsForm").addEventListener("submit", async (e) => {
        e.preventDefault();
        try {
            const payload = {
                theme: document.getElementById("setTheme").value,
                refresh_interval_sec: Number(document.getElementById("setRefresh").value),
                retention_days: Number(document.getElementById("setRetention").value),
                cpu_threshold: Number(document.getElementById("setCpuT").value),
                memory_threshold: Number(document.getElementById("setMemT").value),
                disk_threshold: Number(document.getElementById("setDiskT").value),
                session_timeout_min: Number(document.getElementById("setTimeout").value),
            };
            const res = await apiFetch("/api/settings", { method: "PUT", body: JSON.stringify(payload) });
            const data = await res.json();
            if (!res.ok) throw new Error(data.error || "Unable to save settings.");
            document.body.setAttribute("data-theme", data.settings.theme);
            window.NEXUS.settings = data.settings;
            showToast("Platform settings saved.", "success");
            await loadSettingsPage();
        } catch (err) {
            showToast(err.message, "error");
        }
    });

    document.getElementById("profileForm").addEventListener("submit", async (e) => {
        e.preventDefault();
        try {
            const payload = {
                full_name: document.getElementById("profFullName").value.trim(),
                email: document.getElementById("profEmail").value.trim(),
            };
            const res = await apiFetch("/api/settings/profile", { method: "PUT", body: JSON.stringify(payload) });
            const data = await res.json();
            if (!res.ok) throw new Error(data.error || "Unable to update profile.");
            showToast("Profile updated.", "success");
            await loadSettingsPage();
        } catch (err) {
            showToast(err.message, "error");
        }
    });

    document.getElementById("passwordForm").addEventListener("submit", async (e) => {
        e.preventDefault();
        try {
            const payload = {
                current_password: document.getElementById("pwCurrent").value,
                new_password: document.getElementById("pwNew").value,
            };
            const res = await apiFetch("/api/settings/password", { method: "PUT", body: JSON.stringify(payload) });
            const data = await res.json();
            if (!res.ok) throw new Error(data.error || "Password change failed.");
            document.getElementById("pwCurrent").value = "";
            document.getElementById("pwNew").value = "";
            showToast("Password changed successfully.", "success");
            await loadSettingsPage();
        } catch (err) {
            showToast(err.message, "error");
        }
    });
})();
