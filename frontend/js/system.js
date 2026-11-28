/* System Information Controller */

async function loadSystemInfo() {
    const errBox = document.getElementById("sysError");
    try {
        const res = await apiFetch("/api/system/info");
        if (!res.ok) throw new Error("Failed to load system information.");
        const d = await res.json();
        errBox.style.display = "none";

        document.getElementById("sysDistroHero").textContent = d.distribution;
        document.getElementById("sysHostHero").textContent = `Host: ${d.hostname}${d.is_wsl2 ? " (WSL2)" : ""}`;
        document.getElementById("sysKernelHero").textContent = d.kernel_version;
        document.getElementById("sysArchHero").textContent = `${d.os} · ${d.architecture}`;
        document.getElementById("sysCoreHero").textContent = `${d.logical_cores} Logical / ${d.physical_cores || "--"} Physical`;
        document.getElementById("sysCpuHero").textContent = d.processor;
        document.getElementById("sysRamHero").textContent = `${d.total_ram_gb} GB RAM`;
        document.getElementById("sysUptimeHero").textContent = `Uptime: ${d.uptime_formatted}`;

        document.getElementById("sysOsList").innerHTML = `
            <div class="kv-row"><span>Operating System</span><strong>${escapeHtml(d.os)}</strong></div>
            <div class="kv-row"><span>Linux Distribution</span><strong>${escapeHtml(d.distribution)}</strong></div>
            <div class="kv-row"><span>Kernel Version</span><strong class="mono">${escapeHtml(d.kernel_version)}</strong></div>
            <div class="kv-row"><span>Hostname</span><strong class="mono">${escapeHtml(d.hostname)}</strong></div>
            <div class="kv-row"><span>Architecture</span><strong>${escapeHtml(d.architecture)}</strong></div>
            <div class="kv-row"><span>Platform String</span><strong class="mono" style="font-size:11.5px;">${escapeHtml(d.platform)}</strong></div>
        `;

        document.getElementById("sysHwList").innerHTML = `
            <div class="kv-row"><span>Processor Model</span><strong>${escapeHtml(d.processor)}</strong></div>
            <div class="kv-row"><span>CPU Core Count</span><strong>${d.physical_cores || "--"} physical / ${d.logical_cores} logical</strong></div>
            <div class="kv-row"><span>CPU Clock Frequency</span><strong>${d.cpu_freq_mhz ? `${d.cpu_freq_mhz} MHz` : "Unavailable in WSL2"}</strong></div>
            <div class="kv-row"><span>Total Physical RAM</span><strong>${d.total_ram_gb} GB</strong></div>
            <div class="kv-row"><span>System Boot Time</span><strong>${new Date(d.boot_time).toLocaleString()}</strong></div>
            <div class="kv-row"><span>Current Uptime</span><strong>${escapeHtml(d.uptime_formatted)}</strong></div>
        `;

        document.getElementById("sysDisksBody").innerHTML = (d.disks || [])
            .map(
                (disk) => `
            <tr>
                <td class="mono">${escapeHtml(disk.mountpoint)}</td>
                <td class="mono">${escapeHtml(disk.device)}</td>
                <td>${escapeHtml(disk.fstype)}</td>
                <td>${disk.total_gb} GB</td>
                <td>${disk.used_gb} GB (${disk.usage_percent}%)</td>
                <td>${disk.free_gb} GB</td>
            </tr>`
            )
            .join("");

        document.getElementById("sysNicsBody").innerHTML = (d.network_interfaces || [])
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
            .join("");
    } catch (err) {
        errBox.textContent = err.message;
        errBox.style.display = "block";
    }
}

(async () => {
    await initAppShell("system");
    document.getElementById("sysRefreshBtn").addEventListener("click", loadSystemInfo);
    await loadSystemInfo();
})();
