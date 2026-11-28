/* Reports & Exports Controller */

let currentCsvRows = [];
let currentCsvName = "nexus_report.csv";
let repVisualChart = null;

function downloadCsv(rows, filename) {
    const csvContent = rows
        .map((r) =>
            r
                .map((cell) => {
                    const str = String(cell ?? "");
                    return `"${str.replace(/"/g, '""')}"`;
                })
                .join(",")
        )
        .join("\n");
    const blob = new Blob([csvContent], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
}

function renderReportChart(labels, datasets) {
    const wrap = document.getElementById("repChartWrap");
    wrap.style.display = "block";
    if (repVisualChart) repVisualChart.destroy();
    repVisualChart = new Chart(document.getElementById("repVisualChart"), {
        type: "bar",
        data: { labels, datasets },
        options: { responsive: true, maintainAspectRatio: false, scales: { y: { beginAtZero: true } } },
    });
}

async function generateReport() {
    const type = document.getElementById("repTypeSelect").value;
    const errBox = document.getElementById("repError");
    const body = document.getElementById("repBody");
    const chartWrap = document.getElementById("repChartWrap");
    errBox.style.display = "none";
    chartWrap.style.display = "none";
    body.innerHTML = '<div class="empty-state">Generating report...</div>';

    try {
        document.getElementById("repHeaderTime").textContent = `Generated: ${new Date().toLocaleString()}`;

        if (["health", "resources", "processes", "history"].includes(type)) {
            const res = await apiFetch(`/api/reports?type=${type}&format=json`);
            const data = await res.json();
            if (!res.ok) throw new Error(data.error || "Failed to generate report.");
            document.getElementById("repHeaderTitle").textContent = data.title;

            if (type === "health") {
                const s = data.snapshot;
                const alerts = data.alerts || [];
                currentCsvName = "nexus_system_health_report.csv";
                currentCsvRows = [
                    ["Section", "Metric", "Value"],
                    ["Host", "Hostname / OS", `${data.system_info.hostname} / ${data.system_info.distribution}`],
                    ["CPU", "Usage %", `${s.cpu.usage_percent}%`],
                    ["Memory", "Usage %", `${s.memory.usage_percent}% (${s.memory.used_gb}/${s.memory.total_gb} GB)`],
                    ["Disk", "Usage %", `${s.disk.usage_percent}% (${s.disk.used_gb}/${s.disk.total_gb} GB)`],
                    ["Network", "Up / Down KB/s", `${s.network.upload_kbps} / ${s.network.download_kbps}`],
                ];
                body.innerHTML = `
                    <div class="alert-banner info">
                        <strong>Findings:</strong> Host <strong>${escapeHtml(data.system_info.hostname)}</strong> (${escapeHtml(data.system_info.distribution)}) is running at
                        <strong>${s.cpu.usage_percent}% CPU</strong>, <strong>${s.memory.usage_percent}% Memory</strong>, and <strong>${s.disk.usage_percent}% Disk</strong> across ${s.process_count} processes.
                    </div>
                    <div class="table-wrap" style="margin-bottom:14px;">
                        <table class="data-table">
                            <thead><tr><th>Resource</th><th>Utilization</th><th>Capacity / Details</th></tr></thead>
                            <tbody>
                                <tr><td>CPU</td><td>${s.cpu.usage_percent}%</td><td>${s.cpu.logical_cores} logical cores</td></tr>
                                <tr><td>Memory</td><td>${s.memory.usage_percent}%</td><td>${s.memory.used_gb} / ${s.memory.total_gb} GB</td></tr>
                                <tr><td>Disk (/)</td><td>${s.disk.usage_percent}%</td><td>${s.disk.used_gb} / ${s.disk.total_gb} GB</td></tr>
                                <tr><td>Network</td><td>↑ ${s.network.upload_kbps} · ↓ ${s.network.download_kbps} KB/s</td><td>Sent ${s.network.sent_mb} MB / Recv ${s.network.recv_mb} MB</td></tr>
                            </tbody>
                        </table>
                    </div>
                    <h3 style="font-size:14px;margin-bottom:8px;">Recent Alerts (${alerts.length})</h3>
                    <div class="table-wrap">
                        <table class="data-table">
                            <thead><tr><th>Severity</th><th>Category</th><th>Title</th><th>Explanation</th></tr></thead>
                            <tbody>${alerts.length ? alerts.slice(0, 8).map((a) => `<tr><td>${escapeHtml(a.severity)}</td><td>${escapeHtml(a.category)}</td><td>${escapeHtml(a.title)}</td><td>${escapeHtml(a.explanation)}</td></tr>`).join("") : '<tr><td colspan="4" class="empty-state">No alerts recorded.</td></tr>'}</tbody>
                        </table>
                    </div>
                `;
                renderReportChart(["CPU %", "Memory %", "Disk %"], [{ label: "Current Utilization %", data: [s.cpu.usage_percent, s.memory.usage_percent, s.disk.usage_percent], backgroundColor: ["#0F8B83", "#12645F", "#F07869"], borderRadius: 6 }]);
            } else if (type === "resources") {
                const s = data.snapshot;
                currentCsvName = "nexus_resource_utilization.csv";
                currentCsvRows = [
                    ["Metric", "Value", "Details"],
                    ["CPU %", s.cpu.usage_percent, `${s.cpu.logical_cores} cores`],
                    ["RAM %", s.memory.usage_percent, `${s.memory.used_gb}/${s.memory.total_gb} GB`],
                    ["Swap %", s.memory.swap.usage_percent, `${s.memory.swap.used_gb}/${s.memory.swap.total_gb} GB`],
                    ["Disk %", s.disk.usage_percent, `${s.disk.used_gb}/${s.disk.total_gb} GB`],
                ];
                body.innerHTML = `
                    <div class="kv-list">
                        <div class="kv-row"><span>CPU Utilization</span><strong>${s.cpu.usage_percent}% (${s.cpu.logical_cores} logical cores)</strong></div>
                        <div class="kv-row"><span>Physical RAM</span><strong>${s.memory.used_gb} / ${s.memory.total_gb} GB (${s.memory.usage_percent}%)</strong></div>
                        <div class="kv-row"><span>Swap Space</span><strong>${s.memory.swap.used_gb} / ${s.memory.swap.total_gb} GB (${s.memory.swap.usage_percent}%)</strong></div>
                        <div class="kv-row"><span>Root Filesystem</span><strong>${s.disk.used_gb} / ${s.disk.total_gb} GB (${s.disk.usage_percent}%)</strong></div>
                        <div class="kv-row"><span>Network Totals</span><strong>Sent ${s.network.sent_mb} MB · Received ${s.network.recv_mb} MB</strong></div>
                    </div>
                `;
                renderReportChart(["CPU %", "RAM %", "Swap %", "Disk %"], [{ label: "Utilization %", data: [s.cpu.usage_percent, s.memory.usage_percent, s.memory.swap.usage_percent, s.disk.usage_percent], backgroundColor: "#0F8B83", borderRadius: 6 }]);
            } else if (type === "processes") {
                const procs = data.processes || [];
                currentCsvName = "nexus_process_summary.csv";
                currentCsvRows = [["PID", "Name", "User", "CPU %", "Mem %", "Status"], ...procs.map((p) => [p.pid, p.name, p.username, p.cpu_percent, p.memory_percent, p.status])];
                body.innerHTML = `
                    <div class="alert-banner info">
                        Total Processes: <strong>${data.summary.total}</strong> · Running: <strong>${data.summary.running}</strong> · Sleeping: <strong>${data.summary.sleeping}</strong>
                    </div>
                    <div class="table-wrap">
                        <table class="data-table">
                            <thead><tr><th>PID</th><th>Name</th><th>User</th><th>CPU %</th><th>Memory %</th><th>Status</th></tr></thead>
                            <tbody>${procs.map((p) => `<tr><td class="mono">${p.pid}</td><td><strong>${escapeHtml(p.name)}</strong></td><td>${escapeHtml(p.username)}</td><td>${p.cpu_percent}%</td><td>${p.memory_percent}%</td><td>${escapeHtml(p.status)}</td></tr>`).join("")}</tbody>
                        </table>
                    </div>
                `;
            } else if (type === "history") {
                const s = data.summary;
                currentCsvName = "nexus_performance_history.csv";
                currentCsvRows = [
                    ["Range", "Samples", "CPU Avg", "CPU Max", "Mem Avg", "Mem Max", "Disk Avg"],
                    [s.range, s.sample_count, s.cpu.avg, s.cpu.max, s.memory.avg, s.memory.max, s.disk.avg],
                ];
                body.innerHTML = `
                    <div class="alert-banner info">
                        Analyzed <strong>${s.sample_count}</strong> real telemetry samples over range <strong>${escapeHtml(s.range)}</strong>. CPU trend: <strong>${escapeHtml(s.cpu_trend)}</strong>.
                    </div>
                    <div class="table-wrap">
                        <table class="data-table">
                            <thead><tr><th>Metric</th><th>Average</th><th>Minimum</th><th>Peak (Max)</th></tr></thead>
                            <tbody>
                                <tr><td>CPU %</td><td>${s.cpu.avg}%</td><td>${s.cpu.min}%</td><td>${s.cpu.max}%</td></tr>
                                <tr><td>Memory %</td><td>${s.memory.avg}%</td><td>${s.memory.min}%</td><td>${s.memory.max}%</td></tr>
                                <tr><td>Disk %</td><td>${s.disk.avg}%</td><td>${s.disk.min}%</td><td>${s.disk.max}%</td></tr>
                            </tbody>
                        </table>
                    </div>
                `;
            }
            return;
        }

        if (type === "scheduling") {
            document.getElementById("repHeaderTitle").textContent = "CPU Scheduling Algorithm Comparison Report";
            const res = await apiFetch("/api/scheduling/compare", {
                method: "POST",
                body: JSON.stringify({
                    quantum: 2,
                    processes: [
                        { pid: "P1", arrival: 0, burst: 6, priority: 2 },
                        { pid: "P2", arrival: 1, burst: 4, priority: 1 },
                        { pid: "P3", arrival: 2, burst: 8, priority: 4 },
                        { pid: "P4", arrival: 3, burst: 3, priority: 3 },
                    ],
                }),
            });
            const data = await res.json();
            if (!res.ok) throw new Error(data.error);
            currentCsvName = "nexus_cpu_scheduling_comparison.csv";
            currentCsvRows = [
                ["Algorithm", "Avg Waiting", "Avg Turnaround", "Avg Response", "CPU Util %", "Throughput"],
                ...data.comparisons.map((c) => [c.label, c.summary.avg_waiting_time, c.summary.avg_turnaround_time, c.summary.avg_response_time, c.summary.cpu_utilization, c.summary.throughput]),
            ];
            body.innerHTML = `
                <div class="alert-banner info">Benchmark 4-process workload (quantum=2). Lowest Avg Waiting: <strong>${escapeHtml(data.recommendation.lowest_avg_waiting.toUpperCase())}</strong>.</div>
                <div class="table-wrap">
                    <table class="data-table">
                        <thead><tr><th>Algorithm</th><th>Avg Wait</th><th>Avg Turnaround</th><th>Avg Response</th><th>CPU Util</th><th>Throughput</th></tr></thead>
                        <tbody>${data.comparisons.map((c) => `<tr><td><strong>${escapeHtml(c.label)}</strong></td><td>${c.summary.avg_waiting_time}</td><td>${c.summary.avg_turnaround_time}</td><td>${c.summary.avg_response_time}</td><td>${c.summary.cpu_utilization}%</td><td>${c.summary.throughput}</td></tr>`).join("")}</tbody>
                    </table>
                </div>
            `;
            renderReportChart(data.comparisons.map((c) => c.algorithm.toUpperCase()), [
                { label: "Avg Waiting", data: data.comparisons.map((c) => c.summary.avg_waiting_time), backgroundColor: "#0F8B83", borderRadius: 5 },
                { label: "Avg Turnaround", data: data.comparisons.map((c) => c.summary.avg_turnaround_time), backgroundColor: "#F07869", borderRadius: 5 },
            ]);
        } else if (type === "memory") {
            document.getElementById("repHeaderTitle").textContent = "Memory Algorithm Comparison Report";
            const [repRes, allocRes] = await Promise.all([
                apiFetch("/api/memory/replacement", { method: "POST", body: JSON.stringify({ algorithm: "lru", frames: 3, reference_string: [7, 0, 1, 2, 0, 3, 0, 4, 2, 3, 0, 3, 2], compare: true }) }),
                apiFetch("/api/memory/allocation", { method: "POST", body: JSON.stringify({ strategy: "first_fit", blocks: [100, 500, 200, 300, 600], processes: [212, 417, 112, 426], compare: true }) }),
            ]);
            const rep = await repRes.json();
            const alloc = await allocRes.json();
            currentCsvName = "nexus_memory_comparison.csv";
            currentCsvRows = [
                ["Category", "Algorithm", "Primary Metric", "Secondary Metric"],
                ...rep.comparisons.map((c) => ["Page Replacement", c.algorithm, `${c.page_faults} faults`, `${c.hit_percent}% hit`]),
                ...alloc.comparisons.map((c) => ["Memory Allocation", c.label, `${c.utilization_percent}% util`, `${c.total_internal_fragmentation} KB internal frag`]),
            ];
            body.innerHTML = `
                <h3 style="font-size:14px;margin-bottom:8px;">Page Replacement (3 Frames)</h3>
                <div class="table-wrap" style="margin-bottom:16px;">
                    <table class="data-table">
                        <thead><tr><th>Algorithm</th><th>Page Faults</th><th>Page Hits</th><th>Hit Ratio</th></tr></thead>
                        <tbody>${rep.comparisons.map((c) => `<tr><td><strong>${c.algorithm}</strong></td><td>${c.page_faults}</td><td>${c.page_hits}</td><td>${c.hit_percent}%</td></tr>`).join("")}</tbody>
                    </table>
                </div>
                <h3 style="font-size:14px;margin-bottom:8px;">Contiguous Allocation Comparison</h3>
                <div class="table-wrap">
                    <table class="data-table">
                        <thead><tr><th>Strategy</th><th>Allocated</th><th>Utilization</th><th>Internal Frag</th><th>External Frag</th></tr></thead>
                        <tbody>${alloc.comparisons.map((c) => `<tr><td><strong>${c.label}</strong></td><td>${c.allocated_count}</td><td>${c.utilization_percent}%</td><td>${c.total_internal_fragmentation} KB</td><td>${c.total_external_fragmentation} KB</td></tr>`).join("")}</tbody>
                    </table>
                </div>
            `;
            renderReportChart(rep.comparisons.map((c) => c.algorithm), [
                { label: "Page Faults", data: rep.comparisons.map((c) => c.page_faults), backgroundColor: "#F07869", borderRadius: 5 },
                { label: "Page Hits", data: rep.comparisons.map((c) => c.page_hits), backgroundColor: "#0F8B83", borderRadius: 5 },
            ]);
        } else if (type === "deadlock") {
            document.getElementById("repHeaderTitle").textContent = "Deadlock Analysis Report (Banker's Algorithm)";
            const res = await apiFetch("/api/deadlock/safety", {
                method: "POST",
                body: JSON.stringify({
                    available: [3, 3, 2],
                    allocation: [[0, 1, 0], [2, 0, 0], [3, 0, 2], [2, 1, 1], [0, 0, 2]],
                    maximum: [[7, 5, 3], [3, 2, 2], [9, 0, 2], [2, 2, 2], [4, 3, 3]],
                }),
            });
            const data = await res.json();
            currentCsvName = "nexus_deadlock_analysis.csv";
            currentCsvRows = [
                ["Step", "Process", "Work Before", "Need", "Work After"],
                ...data.steps.map((s) => [s.step, s.process, s.work_before.join(" "), s.need.join(" "), s.work_after.join(" ")]),
            ];
            body.innerHTML = `
                <div class="alert-banner ${data.is_safe ? "success" : "error"}">${escapeHtml(data.summary)}</div>
                <div class="table-wrap">
                    <table class="data-table">
                        <thead><tr><th>Step</th><th>Process</th><th>Work Before</th><th>Need</th><th>Work After</th></tr></thead>
                        <tbody>${data.steps.map((s) => `<tr><td>${s.step}</td><td class="mono"><strong>${s.process}</strong></td><td class="mono">[${s.work_before.join(", ")}]</td><td class="mono">[${s.need.join(", ")}]</td><td class="mono">[${s.work_after.join(", ")}]</td></tr>`).join("")}</tbody>
                    </table>
                </div>
            `;
        }
    } catch (err) {
        errBox.textContent = err.message;
        errBox.style.display = "block";
    }
}

(async () => {
    await initAppShell("reports");
    document.getElementById("repGenerateBtn").addEventListener("click", generateReport);
    document.getElementById("repCsvBtn").addEventListener("click", () => {
        if (!currentCsvRows.length) {
            showToast("Generate a report first.", "error");
            return;
        }
        downloadCsv(currentCsvRows, currentCsvName);
    });
    document.getElementById("repPrintBtn").addEventListener("click", () => window.print());
    await generateReport();
})();
