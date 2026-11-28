/* Live Monitoring Page Controller */

const monLabels = [];
const monCpuData = [];
const monMemData = [];
const monNetUp = [];
const monNetDown = [];

const monCpuMemChart = new Chart(document.getElementById("monCpuMemChart"), {
    type: "line",
    data: {
        labels: monLabels,
        datasets: [
            {
                label: "CPU %",
                data: monCpuData,
                borderColor: "#0F8B83",
                backgroundColor: "rgba(15, 139, 131, 0.12)",
                fill: true,
                tension: 0.3,
                pointRadius: 2,
            },
            {
                label: "RAM %",
                data: monMemData,
                borderColor: "#F07869",
                backgroundColor: "rgba(240, 120, 105, 0.10)",
                fill: false,
                tension: 0.3,
                pointRadius: 2,
            },
        ],
    },
    options: {
        responsive: true,
        maintainAspectRatio: false,
        animation: false,
        scales: { y: { min: 0, max: 100 }, x: { ticks: { maxTicksLimit: 6 } } },
    },
});

const monNetChart = new Chart(document.getElementById("monNetChart"), {
    type: "line",
    data: {
        labels: monLabels,
        datasets: [
            { label: "Upload KB/s", data: monNetUp, borderColor: "#F07869", tension: 0.3, pointRadius: 2 },
            { label: "Download KB/s", data: monNetDown, borderColor: "#0F8B83", tension: 0.3, pointRadius: 2 },
        ],
    },
    options: {
        responsive: true,
        maintainAspectRatio: false,
        animation: false,
        scales: { y: { beginAtZero: true }, x: { ticks: { maxTicksLimit: 6 } } },
    },
});

