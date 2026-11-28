/* Deadlock Analyzer (Banker's Algorithm & RAG) Controller */

const SAFE_PRESET = {
    available: [3, 3, 2],
    allocation: [
        [0, 1, 0],
        [2, 0, 0],
        [3, 0, 2],
        [2, 1, 1],
        [0, 0, 2],
    ],
    maximum: [
        [7, 5, 3],
        [3, 2, 2],
        [9, 0, 2],
        [2, 2, 2],
        [4, 3, 3],
    ],
};

const UNSAFE_PRESET = {
    available: [0, 0, 0],
    allocation: [
        [0, 1, 0],
        [2, 0, 0],
        [3, 0, 3],
        [2, 1, 1],
    ],
    maximum: [
        [7, 5, 3],
        [3, 2, 2],
        [9, 0, 3],
        [2, 2, 2],
    ],
};

function buildDeadlockGrids(n, m, preset = null) {
    document.getElementById("dlNumProc").value = n;
    document.getElementById("dlNumRes").value = m;

    const availWrap = document.getElementById("dlAvailInputs");
    availWrap.innerHTML = Array.from({ length: m }, (_, j) => {
        const val = preset ? preset.available[j] : 2;
        return `<input class="matrix-input dl-avail" type="number" min="0" value="${val}" title="R${j}">`;
    }).join("");

    const reqWrap = document.getElementById("dlReqInputs");
    reqWrap.innerHTML = Array.from({ length: m }, (_, j) => `<input class="matrix-input dl-req" type="number" min="0" value="${j === 0 ? 1 : 0}" title="Req R${j}">`).join("");

    const procSelect = document.getElementById("dlReqProc");
    procSelect.innerHTML = Array.from({ length: n }, (_, i) => `<option value="${i}">P${i}</option>`).join("");

    const headerCells = Array.from({ length: m }, (_, j) => `<th>R${j}</th>`).join("");
    const renderMatrix = (tableId, cls, sourceMat) => {
        const rows = Array.from({ length: n }, (_, i) => {
            const cells = Array.from({ length: m }, (_, j) => {
                const v = sourceMat ? sourceMat[i][j] : cls === "dl-max" ? 3 : 0;
                return `<td><input class="matrix-input ${cls}" data-r="${i}" data-c="${j}" type="number" min="0" value="${v}"></td>`;
            }).join("");
            return `<tr><td class="mono"><strong>P${i}</strong></td>${cells}</tr>`;
        }).join("");
        document.getElementById(tableId).innerHTML = `<thead><tr><th>Proc</th>${headerCells}</tr></thead><tbody>${rows}</tbody>`;
    };

    renderMatrix("dlAllocTable", "dl-alloc", preset?.allocation);
    renderMatrix("dlMaxTable", "dl-max", preset?.maximum);
    document.getElementById("dlNeedTable").innerHTML = `<thead><tr><th>Proc</th>${headerCells}</tr></thead><tbody></tbody>`;
}

function readDeadlockInputs() {
    const n = Number(document.getElementById("dlNumProc").value);
    const m = Number(document.getElementById("dlNumRes").value);
    const available = Array.from(document.querySelectorAll(".dl-avail")).map((el) => Number(el.value));
    const allocation = Array.from({ length: n }, () => Array(m).fill(0));
    const maximum = Array.from({ length: n }, () => Array(m).fill(0));

    document.querySelectorAll(".dl-alloc").forEach((el) => {
        allocation[Number(el.dataset.r)][Number(el.dataset.c)] = Number(el.value);
    });
    document.querySelectorAll(".dl-max").forEach((el) => {
        maximum[Number(el.dataset.r)][Number(el.dataset.c)] = Number(el.value);
    });
    return { available, allocation, maximum };
}

function renderNeedTable(need) {
    const m = need[0]?.length || 0;
    const headerCells = Array.from({ length: m }, (_, j) => `<th>R${j}</th>`).join("");
    const rows = need
        .map((row, i) => `<tr><td class="mono"><strong>P${i}</strong></td>${row.map((v) => `<td class="mono">${v}</td>`).join("")}</tr>`)
        .join("");
    document.getElementById("dlNeedTable").innerHTML = `<thead><tr><th>Proc</th>${headerCells}</tr></thead><tbody>${rows}</tbody>`;
}

