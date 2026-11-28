/* CPU Scheduling Lab Controller */

const DEFAULT_WORKLOAD = [
    { pid: "P1", arrival: 0, burst: 6, priority: 2 },
    { pid: "P2", arrival: 1, burst: 4, priority: 1 },
    { pid: "P3", arrival: 2, burst: 8, priority: 4 },
    { pid: "P4", arrival: 3, burst: 3, priority: 3 },
];

const GANTT_COLORS = ["#0F8B83", "#12645F", "#F07869", "#26966F", "#E9A23B", "#3B7A9E", "#7B61FF", "#D9534F"];
let compareChartInstance = null;

function renderInputRows(rows) {
    const tbody = document.getElementById("schedInputBody");
    tbody.innerHTML = rows
        .map(
            (r, idx) => `
        <tr>
            <td><input class="form-control sched-pid" style="width:76px;" value="${escapeHtml(r.pid)}"></td>
            <td><input class="form-control sched-arr" style="width:90px;" type="number" min="0" value="${r.arrival}"></td>
            <td><input class="form-control sched-burst" style="width:90px;" type="number" min="1" value="${r.burst}"></td>
            <td><input class="form-control sched-prio" style="width:90px;" type="number" min="1" value="${r.priority}"></td>
            <td><button type="button" class="btn btn-secondary btn-sm" onclick="removeSchedRow(${idx})">✕</button></td>
        </tr>`
        )
        .join("");
}

function collectWorkload() {
    const rows = Array.from(document.querySelectorAll("#schedInputBody tr"));
    return rows.map((tr) => ({
        pid: tr.querySelector(".sched-pid").value.trim(),
        arrival: Number(tr.querySelector(".sched-arr").value),
        burst: Number(tr.querySelector(".sched-burst").value),
        priority: Number(tr.querySelector(".sched-prio").value),
    }));
}

window.removeSchedRow = function (idx) {
    const current = collectWorkload();
    if (current.length <= 1) {
        showToast("At least one process is required.", "error");
        return;
    }
    current.splice(idx, 1);
    renderInputRows(current);
};

function colorForPid(pid, pidOrder) {
    const idx = pidOrder.indexOf(pid);
    return GANTT_COLORS[(idx >= 0 ? idx : 0) % GANTT_COLORS.length];
}

function renderSingleResult(res) {
    const s = res.summary;
    document.getElementById("schedAssumptions").innerHTML = `<strong>Assumptions:</strong> ${escapeHtml(res.assumptions)}`;

    const cards = document.getElementById("schedSummaryCards");
    cards.style.display = "grid";
    cards.innerHTML = `
        <article class="kpi-card"><div class="kpi-label">Avg Waiting</div><div class="kpi-value">${s.avg_waiting_time}</div><div class="kpi-sub">time units</div></article>
        <article class="kpi-card"><div class="kpi-label">Avg Turnaround</div><div class="kpi-value">${s.avg_turnaround_time}</div><div class="kpi-sub">time units</div></article>
        <article class="kpi-card"><div class="kpi-label">Avg Response</div><div class="kpi-value">${s.avg_response_time}</div><div class="kpi-sub">time units</div></article>
        <article class="kpi-card"><div class="kpi-label">CPU Utilization</div><div class="kpi-value">${s.cpu_utilization}%</div><div class="kpi-sub">${s.busy_time} / ${s.total_time} busy</div></article>
        <article class="kpi-card"><div class="kpi-label">Throughput</div><div class="kpi-value">${s.throughput}</div><div class="kpi-sub">jobs / unit</div></article>
        <article class="kpi-card"><div class="kpi-label">Context Switches</div><div class="kpi-value">${s.context_switches}</div><div class="kpi-sub">Idle: ${s.idle_time}u</div></article>
    `;

    // Gantt chart
    document.getElementById("schedGanttCard").style.display = "block";
    document.getElementById("schedResultTitle").textContent = `${res.label} — Gantt Chart`;
    document.getElementById("schedPreemptBadge").textContent = res.preemptive ? "Preemptive" : "Non-Preemptive";
    const seq = res.schedule.map((seg) => `${seg.pid} (${seg.start}→${seg.end})`).join("  |  ");
    document.getElementById("schedSequenceText").textContent = `Execution Sequence: ${seq}`;

    const pidOrder = res.metrics.map((m) => m.pid);
    const totalSpan = Math.max(1, s.total_time);
    const trackHtml = res.schedule
        .map((seg) => {
            const dur = seg.end - seg.start;
            const pct = (dur / totalSpan) * 100;
            const bg = seg.is_idle ? "" : `background:${colorForPid(seg.pid, pidOrder)};`;
            return `<div class="gantt-block ${seg.is_idle ? "idle" : ""}" style="width:${pct}%;${bg}" title="${escapeHtml(seg.pid)}: ${seg.start} to ${seg.end}">${escapeHtml(seg.pid)}</div>`;
        })
        .join("");

    const ticksHtml = res.schedule
        .map((seg, i) => {
            const dur = seg.end - seg.start;
            const pct = (dur / totalSpan) * 100;
            return `<div class="gantt-tick-item" style="width:${pct}%;"><span>${seg.start}</span>${i === res.schedule.length - 1 ? `<span>${seg.end}</span>` : ""}</div>`;
        })
        .join("");

    document.getElementById("ganttContainer").innerHTML = `
        <div class="gantt-track">${trackHtml}</div>
        <div class="gantt-ticks">${ticksHtml}</div>
    `;

    // Process metrics table
    document.getElementById("schedTableCard").style.display = "block";
    document.getElementById("schedMetricsBody").innerHTML = res.metrics
        .map(
            (m) => `
        <tr>
            <td class="mono"><strong>${escapeHtml(m.pid)}</strong></td>
            <td>${m.arrival}</td>
            <td>${m.burst}</td>
            <td>${m.priority}</td>
            <td>${m.start}</td>
            <td>${m.completion}</td>
            <td><strong>${m.turnaround}</strong></td>
            <td><strong>${m.waiting}</strong></td>
            <td>${m.response}</td>
        </tr>`
        )
        .join("");
}

