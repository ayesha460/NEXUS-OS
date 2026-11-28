/* Overview Dashboard Controller */

const RING_CIRCUMFERENCE = 2 * Math.PI * 19; // ~119.38

const cpuLabels = [];
const cpuSeries = [];
const ramSeries = [];
const netUpSeries = [];
const netDownSeries = [];
let prevCpu = null;
let prevMem = null;

function setRing(circleId, percent) {
    const el = document.getElementById(circleId);
    if (!el) return;
    const clamped = Math.max(0, Math.min(100, Number(percent || 0)));
    const offset = RING_CIRCUMFERENCE - (clamped / 100) * RING_CIRCUMFERENCE;
    el.style.strokeDashoffset = offset.toFixed(2);
    if (clamped >= 90) el.style.stroke = "#D9534F";
    else if (clamped >= 75) el.style.stroke = "#E9A23B";
    else el.style.stroke = "#0F8B83";
}

function setTrendBadge(elId, current, previous) {
    const el = document.getElementById(elId);
    if (!el) return;
    if (previous === null) {
        el.textContent = "Baseline";
        el.className = "badge badge-neutral";
        return;
    }
    const diff = current - previous;
    if (diff > 1.5) {
        el.textContent = `▲ +${diff.toFixed(1)}%`;
        el.className = "badge badge-coral";
    } else if (diff < -1.5) {
        el.textContent = `▼ ${diff.toFixed(1)}%`;
        el.className = "badge badge-success";
    } else {
        el.textContent = "• Steady";
        el.className = "badge badge-neutral";
    }
}

function statusLabel(val, threshold) {
    if (val >= threshold + 10) return "Critical";
    if (val >= threshold) return "Elevated";
    return "Normal";
}

const commonLineOpts = (maxY = 100) => ({
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    plugins: { legend: { display: true, position: "bottom", labels: { boxWidth: 10, font: { size: 11 } } } },
    scales: {
        y: { min: 0, ...(maxY ? { max: maxY } : {}), grid: { color: "#EEF2EF" } },
        x: { grid: { display: false }, ticks: { maxTicksLimit: 6, font: { size: 10 } } },
    },
});

const cpuTimeChart = new Chart(document.getElementById("cpuTimeChart"), {
    type: "line",
    data: {
        labels: cpuLabels,
        datasets: [{
            label: "CPU %",
            data: cpuSeries,
            borderColor: "#0F8B83",
            backgroundColor: "rgba(15, 139, 131, 0.12)",
            fill: true,
            tension: 0.3,
            pointRadius: 2,
        }],
    },
    options: commonLineOpts(100),
});

const ramTimeChart = new Chart(document.getElementById("ramTimeChart"), {
    type: "line",
    data: {
        labels: cpuLabels,
        datasets: [{
            label: "Memory %",
            data: ramSeries,
            borderColor: "#12645F",
            backgroundColor: "rgba(18, 100, 95, 0.10)",
            fill: true,
            tension: 0.3,
            pointRadius: 2,
        }],
    },
    options: commonLineOpts(100),
});

const netTimeChart = new Chart(document.getElementById("netTimeChart"), {
    type: "line",
    data: {
        labels: cpuLabels,
        datasets: [
            {
                label: "Upload (KB/s)",
                data: netUpSeries,
                borderColor: "#F07869",
                backgroundColor: "rgba(240, 120, 105, 0.12)",
                fill: true,
                tension: 0.3,
                pointRadius: 2,
            },
            {
                label: "Download (KB/s)",
                data: netDownSeries,
                borderColor: "#0F8B83",
                backgroundColor: "rgba(15, 139, 131, 0.10)",
                fill: true,
                tension: 0.3,
                pointRadius: 2,
            },
        ],
    },
    options: commonLineOpts(null),
});

const diskDonutChart = new Chart(document.getElementById("diskDonutChart"), {
    type: "doughnut",
    data: {
        labels: ["Used (GB)", "Available (GB)"],
        datasets: [{
            data: [0, 1],
            backgroundColor: ["#0F8B83", "#E4E9E6"],
            borderWidth: 0,
        }],
    },
    options: {
        responsive: true,
        maintainAspectRatio: false,
        cutout: "66%",
        plugins: { legend: { position: "bottom" } },
    },
});

const topCpuChart = new Chart(document.getElementById("topCpuChart"), {
    type: "bar",
    data: {
        labels: [],
        datasets: [{ label: "CPU %", data: [], backgroundColor: "#0F8B83", borderRadius: 6 }],
    },
    options: {
        indexAxis: "y",
        responsive: true,
        maintainAspectRatio: false,
        animation: false,
        plugins: { legend: { display: false } },
        scales: { x: { beginAtZero: true }, y: { grid: { display: false } } },
    },
});