function renderRagSvg(rag) {
    const procs = rag.nodes.filter((n) => n.type === "process");
    const ress = rag.nodes.filter((n) => n.type === "resource");
    const width = 540;
    const height = Math.max(220, Math.max(procs.length, ress.length) * 54 + 36);
    const pos = {};

    procs.forEach((p, idx) => {
        pos[p.id] = { x: 110, y: 40 + idx * 50 };
    });
    ress.forEach((r, idx) => {
        pos[r.id] = { x: 420, y: 50 + idx * 65 };
    });

    const edgesSvg = rag.edges
        .map((e) => {
            const from = pos[e.from];
            const to = pos[e.to];
            if (!from || !to) return "";
            const isAssign = e.kind === "assignment";
            const stroke = isAssign ? "#0F8B83" : "#F07869";
            const dash = isAssign ? "" : 'stroke-dasharray="5,4"';
            const mx = (from.x + to.x) / 2;
            const my = (from.y + to.y) / 2 + (isAssign ? -8 : 10);
            return `
                <line x1="${from.x}" y1="${from.y}" x2="${to.x}" y2="${to.y}" stroke="${stroke}" stroke-width="1.8" ${dash} marker-end="url(#${isAssign ? "arrowTeal" : "arrowCoral"})"/>
                <text x="${mx}" y="${my}" font-size="10" fill="${stroke}" font-weight="700">${e.weight}</text>
            `;
        })
        .join("");

    const procSvg = procs
        .map((p) => {
            const pt = pos[p.id];
            return `<g><circle cx="${pt.x}" cy="${pt.y}" r="18" fill="#FFFFFF" stroke="#0F8B83" stroke-width="2"/><text x="${pt.x}" y="${pt.y + 4}" text-anchor="middle" font-size="12" font-weight="700" fill="#202D36">${p.label}</text></g>`;
        })
        .join("");

    const resSvg = ress
        .map((r) => {
            const pt = pos[r.id];
            return `<g><rect x="${pt.x - 22}" y="${pt.y - 18}" width="44" height="36" rx="6" fill="#E7F5F4" stroke="#12645F" stroke-width="2"/><text x="${pt.x}" y="${pt.y + 4}" text-anchor="middle" font-size="12" font-weight="700" fill="#12645F">${r.label} (${r.available})</text></g>`;
        })
        .join("");

    document.getElementById("dlRagWrap").innerHTML = `
        <svg viewBox="0 0 ${width} ${height}" width="100%" height="${height}" xmlns="http://www.w3.org/2000/svg">
            <defs>
                <marker id="arrowTeal" markerWidth="8" markerHeight="8" refX="16" refY="3" orient="auto"><path d="M0,0 L0,6 L7,3 z" fill="#0F8B83"/></marker>
                <marker id="arrowCoral" markerWidth="8" markerHeight="8" refX="16" refY="3" orient="auto"><path d="M0,0 L0,6 L7,3 z" fill="#F07869"/></marker>
            </defs>
            ${edgesSvg}
            ${procSvg}
            ${resSvg}
        </svg>
        <div style="font-size:11.5px;color:var(--text-secondary);margin-top:6px;">
            Solid Teal (R → P): Assigned Resources · Dashed Coral (P → R): Remaining Need
        </div>
    `;
}

async function runSafety() {
    const errBox = document.getElementById("dlError");
    errBox.style.display = "none";
    try {
        const payload = readDeadlockInputs();
        const res = await apiFetch("/api/deadlock/safety", {
            method: "POST",
            body: JSON.stringify(payload),
        });
        const data = await res.json();
        if (!res.ok) throw new Error(data.error || "Safety evaluation failed.");

        renderNeedTable(data.need);
        renderRagSvg(data.rag);

        const badge = document.getElementById("dlStateBadge");
        badge.textContent = data.is_safe ? "SAFE STATE" : "UNSAFE STATE";
        badge.className = `badge ${data.is_safe ? "badge-success" : "badge-danger"}`;

        const sumBox = document.getElementById("dlSafetySummary");
        sumBox.className = `alert-banner ${data.is_safe ? "success" : "error"}`;
        sumBox.textContent = data.summary;

        const stepsBody = document.getElementById("dlStepsBody");
        stepsBody.innerHTML = data.steps.length
            ? data.steps
                  .map(
                      (s) => `
                <tr>
                    <td>${s.step}</td>
                    <td class="mono"><strong>${escapeHtml(s.process)}</strong></td>
                    <td class="mono">[${s.work_before.join(", ")}]</td>
                    <td class="mono">[${s.need.join(", ")}]</td>
                    <td class="mono">[${s.work_after.join(", ")}]</td>
                </tr>`
                  )
                  .join("")
            : '<tr><td colspan="5" class="empty-state">No process could satisfy Need ≤ Work.</td></tr>';
    } catch (err) {
        errBox.textContent = err.message;
        errBox.style.display = "block";
    }
}

async function runRequest() {
    const errBox = document.getElementById("dlError");
    const reqResBox = document.getElementById("dlRequestResult");
    errBox.style.display = "none";
    try {
        const { available, allocation, maximum } = readDeadlockInputs();
        const process_index = Number(document.getElementById("dlReqProc").value);
        const request = Array.from(document.querySelectorAll(".dl-req")).map((el) => Number(el.value));

        const res = await apiFetch("/api/deadlock/request", {
            method: "POST",
            body: JSON.stringify({ process_index, request, available, allocation, maximum }),
        });
        const data = await res.json();
        if (!res.ok) throw new Error(data.error || "Request simulation failed.");

        reqResBox.style.display = "block";
        reqResBox.className = `alert-banner ${data.granted ? "success" : "warning"}`;
        reqResBox.textContent = data.reason;
    } catch (err) {
        errBox.textContent = err.message;
        errBox.style.display = "block";
    }
}

(async () => {
    await initAppShell("deadlock");
    buildDeadlockGrids(5, 3, SAFE_PRESET);

    document.getElementById("dlResizeBtn").addEventListener("click", () => {
        const n = Math.max(2, Math.min(8, Number(document.getElementById("dlNumProc").value)));
        const m = Math.max(1, Math.min(6, Number(document.getElementById("dlNumRes").value)));
        buildDeadlockGrids(n, m, null);
    });
    document.getElementById("dlLoadSafeBtn").addEventListener("click", () => {
        buildDeadlockGrids(5, 3, SAFE_PRESET);
        runSafety();
    });
    document.getElementById("dlLoadUnsafeBtn").addEventListener("click", () => {
        buildDeadlockGrids(4, 3, UNSAFE_PRESET);
        runSafety();
    });
    document.getElementById("dlSafetyBtn").addEventListener("click", runSafety);
    document.getElementById("dlRequestBtn").addEventListener("click", runRequest);

    await runSafety();
})();
