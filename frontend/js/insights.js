/* Intelligent Insights Controller */

window.acknowledgeAlert = async function (alertId) {
    try {
        const res = await apiFetch(`/api/insights/alerts/${alertId}/acknowledge`, { method: "POST" });
        if (!res.ok) throw new Error("Unable to acknowledge alert.");
        showToast("Alert acknowledged.", "success");
        await loadInsights();
        refreshNotificationBell();
    } catch (err) {
        showToast(err.message, "error");
    }
};

async function loadInsights() {
    const errBox = document.getElementById("inError");
    try {
        const res = await apiFetch("/api/insights");
        const data = await res.json();
        if (!res.ok) throw new Error(data.error || "Failed to evaluate insights.");
        errBox.style.display = "none";

        document.getElementById("inThreshMethod").textContent = data.methodology.threshold_checks;
        document.getElementById("inStatMethod").textContent = data.methodology.statistical_anomaly_detection;

        const live = data.live_evaluation;
        const threshEl = document.getElementById("inThresholdList");
        if (!live.threshold_alerts.length) {
            threshEl.innerHTML = `<div class="alert-banner success" style="margin-bottom:0;">Current readings (CPU ${data.current_readings.cpu_percent}%, Memory ${data.current_readings.memory_percent}%, Disk ${data.current_readings.disk_percent}%) are below configured thresholds.</div>`;
        } else {
            threshEl.innerHTML = live.threshold_alerts
                .map(
                    (a) => `
                <div class="alert-banner ${a.severity === "critical" ? "error" : "warning"}" style="margin-bottom:8px;">
                    <strong>${escapeHtml(a.title)}</strong>
                    <div style="margin-top:4px;">${escapeHtml(a.explanation)}</div>
                    <div style="margin-top:4px;font-size:12px;"><em>Recommendation:</em> ${escapeHtml(a.recommendation)}</div>
                </div>`
                )
                .join("");
        }

        const cpuB = live.statistical_baselines.cpu;
        const memB = live.statistical_baselines.memory;
        document.getElementById("inBaselineStats").innerHTML = [cpuB, memB]
            .map(
                (b) => `
            <div class="alert-banner ${b.is_anomaly ? (b.severity === "critical" ? "error" : "warning") : "info"}" style="margin-bottom:8px;">
                <div style="display:flex;justify-content:space-between;align-items:center;">
                    <strong>${escapeHtml(b.metric)} Statistical Baseline</strong>
                    <span class="badge ${b.is_anomaly ? "badge-coral" : "badge-teal"}">Z = ${b.z_score} · μ = ${b.mean}% · σ = ${b.std_dev}%</span>
                </div>
                <div style="margin-top:4px;font-size:12.5px;">${escapeHtml(b.explanation)}</div>
            </div>`
            )
            .join("");

        const tbody = document.getElementById("inAlertsBody");
        const history = data.alert_history || [];
        if (!history.length) {
            tbody.innerHTML = '<tr><td colspan="7" class="empty-state">No historical alerts recorded. The system is operating normally.</td></tr>';
            return;
        }
        tbody.innerHTML = history
            .map(
                (a) => `
            <tr>
                <td style="font-size:11.5px;">${new Date(a.timestamp).toLocaleString()}</td>
                <td><span class="badge ${a.severity === "critical" ? "badge-danger" : "badge-warning"}">${escapeHtml(a.severity)}</span></td>
                <td><span class="badge ${a.category === "anomaly" ? "badge-teal" : "badge-neutral"}">${escapeHtml(a.category === "anomaly" ? "Z-Score Anomaly" : "Threshold Rule")}</span></td>
                <td class="mono">${escapeHtml(a.metric)} (${a.value})</td>
                <td>${escapeHtml(a.explanation)}</td>
                <td>${escapeHtml(a.recommendation)}</td>
                <td>${a.acknowledged ? '<span class="badge badge-success">Acknowledged</span>' : `<button class="btn btn-secondary btn-sm" onclick="acknowledgeAlert(${a.id})">Acknowledge</button>`}</td>
            </tr>`
            )
            .join("");
    } catch (err) {
        errBox.textContent = err.message;
        errBox.style.display = "block";
    }
}

(async () => {
    await initAppShell("insights");
    document.getElementById("inRefreshBtn").addEventListener("click", loadInsights);
    await loadInsights();
})();