const topMemChart = new Chart(document.getElementById("topMemChart"), {
    type: "bar",
    data: {
        labels: [],
        datasets: [{ label: "Memory %", data: [], backgroundColor: "#F07869", borderRadius: 6 }],
    },
    options: {
        indexAxis: "y",
        responsive: true,
        maintainAspectRatio: false,
        animation: false,
        plugins: { legend: { display: false } },
        scales: { x: { beginAtZero: true }, y: { grid: { display: false } } },
    },
});

function renderOverview(data) {
    const snap = data.snapshot;
    const thresholds = data.thresholds || { cpu: 85, memory: 85, disk: 90 };
    const tsTime = new Date(snap.timestamp).toLocaleTimeString();

    document.getElementById("overviewUpdated").textContent = `Updated ${tsTime}`;
    const healthEl = document.getElementById("healthBadge");
    healthEl.textContent =
        data.health_status === "critical"
            ? "Critical Load"
            : data.health_status === "warning"
            ? "Elevated Load"
            : "System Healthy";
    healthEl.className = `badge ${
        data.health_status === "critical"
            ? "badge-danger"
            : data.health_status === "warning"
            ? "badge-warning"
            : "badge-success"
    }`;

    // KPI 1: CPU
    const cpuPct = snap.cpu.usage_percent;
    document.getElementById("kpiCpuVal").textContent = `${cpuPct.toFixed(1)}%`;
    document.getElementById("kpiCpuSub").textContent = `${snap.cpu.logical_cores} logical / ${snap.cpu.physical_cores || "--"} phys`;
    document.getElementById("kpiCpuStatus").textContent = statusLabel(cpuPct, thresholds.cpu);
    document.getElementById("kpiCpuTs").textContent = tsTime;
    setRing("ringCpu", cpuPct);
    setTrendBadge("cpuTrend", cpuPct, prevCpu);
    prevCpu = cpuPct;

    // KPI 2: Memory
    const memPct = snap.memory.usage_percent;
    document.getElementById("kpiMemVal").textContent = `${memPct.toFixed(1)}%`;
    document.getElementById("kpiMemSub").textContent = `${snap.memory.used_gb} / ${snap.memory.total_gb} GB`;
    document.getElementById("kpiMemStatus").textContent = statusLabel(memPct, thresholds.memory);
    document.getElementById("kpiMemTs").textContent = tsTime;
    setRing("ringMem", memPct);
    setTrendBadge("memTrend", memPct, prevMem);
    prevMem = memPct;

    // KPI 3: Disk
    const diskPct = snap.disk.usage_percent;
    document.getElementById("kpiDiskVal").textContent = `${diskPct.toFixed(1)}%`;
    document.getElementById("kpiDiskSub").textContent = `${snap.disk.used_gb} / ${snap.disk.total_gb} GB`;
    document.getElementById("kpiDiskStatus").textContent = statusLabel(diskPct, thresholds.disk);
    document.getElementById("kpiDiskTs").textContent = tsTime;
    setRing("ringDisk", diskPct);

    // KPI 4: Network
    const up = snap.network.upload_kbps;
    const down = snap.network.download_kbps;
    document.getElementById("kpiNetVal").textContent = `${(up + down).toFixed(1)}`;
    document.getElementById("kpiNetSub").textContent = `↑ ${up} · ↓ ${down} KB/s`;
    document.getElementById("kpiNetTs").textContent = tsTime;
    setRing("ringNet", Math.min(100, (up + down) / 10));

    // KPI 5: Processes
    const ps = data.process_summary || {};
    document.getElementById("kpiProcVal").textContent = String(ps.total ?? snap.process_count);
    document.getElementById("kpiProcRunBadge").textContent = `${ps.running ?? 0} running`;
    document.getElementById("kpiProcSub").textContent = `${ps.sleeping ?? 0} sleeping · ${ps.zombie ?? 0} zombie`;
    document.getElementById("kpiProcTs").textContent = tsTime;

    // KPI 6: Uptime
    document.getElementById("kpiUptimeVal").textContent = formatUptime(snap.uptime_seconds);
    document.getElementById("kpiHostSub").textContent = snap.system.hostname || "Linux";
    document.getElementById("kpiOsSub").textContent = `${snap.system.os} ${snap.system.kernel}`;
    document.getElementById("kpiUpTs").textContent = tsTime;

    // Update Time-Series Charts
    if (cpuLabels.length === 0 && Array.isArray(data.history) && data.history.length > 0) {
        data.history.slice(-20).forEach((h) => {
            cpuLabels.push(new Date(h.timestamp).toLocaleTimeString());
            cpuSeries.push(h.cpu_percent);
            ramSeries.push(h.memory_percent);
            netUpSeries.push(h.net_sent_kbps);
            netDownSeries.push(h.net_recv_kbps);
        });
    }
    cpuLabels.push(tsTime);
    cpuSeries.push(cpuPct);
    ramSeries.push(memPct);
    netUpSeries.push(up);
    netDownSeries.push(down);
    if (cpuLabels.length > 24) {
        cpuLabels.shift();
        cpuSeries.shift();
        ramSeries.shift();
        netUpSeries.shift();
        netDownSeries.shift();
    }
    cpuTimeChart.update();
    ramTimeChart.update();
    netTimeChart.update();

    // Disk Donut
    diskDonutChart.data.datasets[0].data = [snap.disk.used_gb, snap.disk.available_gb];
    diskDonutChart.update();

    // Top CPU & Mem Bar Charts
    const topCpu = data.top_cpu_processes || [];
    topCpuChart.data.labels = topCpu.map((p) => `${p.name} (${p.pid})`);
    topCpuChart.data.datasets[0].data = topCpu.map((p) => p.cpu_percent);
    topCpuChart.update();

    const topMem = data.top_memory_processes || [];
    topMemChart.data.labels = topMem.map((p) => `${p.name} (${p.pid})`);
    topMemChart.data.datasets[0].data = topMem.map((p) => p.memory_percent);
    topMemChart.update();

    // Top Running Processes Table
    const tbody = document.getElementById("overviewProcTable");
    if (!topCpu.length) {
        tbody.innerHTML = '<tr><td colspan="6" class="empty-state">No process telemetry available.</td></tr>';
    } else {
        tbody.innerHTML = topCpu
            .map(
                (p) => `
            <tr>
                <td class="mono">${p.pid}</td>
                <td><strong>${escapeHtml(p.name)}</strong></td>
                <td>${escapeHtml(p.username)}</td>
                <td>${p.cpu_percent.toFixed(1)}%</td>
                <td>${p.memory_percent.toFixed(2)}%</td>
                <td><span class="badge badge-teal">${escapeHtml(p.status)}</span></td>
            </tr>`
            )
            .join("");
    }

    // Health Summary & Alerts
    document.getElementById("healthSummaryBox").innerHTML = `
        <div class="kv-row"><span>Configured CPU Threshold</span><strong>${thresholds.cpu}%</strong></div>
        <div class="kv-row"><span>Configured Memory Threshold</span><strong>${thresholds.memory}%</strong></div>
        <div class="kv-row"><span>Configured Disk Threshold</span><strong>${thresholds.disk}%</strong></div>
        <div class="kv-row"><span>Available Physical RAM</span><strong>${snap.memory.available_gb} GB</strong></div>
    `;

    const alertsBox = document.getElementById("overviewAlertsList");
    const alerts = data.recent_alerts || [];
    if (!alerts.length) {
        alertsBox.innerHTML = '<div class="alert-banner success" style="margin-bottom:0;">All monitored resources are operating within normal baselines.</div>';
    } else {
        alertsBox.innerHTML = alerts
            .slice(0, 4)
            .map(
                (a) => `
            <div class="alert-banner ${a.severity === "critical" ? "error" : "warning"}" style="margin-bottom:8px;">
                <strong>${escapeHtml(a.title)}</strong>
                <div style="margin-top:3px;font-size:12px;">${escapeHtml(a.explanation)}</div>
            </div>`
            )
            .join("");
    }
}

async function pollOverview() {
    const errBox = document.getElementById("overviewError");
    try {
        const res = await apiFetch("/api/system/overview");
        if (!res.ok) throw new Error("Unable to retrieve live system telemetry.");
        const data = await res.json();
        errBox.style.display = "none";
        setConnectionStatus(true);
        renderOverview(data);
    } catch (err) {
        setConnectionStatus(false);
        errBox.textContent = `Connection Error: ${err.message}. Live Linux telemetry could not be loaded.`;
        errBox.style.display = "block";
    }
}

(async () => {
    await initAppShell("dashboard");
    await pollOverview();
    const intervalMs = Math.max(2000, (window.NEXUS.settings.refresh_interval_sec || 2) * 1000);
    setInterval(pollOverview, intervalMs);
})();