function renderMonitoring(snap) {
    const ts = new Date(snap.timestamp).toLocaleTimeString();
    document.getElementById("monTimestamp").textContent = `Last Sample: ${ts}`;

    // Summary cards
    document.getElementById("monCpuPct").textContent = `${snap.cpu.usage_percent.toFixed(1)}%`;
    const freqTxt = snap.cpu.frequency?.available
        ? `${snap.cpu.frequency.current_mhz} MHz`
        : "Freq N/A in WSL2";
    document.getElementById("monCpuMeta").textContent = `${snap.cpu.logical_cores} logical / ${snap.cpu.physical_cores || "--"} physical · ${freqTxt}`;

    document.getElementById("monMemPct").textContent = `${snap.memory.usage_percent.toFixed(1)}%`;
    document.getElementById("monMemMeta").textContent = `${snap.memory.used_gb} / ${snap.memory.total_gb} GB · Swap ${snap.memory.swap.usage_percent}%`;

    document.getElementById("monDiskPct").textContent = `${snap.disk.usage_percent.toFixed(1)}%`;
    document.getElementById("monDiskMeta").textContent = `${snap.disk.used_gb} GB used · ${snap.disk.available_gb} GB free`;

    document.getElementById("monNetSpeed").textContent = `↑ ${snap.network.upload_kbps} · ↓ ${snap.network.download_kbps} KB/s`;
    document.getElementById("monNetTotals").textContent = `Sent ${snap.network.sent_mb} MB · Recv ${snap.network.recv_mb} MB`;

    // Charts
    monLabels.push(ts);
    monCpuData.push(snap.cpu.usage_percent);
    monMemData.push(snap.memory.usage_percent);
    monNetUp.push(snap.network.upload_kbps);
    monNetDown.push(snap.network.download_kbps);
    if (monLabels.length > 25) {
        monLabels.shift();
        monCpuData.shift();
        monMemData.shift();
        monNetUp.shift();
        monNetDown.shift();
    }
    monCpuMemChart.update();
    monNetChart.update();

    // Per-core CPU
    const loadAvg = snap.cpu.load_average ? snap.cpu.load_average.join(", ") : "Unavailable";
    document.getElementById("monFreqSubtitle").textContent = `Clock: ${freqTxt} · Load Avg (1m, 5m, 15m): ${loadAvg}`;
    document.getElementById("perCoreGrid").innerHTML = (snap.cpu.per_core || [])
        .map((val, idx) => {
            const cls = val >= 85 ? "danger" : val >= 65 ? "warning" : "";
            return `
            <div class="core-tile">
                <div class="core-tile-head"><span>Core ${idx}</span><strong>${val.toFixed(1)}%</strong></div>
                <div class="progress-bar"><div class="progress-fill ${cls}" style="width:${Math.min(100, val)}%;"></div></div>
            </div>`;
        })
        .join("");

    // Memory breakdown
    document.getElementById("monMemBreakdown").innerHTML = `
        <div class="kv-row"><span>Total Physical RAM</span><strong>${snap.memory.total_gb} GB</strong></div>
        <div class="kv-row"><span>Used RAM</span><strong>${snap.memory.used_gb} GB (${snap.memory.usage_percent}%)</strong></div>
        <div class="kv-row"><span>Available RAM</span><strong>${snap.memory.available_gb} GB</strong></div>
        <div class="kv-row"><span>Buffers / Cached</span><strong>${snap.memory.buffers_gb} GB / ${snap.memory.cached_gb} GB</strong></div>
        <div class="kv-row"><span>Swap Total / Used</span><strong>${snap.memory.swap.total_gb} GB / ${snap.memory.swap.used_gb} GB (${snap.memory.swap.usage_percent}%)</strong></div>
    `;

    // Disk IO & System
    const io = snap.disk.io;
    const ioText = io?.available
        ? `${io.read_mb} MB read (${io.read_count}) / ${io.write_mb} MB written (${io.write_count})`
        : "Disk I/O counters unavailable";
    document.getElementById("monSysBreakdown").innerHTML = `
        <div class="kv-row"><span>Hostname</span><strong>${escapeHtml(snap.system.hostname)}</strong></div>
        <div class="kv-row"><span>Platform / Kernel</span><strong>${escapeHtml(snap.system.os)} · ${escapeHtml(snap.system.kernel)}</strong></div>
        <div class="kv-row"><span>Uptime</span><strong>${escapeHtml(snap.uptime_formatted)}</strong></div>
        <div class="kv-row"><span>Disk I/O Counters</span><strong>${escapeHtml(ioText)}</strong></div>
        <div class="kv-row"><span>Active PIDs</span><strong>${snap.process_count}</strong></div>
    `;

    // Partitions
    document.getElementById("monPartitionsBody").innerHTML = (snap.disk.partitions || [])
        .map(
            (p) => `
        <tr>
            <td class="mono">${escapeHtml(p.mountpoint)}</td>
            <td class="mono">${escapeHtml(p.device)}</td>
            <td>${escapeHtml(p.fstype)}</td>
            <td>${p.used_gb} / ${p.total_gb} GB</td>
            <td><span class="badge ${p.usage_percent >= 90 ? "badge-danger" : "badge-teal"}">${p.usage_percent}%</span></td>
        </tr>`
        )
        .join("") || '<tr><td colspan="5" class="empty-state">No partitions reported.</td></tr>';

    // Interfaces
    document.getElementById("monInterfacesBody").innerHTML = (snap.network.interfaces || [])
        .map(
            (n) => `
        <tr>
            <td class="mono"><strong>${escapeHtml(n.name)}</strong></td>
            <td class="mono">${escapeHtml(n.ipv4)}</td>
            <td><span class="badge ${n.is_up ? "badge-success" : "badge-neutral"}">${n.is_up ? "UP" : "DOWN"}</span></td>
            <td>${n.bytes_sent_mb} MB</td>
            <td>${n.bytes_recv_mb} MB</td>
        </tr>`
        )
        .join("") || '<tr><td colspan="5" class="empty-state">No interfaces reported.</td></tr>';
}

async function pollMonitoring() {
    const errBox = document.getElementById("monError");
    try {
        const res = await apiFetch("/api/monitoring/all");
        if (!res.ok) throw new Error("Failed to fetch monitoring metrics.");
        const data = await res.json();
        errBox.style.display = "none";
        setConnectionStatus(true);
        renderMonitoring(data);
    } catch (err) {
        setConnectionStatus(false);
        errBox.textContent = err.message;
        errBox.style.display = "block";
    }
}

(async () => {
    await initAppShell("monitoring");
    document.getElementById("monRefreshBtn").addEventListener("click", pollMonitoring);
    await pollMonitoring();
    const intervalMs = Math.max(2000, (window.NEXUS.settings.refresh_interval_sec || 2) * 1000);
    setInterval(pollMonitoring, intervalMs);
})();
