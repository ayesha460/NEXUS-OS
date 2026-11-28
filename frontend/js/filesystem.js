/* Sandboxed File System Explorer Controller */

let currentPath = "";
let createType = "file";
let targetItemPath = "";

function closeFsModals() {
    ["fsCreateModal", "fsRenameModal", "fsDeleteModal", "fsPreviewModal"].forEach((id) => {
        document.getElementById(id).classList.remove("open");
    });
}
window.closeFsModals = closeFsModals;

function renderBreadcrumbs() {
    const parts = currentPath ? currentPath.split("/").filter(Boolean) : [];
    let html = `<a href="#" onclick="navigateTo('');return false;" style="text-decoration:underline;">sandbox:</a>/`;
    let acc = "";
    parts.forEach((part, idx) => {
        acc = acc ? `${acc}/${part}` : part;
        const p = acc;
        html += `<a href="#" onclick="navigateTo('${escapeHtml(p)}');return false;" style="text-decoration:underline;">${escapeHtml(part)}</a>${idx < parts.length - 1 ? "/" : ""}`;
    });
    document.getElementById("fsPathBreadcrumbs").innerHTML = html;
}

window.navigateTo = function (relPath) {
    currentPath = relPath;
    loadDirectory();
};

window.previewFile = async function (relPath) {
    try {
        const res = await apiFetch(`/api/files/preview?path=${encodeURIComponent(relPath)}`);
        const data = await res.json();
        if (!res.ok) throw new Error(data.error || "Unable to preview file.");
        document.getElementById("fsPreviewTitle").textContent = data.name;
        document.getElementById("fsPreviewContent").textContent = data.content || "(empty file)";
        document.getElementById("fsPreviewModal").classList.add("open");
    } catch (err) {
        showToast(err.message, "error");
    }
};

window.openRenameModal = function (relPath, currentName) {
    targetItemPath = relPath;
    document.getElementById("fsRenameInput").value = currentName;
    document.getElementById("fsRenameModal").classList.add("open");
};

window.openDeleteModal = function (relPath, name, type) {
    targetItemPath = relPath;
    document.getElementById("fsDeletePrompt").textContent =
        `Are you sure you want to delete ${type} "${name}" inside the sandbox? This action cannot be undone.`;
    document.getElementById("fsDeleteModal").classList.add("open");
};

