/* Process Manager Controller */

let sortField = "cpu";
let sortOrder = "desc";
let pendingKillPid = null;

function closeProcModal() {
    document.getElementById("procDetailModal").classList.remove("open");
}

function closeKillModal() {
    pendingKillPid = null;
    document.getElementById("procKillModal").classList.remove("open");
}

window.closeProcModal = closeProcModal;
window.closeKillModal = closeKillModal;

async function openProcessDetail(pid) {
    const modal = document.getElementById("procDetailModal");
    const body = document.getElementById("procModalBody");
    document.getElementById("procModalTitle").textContent = `Process Details · PID ${pid}`;
    body.innerHTML = '<div class="empty-state">Fetching process diagnostics...</div>';
    modal.classList.add("open");

    try {
        const res = await apiFetch(`/api/processes/${pid}`);
        const d = await res.json();
        if (!res.ok) throw new Error(d.error || "Unable to fetch process details.");

        body.innerHTML = `
            <div class="kv-list">
                <div class="kv-row"><span>PID / Parent PID</span><strong class="mono">${d.pid} / ${d.ppid}</strong></div>
                <div class="kv-row"><span>Name</span><strong>${escapeHtml(d.name)}</strong></div>
                <div class="kv-row"><span>User</span><strong>${escapeHtml(d.username)}</strong></div>
                <div class="kv-row"><span>Status</span><strong>${escapeHtml(d.status)}</strong></div>
                <div class="kv-row"><span>CPU / Memory</span><strong>${d.cpu_percent}% CPU · ${d.memory_percent}% RAM</strong></div>
                <div class="kv-row"><span>RSS / VMS Memory</span><strong>${d.memory_rss_mb} MB / ${d.memory_vms_mb} MB</strong></div>
                <div class="kv-row"><span>Threads / Open Files</span><strong>${d.num_threads} / ${d.open_files_count ?? "Restricted"}</strong></div>
                <div class="kv-row"><span>Executable</span><strong class="mono" style="font-size:11.5px;">${escapeHtml(d.exe)}</strong></div>
                <div class="kv-row"><span>Command Line</span><strong class="mono" style="font-size:11.5px;">${escapeHtml(d.cmdline)}</strong></div>
                <div class="kv-row"><span>Termination Policy</span><strong>${d.can_terminate ? "Permitted (subject to OS ownership)" : escapeHtml(d.protected_reason)}</strong></div>
            </div>
        `;
    } catch (err) {
        body.innerHTML = `<div class="alert-banner error">${escapeHtml(err.message)}</div>`;
    }
}

function promptTerminate(pid, name) {
    pendingKillPid = pid;
    document.getElementById("killPromptText").textContent =
        `Are you sure you want to send SIGTERM to "${name}" (PID ${pid})? Unsaved state inside that process may be lost.`;
    document.getElementById("procKillModal").classList.add("open");
}

window.openProcessDetail = openProcessDetail;
window.promptTerminate = promptTerminate;