function renderComparison(data) {
    document.getElementById("schedCompareCard").style.display = "block";
    document.getElementById("schedCompareRec").textContent =
        `Lowest Avg Waiting: ${data.recommendation.lowest_avg_waiting.toUpperCase()} · Lowest Avg Turnaround: ${data.recommendation.lowest_avg_turnaround.toUpperCase()}`;

    const rows = data.comparisons;
    document.getElementById("schedCompareBody").innerHTML = rows
        .map(
            (r) => `
        <tr>
            <td><strong>${escapeHtml(r.label)}</strong></td>
            <td>${r.summary.avg_waiting_time}</td>
            <td>${r.summary.avg_turnaround_time}</td>
            <td>${r.summary.avg_response_time}</td>
            <td>${r.summary.cpu_utilization}%</td>
            <td>${r.summary.throughput}</td>
        </tr>`
        )
        .join("");

    if (compareChartInstance) compareChartInstance.destroy();
    compareChartInstance = new Chart(document.getElementById("schedCompareChart"), {
        type: "bar",
        data: {
            labels: rows.map((r) => r.algorithm.toUpperCase()),
            datasets: [
                {
                    label: "Avg Waiting Time",
                    data: rows.map((r) => r.summary.avg_waiting_time),
                    backgroundColor: "#0F8B83",
                    borderRadius: 6,
                },
                {
                    label: "Avg Turnaround Time",
                    data: rows.map((r) => r.summary.avg_turnaround_time),
                    backgroundColor: "#F07869",
                    borderRadius: 6,
                },
                {
                    label: "Avg Response Time",
                    data: rows.map((r) => r.summary.avg_response_time),
                    backgroundColor: "#E9A23B",
                    borderRadius: 6,
                },
            ],
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            scales: { y: { beginAtZero: true } },
        },
    });
}

async function runSingleSimulation() {
    const errBox = document.getElementById("schedError");
    errBox.style.display = "none";
    try {
        const processes = collectWorkload();
        const algorithm = document.getElementById("schedAlgorithm").value;
        const quantum = Number(document.getElementById("schedQuantum").value);
        const res = await apiFetch("/api/scheduling/run", {
            method: "POST",
            body: JSON.stringify({ algorithm, processes, quantum }),
        });
        const data = await res.json();
        if (!res.ok) throw new Error(data.error || "Simulation failed.");
        renderSingleResult(data);
    } catch (err) {
        errBox.textContent = err.message;
        errBox.style.display = "block";
    }
}

async function runComparison() {
    const errBox = document.getElementById("schedError");
    errBox.style.display = "none";
    try {
        const processes = collectWorkload();
        const quantum = Number(document.getElementById("schedQuantum").value);
        const res = await apiFetch("/api/scheduling/compare", {
            method: "POST",
            body: JSON.stringify({ processes, quantum }),
        });
        const data = await res.json();
        if (!res.ok) throw new Error(data.error || "Comparison failed.");
        renderComparison(data);
        const selected = document.getElementById("schedAlgorithm").value;
        const match = data.comparisons.find((c) => c.algorithm === selected) || data.comparisons[0];
        if (match) renderSingleResult(match);
    } catch (err) {
        errBox.textContent = err.message;
        errBox.style.display = "block";
    }
}

(async () => {
    await initAppShell("scheduling");
    renderInputRows(DEFAULT_WORKLOAD);

    document.getElementById("schedAddBtn").addEventListener("click", () => {
        const current = collectWorkload();
        current.push({ pid: `P${current.length + 1}`, arrival: 0, burst: 4, priority: 2 });
        renderInputRows(current);
    });
    document.getElementById("schedResetBtn").addEventListener("click", () => {
        renderInputRows(DEFAULT_WORKLOAD);
        runSingleSimulation();
    });
    document.getElementById("schedRunBtn").addEventListener("click", runSingleSimulation);
    document.getElementById("schedCompareBtn").addEventListener("click", runComparison);

    await runSingleSimulation();
})();