async function loadDirectory() {
    const search = document.getElementById("fsSearch").value.trim();
    const errBox = document.getElementById("fsError");
    try {
        const qs = new URLSearchParams({ path: currentPath, search });
        const res = await apiFetch(`/api/files?${qs.toString()}`);
        const data = await res.json();
        if (!res.ok) throw new Error(data.error || "Failed to read sandbox directory.");
        errBox.style.display = "none";

        currentPath = data.current_path;
        renderBreadcrumbs();

        const st = data.sandbox_stats;
        document.getElementById("fsTotalBytes").textContent = formatBytes(st.total_bytes);
        document.getElementById("fsTotalFiles").textContent = String(st.total_files);
        document.getElementById("fsTotalFolders").textContent = String(st.total_folders);
        document.getElementById("fsHostFree").textContent = `${st.host_free_gb} GB`;

        const tbody = document.getElementById("fsTableBody");
        if (!data.entries.length) {
            tbody.innerHTML = '<tr><td colspan="6" class="empty-state">This folder is empty.</td></tr>';
            return;
        }

        tbody.innerHTML = data.entries
            .map((e) => {
                const safePath = escapeHtml(e.path).replace(/'/g, "\\'");
                const safeName = escapeHtml(e.name).replace(/'/g, "\\'");
                const icon = e.type === "folder" ? "📁" : "📄";
                const nameLink =
                    e.type === "folder"
                        ? `<a href="#" onclick="navigateTo('${safePath}');return false;" style="color:var(--teal-dark);font-weight:700;">${icon} ${escapeHtml(e.name)}</a>`
                        : `<a href="#" onclick="previewFile('${safePath}');return false;" style="font-weight:600;">${icon} ${escapeHtml(e.name)}</a>`;
                return `
                <tr>
                    <td>${nameLink}</td>
                    <td><span class="badge ${e.type === "folder" ? "badge-teal" : "badge-neutral"}">${escapeHtml(e.type)}</span></td>
                    <td class="mono">${escapeHtml(e.extension || "—")}</td>
                    <td>${e.type === "folder" ? "—" : formatBytes(e.size_bytes)}</td>
                    <td style="font-size:12px;">${new Date(e.modified_at).toLocaleString()}</td>
                    <td style="display:flex;gap:6px;">
                        ${e.type === "file" ? `<button class="btn btn-secondary btn-sm" onclick="previewFile('${safePath}')">View</button>` : ""}
                        <button class="btn btn-secondary btn-sm" onclick="openRenameModal('${safePath}', '${safeName}')">Rename</button>
                        <button class="btn btn-danger btn-sm" onclick="openDeleteModal('${safePath}', '${safeName}', '${e.type}')">Delete</button>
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
    await initAppShell("filesystem");

    document.getElementById("fsRefreshBtn").addEventListener("click", loadDirectory);
    document.getElementById("fsSearch").addEventListener("input", loadDirectory);
    document.getElementById("fsUpBtn").addEventListener("click", () => {
        if (!currentPath) return;
        const parts = currentPath.split("/").filter(Boolean);
        parts.pop();
        currentPath = parts.join("/");
        loadDirectory();
    });

    document.getElementById("fsNewFileBtn").addEventListener("click", () => {
        createType = "file";
        document.getElementById("fsCreateTitle").textContent = "Create New File";
        document.getElementById("fsCreateName").value = "";
        document.getElementById("fsCreateContent").value = "";
        document.getElementById("fsCreateContentWrap").style.display = "flex";
        document.getElementById("fsCreateModal").classList.add("open");
    });

    document.getElementById("fsNewFolderBtn").addEventListener("click", () => {
        createType = "folder";
        document.getElementById("fsCreateTitle").textContent = "Create New Folder";
        document.getElementById("fsCreateName").value = "";
        document.getElementById("fsCreateContentWrap").style.display = "none";
        document.getElementById("fsCreateModal").classList.add("open");
    });

    document.getElementById("fsCreateSubmit").addEventListener("click", async () => {
        const name = document.getElementById("fsCreateName").value.trim();
        const content = document.getElementById("fsCreateContent").value;
        try {
            const res = await apiFetch("/api/files", {
                method: "POST",
                body: JSON.stringify({ path: currentPath, name, type: createType, content }),
            });
            const data = await res.json();
            if (!res.ok) throw new Error(data.error || "Failed to create item.");
            showToast(`Created ${createType} '${data.name}'.`, "success");
            closeFsModals();
            await loadDirectory();
        } catch (err) {
            showToast(err.message, "error");
        }
    });

    document.getElementById("fsRenameSubmit").addEventListener("click", async () => {
        const new_name = document.getElementById("fsRenameInput").value.trim();
        try {
            const res = await apiFetch("/api/files", {
                method: "PATCH",
                body: JSON.stringify({ path: targetItemPath, new_name }),
            });
            const data = await res.json();
            if (!res.ok) throw new Error(data.error || "Rename failed.");
            showToast(`Renamed to '${data.name}'.`, "success");
            closeFsModals();
            await loadDirectory();
        } catch (err) {
            showToast(err.message, "error");
        }
    });

    document.getElementById("fsDeleteConfirmBtn").addEventListener("click", async () => {
        try {
            const res = await apiFetch("/api/files", {
                method: "DELETE",
                body: JSON.stringify({ path: targetItemPath, confirmed: true }),
            });
            const data = await res.json();
            if (!res.ok) throw new Error(data.error || "Deletion failed.");
            showToast(`Deleted '${data.deleted}'.`, "success");
            closeFsModals();
            await loadDirectory();
        } catch (err) {
            showToast(err.message, "error");
        }
    });

    await loadDirectory();
})();
