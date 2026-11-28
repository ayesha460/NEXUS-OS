/* Performance Analytics Controller */

let activeRange = "24h";
let trendChart = null;
let hourlyChart = null;

async function loadAnalytics(rangeKey = activeRange, start = null, end = null) {
    activeRange = rangeKey;
    const errBox = document.getElementById("anError");
    errBox.style.display = "none";

    const qs = new URLSearchParams({ range: rangeKey });
    if (rangeKey === "custom" && start && end) {
        qs.set("start", new Date(start).toISOString());
        qs.set("end", new Date(end).toISOString());
    }
    document.getElementById("anExportCsvBtn").href = `/api/analytics/export?${qs.toString()}`;

    try {
        const [histRes, sumRes] = await Promise.all([
            apiFetch(`/api/analytics/history?${qs.toString()}`),
            apiFetch(`/api/analytics/summary?${qs.toString()}`),
        ]);
        const hist = await histRes.json();
        const sum = await sumRes.json();
        if (!histRes.ok) throw new Error(hist.error || "Failed to load analytics history.");
        if (!sumRes.ok) throw new Error(sum.error || "Failed to load analytics summary.");

        document.getElementById("anSamplesVal").textContent = String(sum.sample_count);
        document.getElementById("anTrendLabel").textContent = `CPU Trend: ${sum.cpu_trend}`;
        document.getElementById("anCpuVal").textContent = `${sum.cpu.avg}% / ${sum.cpu.max}%`;
        document.getElementById("anCpuMin").textContent = `Min: ${sum.cpu.min}%`;
        document.getElementById("anMemVal").textContent = `${sum.memory.avg}% / ${sum.memory.max}%`;
        document.getElementById("anMemMin").textContent = `Min: ${sum.memory.min}%`;
        document.getElementById("anDiskVal").textContent = `${sum.disk.avg}% / ${sum.disk.max}%`;
        document.getElementById("anNetPeak").textContent = `Peak ↑ ${sum.network_upload_kbps.max} / ↓ ${sum.network_download_kbps.max} KB/s`;

        const samples = hist.samples || [];
        if (trendChart) trendChart.destroy();
        trendChart = new Chart(document.getElementById("anTrendChart"), {
            type: "line",
            data: {
                labels: samples.map((s) => new Date(s.timestamp).toLocaleTimeString()),
                datasets: [
                    { label: "CPU %", data: samples.map((s) => s.cpu_percent), borderColor: "#0F8B83", tension: 0.25, pointRadius: 1.5 },
                    { label: "Memory %", data: samples.map((s) => s.memory_percent), borderColor: "#F07869", tension: 0.25, pointRadius: 1.5 },
                ],
            },
            options: { responsive: true, maintainAspectRatio: false, scales: { y: { min: 0, max: 100 }, x: { ticks: { maxTicksLimit: 8 } } } },
        });

        const hourly = hist.hourly || [];
        if (hourlyChart) hourlyChart.destroy();
        hourlyChart = new Chart(document.getElementById("anHourlyChart"), {
            type: "bar",
            data: {
                labels: hourly.map((h) => h.bucket),
                datasets: [
                    { label: "CPU Avg %", data: hourly.map((h) => h.cpu_avg), backgroundColor: "#0F8B83", borderRadius: 5 },
                    { label: "CPU Peak %", data: hourly.map((h) => h.cpu_peak), backgroundColor: "#F07869", borderRadius: 5 },
                    { label: "Memory Avg %", data: hourly.map((h) => h.memory_avg), backgroundColor: "#12645F", borderRadius: 5 },
                ],
            },
            options: { responsive: true, maintainAspectRatio: false, scales: { y: { min: 0, max: 100 } } },
        });

        const tbody = document.getElementById("anRollupBody");
        if (!hourly.length) {
            tbody.innerHTML = '<tr><td colspan="6" class="empty-state">No historical samples collected in this range yet. Keep the server running for a few seconds to accumulate telemetry.</td></tr>';
        } else {
            tbody.innerHTML = hourly
                .map(
                    (h) => `
                <tr>
                    <td class="mono"><strong>${escapeHtml(h.bucket)}</strong></td>
                    <td>${h.samples}</td>
                    <td>${h.cpu_avg}% / ${h.cpu_peak}%</td>
                    <td>${h.memory_avg}% / ${h.memory_peak}%</td>
                    <td>${h.disk_avg}%</td>
                    <td>↑ ${h.net_sent_avg_kbps} / ↓ ${h.net_recv_avg_kbps}</td>
                </tr>`
                )
                .join("");
        }
    } catch (err) {
        errBox.textContent = err.message;
        errBox.style.display = "block";
    }
}

(async () => {
    await initAppShell("analytics");

    document.querySelectorAll(".an-range-btn").forEach((btn) => {
        btn.addEventListener("click", () => {
            document.querySelectorAll(".an-range-btn").forEach((b) => {
                b.className = "btn btn-secondary btn-sm an-range-btn";
            });
            btn.className = "btn btn-primary btn-sm an-range-btn";
            loadAnalytics(btn.dataset.range);
        });
    });

    document.getElementById("anCustomApplyBtn").addEventListener("click", () => {
        const s = document.getElementById("anCustomStart").value;
        const e = document.getElementById("anCustomEnd").value;
        if (!s || !e) {
            showToast("Select both start and end timestamps.", "error");
            return;
        }
        loadAnalytics("custom", s, e);
    });

    await loadAnalytics("24h");
})();