async function loadProcesses() {
    const search = document.getElementById("procSearch").value.trim();
    const status = document.getElementById("procStatusFilter").value;
    const errBox = document.getElementById("procError");

    try {
        const qs = new URLSearchParams({
            search,
            status,
            sort: sortField,
            order: sortOrder,
            limit: "150",
        });
        const res = await apiFetch(`/api/processes?${qs.toString()}`);
        if (!res.ok) throw new Error("Failed to load process table.");
        const data = await res.json();
        errBox.style.display = "none";

        const s = data.summary || {};
        document.getElementById("procTotalCount").textContent = String(s.total ?? 0);
        document.getElementById("procRunningCount").textContent = String(s.running ?? 0);
        document.getElementById("procSleepingCount").textContent = String((s.sleeping ?? 0) + (s.idle ?? 0));
        document.getElementById("procOtherCount").textContent = String((s.zombie ?? 0) + (s.stopped ?? 0));
        document.getElementById("procShownLabel").textContent = `${data.processes.length} of ${data.filtered_count} shown`;

        document.getElementById("top5CpuBody").innerHTML = (data.top_cpu || [])
            .map((p) => `<tr><td class="mono">${p.pid}</td><td><strong>${escapeHtml(p.name)}</strong></td><td>${escapeHtml(p.username)}</td><td>${p.cpu_percent.toFixed(1)}%</td></tr>`)
            .join("");
        document.getElementById("top5MemBody").innerHTML = (data.top_memory || [])
            .map((p) => `<tr><td class="mono">${p.pid}</td><td><strong>${escapeHtml(p.name)}</strong></td><td>${escapeHtml(p.username)}</td><td>${p.memory_percent.toFixed(2)}%</td></tr>`)
            .join("");

        const tbody = document.getElementById("procTableBody");
        if (!data.processes.length) {
            tbody.innerHTML = '<tr><td colspan="8" class="empty-state">No processes match your filter.</td></tr>';
            return;
        }
        tbody.innerHTML = data.processes
            .map((p) => {
                const startStr = p.start_time ? new Date(p.start_time).toLocaleString() : "--";
                const termBtn = p.protected
                    ? `<button class="btn btn-secondary btn-sm" disabled title="${escapeHtml(p.protected_reason)}">Protected</button>`
                    : `<button class="btn btn-danger btn-sm" onclick="promptTerminate(${p.pid}, '${escapeHtml(p.name).replace(/'/g, "\\'")}')">Terminate</button>`;
                return `
                <tr>
                    <td class="mono">${p.pid}</td>
                    <td><strong>${escapeHtml(p.name)}</strong></td>
                    <td>${escapeHtml(p.username)}</td>
                    <td>${p.cpu_percent.toFixed(1)}%</td>
                    <td>${p.memory_percent.toFixed(2)}%</td>
                    <td><span class="badge ${p.status === "running" ? "badge-success" : "badge-neutral"}">${escapeHtml(p.status)}</span></td>
                    <td style="font-size:11.5px;">${escapeHtml(startStr)}</td>
                    <td style="display:flex;gap:6px;">
                        <button class="btn btn-secondary btn-sm" onclick="openProcessDetail(${p.pid})">Details</button>
                        ${termBtn}
                    </td>
                </tr>`;
            })
            .join("");
    } catch (err) {
        errBox.textContent = err.message;
        errBox.style.display = "block";
    }
}

(async () => {
    await initAppShell("processes");
    document.getElementById("procRefreshBtn").addEventListener("click", loadProcesses);
    document.getElementById("procSearch").addEventListener("input", loadProcesses);
    document.getElementById("procStatusFilter").addEventListener("change", loadProcesses);

    document.querySelectorAll("th.sortable").forEach((th) => {
        th.addEventListener("click", () => {
            const field = th.dataset.sort;
            if (sortField === field) sortOrder = sortOrder === "desc" ? "asc" : "desc";
            else {
                sortField = field;
                sortOrder = field === "name" || field === "pid" ? "asc" : "desc";
            }
            loadProcesses();
        });
    });

    document.getElementById("confirmKillBtn").addEventListener("click", async () => {
        if (!pendingKillPid) return;
        const pid = pendingKillPid;
        const btn = document.getElementById("confirmKillBtn");
        btn.disabled = true;
        try {
            const res = await apiFetch(`/api/processes/${pid}/terminate`, {
                method: "POST",
                body: JSON.stringify({ confirmed: true, force: false }),
            });
            const data = await res.json();
            if (!res.ok) throw new Error(data.error || "Termination failed.");
            showToast(data.message, "success");
            closeKillModal();
            await loadProcesses();
        } catch (err) {
            showToast(err.message, "error");
            closeKillModal();
        } finally {
            btn.disabled = false;
        }
    });

    await loadProcesses();
})();
