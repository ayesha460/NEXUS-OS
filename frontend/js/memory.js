/* Memory Management Lab Controller */

let repStepsData = [];
let repAnimIndex = -1;
let repAnimTimer = null;
let repChart = null;
let allocChart = null;

function parseNumberList(raw) {
    return raw
        .replace(/,/g, " ")
        .split(/\s+/)
        .map((s) => s.trim())
        .filter(Boolean)
        .map(Number);
}

/* ---------- TAB A: PAGING ---------- */
async function runPaging() {
    const errBox = document.getElementById("pagingError");
    errBox.style.display = "none";
    try {
        const logical_address = document.getElementById("pgLogicalAddr").value.trim();
        const page_size = Number(document.getElementById("pgSize").value);
        const num_frames = Number(document.getElementById("pgFrames").value);
        const res = await apiFetch("/api/memory/paging", {
            method: "POST",
            body: JSON.stringify({ logical_address, page_size, num_frames }),
        });
        const data = await res.json();
        if (!res.ok) throw new Error(data.error || "Paging calculation failed.");

        document.getElementById("pagingResultBox").innerHTML = `
            <div class="kv-list">
                <div class="kv-row"><span>Logical Address</span><strong class="mono">${data.logical_address} (${data.logical_hex})</strong></div>
                <div class="kv-row"><span>Page Number (p)</span><strong class="mono">${escapeHtml(data.formula.page_number)}</strong></div>
                <div class="kv-row"><span>Page Offset (d)</span><strong class="mono">${escapeHtml(data.formula.offset)}</strong></div>
                <div class="kv-row"><span>Mapped Frame (f)</span><strong class="mono">${data.frame_number ?? "Unmapped (Page Fault)"}</strong></div>
                <div class="kv-row"><span>Physical Address</span><strong class="mono">${data.physical_address !== null ? `${data.physical_address} (${data.physical_hex})` : "N/A — Page Fault"}</strong></div>
            </div>
            <div class="alert-banner ${data.page_fault ? "warning" : "success"}" style="margin-top:12px;margin-bottom:0;">
                ${escapeHtml(data.formula.physical_address)}
            </div>
        `;

        document.getElementById("pageTableBody").innerHTML = data.page_table
            .map(
                (row) => `
            <tr style="${row.active ? "background:var(--teal-soft);font-weight:700;" : ""}">
                <td class="mono">Page ${row.page}</td>
                <td class="mono">${row.frame !== null ? `Frame ${row.frame}` : "—"}</td>
                <td><span class="badge ${row.valid ? "badge-success" : "badge-danger"}">${row.valid ? "1 (Valid)" : "0 (Invalid)"}</span></td>
                <td>${row.active ? '<span class="badge badge-teal">Active Lookup</span>' : row.valid ? "In RAM" : "Swapped / Unmapped"}</td>
            </tr>`
            )
            .join("");
    } catch (err) {
        errBox.textContent = err.message;
        errBox.style.display = "block";
    }
}

/* ---------- TAB B: PAGE REPLACEMENT ---------- */
function renderReplacementTimeline(activeIdx) {
    const cols = document.querySelectorAll("#repTimeline .frame-col");
    cols.forEach((col, i) => {
        col.classList.toggle("active-step", i === activeIdx);
    });
    document.getElementById("repStepCounter").textContent =
        `Step ${Math.max(0, activeIdx + 1)} / ${repStepsData.length}`;
}

function stopRepAnimation() {
    if (repAnimTimer) {
        clearInterval(repAnimTimer);
        repAnimTimer = null;
    }
    document.getElementById("repPlayBtn").textContent = "▶ Animate Steps";
}

async function runReplacement() {
    stopRepAnimation();
    const errBox = document.getElementById("repError");
    errBox.style.display = "none";
    try {
        const reference_string = parseNumberList(document.getElementById("repRefString").value);
        const frames = Number(document.getElementById("repFrames").value);
        const algorithm = document.getElementById("repAlgo").value;

        const res = await apiFetch("/api/memory/replacement", {
            method: "POST",
            body: JSON.stringify({ algorithm, reference_string, frames, compare: true }),
        });
        const data = await res.json();
        if (!res.ok) throw new Error(data.error || "Page replacement failed.");

        const p = data.primary;
        repStepsData = p.steps;
        repAnimIndex = repStepsData.length - 1;

        document.getElementById("repMetricsRow").innerHTML = `
            <article class="card"><div class="kpi-label">Page Faults (${p.algorithm})</div><div class="kpi-value" style="color:var(--coral);">${p.page_faults}</div></article>
            <article class="card"><div class="kpi-label">Page Hits</div><div class="kpi-value" style="color:var(--success);">${p.page_hits}</div></article>
            <article class="card"><div class="kpi-label">Hit Ratio</div><div class="kpi-value">${p.hit_percent}%</div></article>
            <article class="card"><div class="kpi-label">Fault Ratio</div><div class="kpi-value">${p.fault_percent}%</div></article>
        `;

        document.getElementById("repTimeline").innerHTML = p.steps
            .map((st, idx) => {
                const slots = st.frames
                    .map((f) => `<div class="frame-slot ${f !== null ? "filled" : ""}">${f !== null ? f : "·"}</div>`)
                    .join("");
                const badgeCls = st.status === "HIT" ? "badge-success" : "badge-coral";
                return `
                <div class="frame-col ${idx === repAnimIndex ? "active-step" : ""}">
                    <div class="frame-col-ref">${st.page}</div>
                    ${slots}
                    <div style="margin-top:6px;"><span class="badge ${badgeCls}">${st.status}</span></div>
                    ${st.evicted !== null ? `<div style="font-size:10.5px;color:var(--text-secondary);margin-top:3px;">Evict ${st.evicted}</div>` : ""}
                </div>`;
            })
            .join("");

        renderReplacementTimeline(repAnimIndex);

        const comps = data.comparisons || [];
        document.getElementById("repCompareBody").innerHTML = comps
            .map(
                (c) => `
            <tr>
                <td><strong>${c.algorithm}</strong></td>
                <td>${c.page_faults}</td>
                <td>${c.page_hits}</td>
                <td>${c.hit_percent}%</td>
                <td>${c.fault_percent}%</td>
            </tr>`
            )
            .join("");

        if (repChart) repChart.destroy();
        repChart = new Chart(document.getElementById("repCompareChart"), {
            type: "bar",
            data: {
                labels: comps.map((c) => c.algorithm),
                datasets: [
                    { label: "Page Faults", data: comps.map((c) => c.page_faults), backgroundColor: "#F07869", borderRadius: 6 },
                    { label: "Page Hits", data: comps.map((c) => c.page_hits), backgroundColor: "#0F8B83", borderRadius: 6 },
                ],
            },
            options: { responsive: true, maintainAspectRatio: false, scales: { y: { beginAtZero: true } } },
        });
    } catch (err) {
        errBox.textContent = err.message;
        errBox.style.display = "block";
    }
}

/* ---------- TAB C: ALLOCATION ---------- */
async function runAllocation() {
    const errBox = document.getElementById("allocError");
    errBox.style.display = "none";
    try {
        const blocks = parseNumberList(document.getElementById("allocBlocks").value);
        const processes = parseNumberList(document.getElementById("allocProcesses").value);
        const strategy = document.getElementById("allocStrategy").value;

        const res = await apiFetch("/api/memory/allocation", {
            method: "POST",
            body: JSON.stringify({ strategy, blocks, processes, compare: true }),
        });
        const data = await res.json();
        if (!res.ok) throw new Error(data.error || "Allocation simulation failed.");

        const p = data.primary;
        document.getElementById("allocFragBanner").innerHTML = `
            <strong>${escapeHtml(p.label)}:</strong> Memory Utilization <strong>${p.utilization_percent}%</strong> ·
            Internal Fragmentation: <strong>${p.total_internal_fragmentation} KB</strong> ·
            External Fragmentation: <strong>${p.total_external_fragmentation} KB</strong><br>
            <span style="font-size:12.5px;">${escapeHtml(p.external_fragmentation_explanation)}</span>
        `;

        document.getElementById("allocResultBody").innerHTML = p.allocations
            .map(
                (a) => `
            <tr>
                <td><strong>${escapeHtml(a.process)}</strong></td>
                <td>${a.process_size} KB</td>
                <td>${a.allocated ? `<span class="badge badge-success">Block #${a.block_index}</span>` : '<span class="badge badge-danger">Unallocated</span>'}</td>
                <td>${a.block_size ? `${a.block_size} KB` : "—"}</td>
                <td>${a.allocated ? `${a.internal_fragmentation} KB` : "—"}</td>
            </tr>`
            )
            .join("");

        const comps = data.comparisons || [];
        if (allocChart) allocChart.destroy();
        allocChart = new Chart(document.getElementById("allocCompareChart"), {
            type: "bar",
            data: {
                labels: comps.map((c) => c.label),
                datasets: [
                    { label: "Utilization %", data: comps.map((c) => c.utilization_percent), backgroundColor: "#0F8B83", borderRadius: 6 },
                    { label: "Internal Frag (KB)", data: comps.map((c) => c.total_internal_fragmentation), backgroundColor: "#E9A23B", borderRadius: 6 },
                    { label: "External Frag (KB)", data: comps.map((c) => c.total_external_fragmentation), backgroundColor: "#F07869", borderRadius: 6 },
                ],
            },
            options: { responsive: true, maintainAspectRatio: false, scales: { y: { beginAtZero: true } } },
        });
    } catch (err) {
        errBox.textContent = err.message;
        errBox.style.display = "block";
    }
}

(async () => {
    await initAppShell("memory");

    document.querySelectorAll(".tab-btn").forEach((btn) => {
        btn.addEventListener("click", () => {
            document.querySelectorAll(".tab-btn").forEach((b) => b.classList.remove("active"));
            document.querySelectorAll(".tab-panel").forEach((p) => p.classList.remove("active"));
            btn.classList.add("active");
            document.getElementById(btn.dataset.tab).classList.add("active");
        });
    });

    document.getElementById("pgRunBtn").addEventListener("click", runPaging);
    document.getElementById("repRunBtn").addEventListener("click", runReplacement);
    document.getElementById("allocRunBtn").addEventListener("click", runAllocation);

    document.getElementById("repStepBtn").addEventListener("click", () => {
        if (!repStepsData.length) return;
        stopRepAnimation();
        repAnimIndex = (repAnimIndex + 1) % repStepsData.length;
        renderReplacementTimeline(repAnimIndex);
    });

    document.getElementById("repPlayBtn").addEventListener("click", () => {
        if (!repStepsData.length) return;
        if (repAnimTimer) {
            stopRepAnimation();
            return;
        }
        repAnimIndex = 0;
        renderReplacementTimeline(0);
        document.getElementById("repPlayBtn").textContent = "⏸ Pause";
        repAnimTimer = setInterval(() => {
            repAnimIndex++;
            if (repAnimIndex >= repStepsData.length) {
                stopRepAnimation();
                return;
            }
            renderReplacementTimeline(repAnimIndex);
        }, 700);
    });

    await Promise.all([runPaging(), runReplacement(), runAllocation()]);
})();
