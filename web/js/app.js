/**
 * IP 画像查询系统 - 前端交互逻辑
 */

class IPQueryApp {
    constructor() {
        // 使用相对路径，支持从局域网任何IP访问
        this.config = {
            baseUrl: '', // 相对路径，自动使用当前页面的域名和端口
            maxBatchSize: 100,
            storageKey: 'ipQueryHistory'
        };

        this.history = this.loadHistory();

        this.initEventListeners();
        this.initPage();
    }

    /**
     * 初始化事件监听器
     */
    initEventListeners() {
        // 单个IP查询
        document.getElementById('querySingleBtn').addEventListener('click', () => {
            this.querySingleIP();
        });

        document.getElementById('singleIpInput').addEventListener('keypress', (e) => {
            if (e.key === 'Enter') {
                this.querySingleIP();
            }
        });

        // 批量IP查询
        document.getElementById('queryBatchBtn').addEventListener('click', () => {
            this.queryBatchIPs();
        });

        // 快捷示例按钮
        document.querySelectorAll('.example-ip').forEach(btn => {
            btn.addEventListener('click', (e) => {
                const ip = e.target.getAttribute('data-ip') || e.target.closest('button').getAttribute('data-ip');
                document.getElementById('singleIpInput').value = ip;
                this.querySingleIP();
            });
        });

        // 导出CSV
        document.getElementById('exportCsvBtn').addEventListener('click', () => {
            this.exportToCSV();
        });

        // 清空结果
        document.getElementById('clearResultsBtn').addEventListener('click', () => {
            this.clearBatchResults();
        });

        // 清空历史
        document.getElementById('clearHistoryBtn').addEventListener('click', () => {
            this.clearHistory();
        });

        // 添加到历史
        document.getElementById('addToHistoryBtn').addEventListener('click', () => {
            this.addToHistory();
        });
    }

    /**
     * 初始化页面
     */
    async initPage() {
        // 检查服务状态
        await this.checkServiceStatus();

        // 显示历史记录
        this.renderHistory();
    }

    /**
     * 检查服务状态
     */
    async checkServiceStatus() {
        try {
            const response = await fetch(`${this.config.baseUrl}/health`);
            const data = await response.json();

            const statusContainer = document.getElementById('serviceStatus');
            statusContainer.innerHTML = `
                <div class="row text-center">
                    <div class="col-6">
                        <div class="text-success">
                            <i class="fas fa-check-circle fa-2x mb-2"></i>
                            <p class="mb-0 small">服务运行中</p>
                            <p class="mb-0 small text-muted">已运行 ${Math.floor(data.uptime_seconds / 3600)} 小时</p>
                        </div>
                    </div>
                    <div class="col-6">
                        <div class="text-primary">
                            <i class="fas fa-database fa-2x mb-2"></i>
                            <p class="mb-0 small">数据库</p>
                            <p class="mb-0 small text-muted">${data.stats.location_ranges.toLocaleString()} 条记录</p>
                        </div>
                    </div>
                </div>
            `;
        } catch (error) {
            const statusContainer = document.getElementById('serviceStatus');
            statusContainer.innerHTML = `
                <div class="text-danger text-center">
                    <i class="fas fa-exclamation-triangle fa-2x mb-2"></i>
                    <p class="mb-0 small">服务连接失败</p>
                    <p class="mb-0 small text-muted">${error.message}</p>
                </div>
            `;
        }
    }

    /**
     * 查询单个IP
     */
    async querySingleIP() {
        const ipInput = document.getElementById('singleIpInput');
        const ip = ipInput.value.trim();

        if (!ip) {
            this.showToast('请输入 IP 地址', 'warning');
            return;
        }

        if (!this.validateIP(ip)) {
            this.showToast('无效的 IP 地址格式', 'warning');
            return;
        }

        this.showLoading(true);

        try {
            const response = await fetch(`${this.config.baseUrl}/api/v1/ip/${ip}`);

            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }

            const data = await response.json();
            this.displaySingleResult(data);

            // 自动添加到历史记录
            this.addToHistory(data);

        } catch (error) {
            this.showToast(`查询失败: ${error.message}`, 'error');
        } finally {
            this.showLoading(false);
        }
    }

    /**
     * 批量查询IP
     */
    async queryBatchIPs() {
        const textArea = document.getElementById('batchIpInput');
        const ips = textArea.value.trim().split('\n')
            .map(ip => ip.trim())
            .filter(ip => ip);

        if (ips.length === 0) {
            this.showToast('请输入至少一个 IP 地址', 'warning');
            return;
        }

        if (ips.length > this.config.maxBatchSize) {
            this.showToast(`批量查询最多支持 ${this.config.maxBatchSize} 个 IP`, 'warning');
            return;
        }

        // 验证所有IP
        const invalidIPs = ips.filter(ip => !this.validateIP(ip));
        if (invalidIPs.length > 0) {
            this.showToast(`发现 ${invalidIPs.length} 个无效 IP 地址`, 'warning');
            return;
        }

        this.showLoading(true);

        try {
            const response = await fetch(`${this.config.baseUrl}/api/v1/batch`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({ ips: ips })
            });

            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }

            const data = await response.json();
            this.displayBatchResults(data);

        } catch (error) {
            this.showToast(`批量查询失败: ${error.message}`, 'error');
        } finally {
            this.showLoading(false);
        }
    }

    /**
     * 显示单个IP查询结果
     */
    displaySingleResult(data) {
        // 隐藏空提示
        document.getElementById('emptyState').classList.add('d-none');

        // 隐藏批量结果
        document.getElementById('batchResults').classList.add('d-none');

        // 显示单个结果容器
        document.getElementById('singleResult').classList.remove('d-none');

        const card = document.getElementById('singleResultCard');
        card.innerHTML = this.createSingleResultHTML(data);
    }

    /**
     * 生成单个结果的HTML
     */
    createSingleResultHTML(data) {
        let html = `
            <div class="card-header bg-primary text-white">
                <h5 class="mb-0">
                    <i class="fas fa-globe me-2"></i>
                    ${data.ip}
                    <span class="float-end small">
                        <i class="fas fa-clock me-1"></i>
                        ${data.query_time_ms} ms
                    </span>
                </h5>
            </div>
            <div class="card-body">
                <div class="row">
        `;

        // 地理位置信息
        if (data.location) {
            html += `
                <div class="col-md-6">
                    <h6 class="mb-3">
                        <i class="fas fa-map-marker-alt text-info me-2"></i>
                        地理位置信息
                    </h6>
                    <div class="info-item">
                        <span class="label">国家/地区：</span>
                        <span class="value badge bg-light text-dark">${data.location.country || '-'}</span>
                    </div>
                    <div class="info-item">
                        <span class="label">省份/州：</span>
                        <span class="value">${data.location.region || '-'}</span>
                    </div>
                    <div class="info-item">
                        <span class="label">城市：</span>
                        <span class="value">${data.location.city || '-'}</span>
                    </div>
                    <div class="info-item">
                        <span class="label">邮政编码：</span>
                        <span class="value">${data.location.postal_code || '-'}</span>
                    </div>
                    <div class="info-item">
                        <span class="label">经纬度：</span>
                        <span class="value">
                            ${data.location.latitude?.toFixed(6) || '-'}, ${data.location.longitude?.toFixed(6) || '-'}
                        </span>
                    </div>
                    <div class="info-item">
                        <span class="label">时区：</span>
                        <span class="value">${data.location.timezone || '-'}</span>
                    </div>
                </div>
            `;
        } else {
            html += `
                <div class="col-md-6">
                    <h6 class="mb-3">
                        <i class="fas fa-map-marker-alt text-muted me-2"></i>
                        地理位置信息
                    </h6>
                    <div class="text-muted small">暂无数据</div>
                </div>
            `;
        }

        // ASN/运营商信息
        if (data.asn) {
            html += `
                <div class="col-md-6 mt-4 mt-md-0">
                    <h6 class="mb-3">
                        <i class="fas fa-building text-warning me-2"></i>
                        ASN/运营商信息
                    </h6>
                    <div class="info-item">
                        <span class="label">ASN 号：</span>
                        <span class="value">
                            <span class="badge bg-info">AS${data.asn.asn}</span>
                        </span>
                    </div>
                    <div class="info-item">
                        <span class="label">组织名称：</span>
                        <span class="value">${data.asn.organization || '-'}</span>
                    </div>
                    <div class="info-item">
                        <span class="label">ISP：</span>
                        <span class="value">${data.asn.isp || '-'}</span>
                    </div>
                </div>
            `;
        } else {
            html += `
                <div class="col-md-6 mt-4 mt-md-0">
                    <h6 class="mb-3">
                        <i class="fas fa-building text-muted me-2"></i>
                        ASN/运营商信息
                    </h6>
                    <div class="text-muted small">暂无数据</div>
                </div>
            `;
        }

        html += `</div>`; // end row

        // 云服务商信息
        if (data.cloud_provider && data.cloud_provider.provider) {
            html += `
                <hr class="my-4">
                <div class="cloud-provider">
                    <span class="badge ${this.getCloudProviderBadgeClass(data.cloud_provider.provider)}">
                        <i class="${this.getCloudProviderIcon(data.cloud_provider.provider)} me-1"></i>
                        ${data.cloud_provider.provider}
                    </span>
                    <span class="text-muted small ms-2">
                        置信度: ${(data.cloud_provider.confidence * 100).toFixed(0)}%
                        <i class="fas fa-${data.cloud_provider.method === 'asn_exact' ? 'check-circle' : 'info-circle'} ms-1"
                           title="${data.cloud_provider.method === 'asn_exact' ? 'ASN精确匹配' : '关键词匹配'}"></i>
                    </span>
                </div>
            `;
        }

        html += `</div>`; // end card-body

        return html;
    }

    /**
     * 显示批量查询结果
     */
    displayBatchResults(data) {
        // 隐藏空提示和单个结果
        document.getElementById('emptyState').classList.add('d-none');
        document.getElementById('singleResult').classList.add('d-none');

        // 显示批量结果
        document.getElementById('batchResults').classList.remove('d-none');
        document.getElementById('batchResultCount').textContent = data.total;

        const tbody = document.querySelector('#batchResultsTable tbody');
        tbody.innerHTML = '';

        for (const [ip, result] of Object.entries(data.results)) {
            const row = document.createElement('tr');

            // 云服务商徽章
            let cloudBadge = '';
            if (result.cloud_provider && result.cloud_provider.provider) {
                cloudBadge = `
                    <span class="badge ${this.getCloudProviderBadgeClass(result.cloud_provider.provider)} btn-sm">
                        ${result.cloud_provider.provider}
                    </span>
                    <small class="text-muted d-block">
                        ${(result.cloud_provider.confidence * 100).toFixed(0)}%
                    </small>
                `;
            }

            row.innerHTML = `
                <td>
                    <strong>${result.ip}</strong>
                </td>
                <td>
                        <span class="badge bg-light text-dark">${result.location?.country || '-'}</span>
                </td>
                <td>${result.location?.region || '-'}</td>
                <td>${result.location?.city || '-'}</td>
                <td>
                    ${result.asn?.asn ? `<span class="badge bg-info">AS${result.asn.asn}</span>` : '-'}
                </td>
                <td><small>${result.asn?.organization || '-'}</small></td>
                <td>${result.asn?.isp || '-'}</td>
                <td>${cloudBadge}</td>
                <td>
                    ${result.cloud_provider?.confidence ? `${(result.cloud_provider.confidence * 100).toFixed(0)}%` : '-'}
                </td>
            `;

            tbody.appendChild(row);
        }
    }

    /**
     * 获取云服务商徽章样式
     */
    getCloudProviderBadgeClass(provider) {
        provider = provider.toLowerCase();
        if (provider.includes('aws') || provider.includes('amazon')) {
            return 'bg-warning text-dark';
        } else if (provider.includes('google') || provider.includes('gcp')) {
            return 'bg-danger';
        } else if (provider.includes('azure') || provider.includes('microsoft')) {
            return 'bg-info';
        } else if (provider.includes('alibaba') || provider.includes('aliyun')) {
            return 'bg-dark';
        } else if (provider.includes('tencent')) {
            return 'bg-primary';
        } else if (provider.includes('huawei') || provider.includes('hcloud')) {
            return 'bg-secondary';
        } else if (provider.includes('baidu')) {
            return 'bg-light text-dark';
        } else if (provider.includes('cloudflare')) {
            return 'bg-warning text-dark';
        }
        return 'bg-secondary';
    }

    /**
     * 获取云服务商图标
     */
    getCloudProviderIcon(provider) {
        provider = provider.toLowerCase();
        if (provider.includes('aws') || provider.includes('amazon')) {
            return 'fab fa-aws';
        } else if (provider.includes('google') || provider.includes('gcp')) {
            return 'fab fa-google';
        } else if (provider.includes('azure') || provider.includes('microsoft')) {
            return 'fab fa-microsoft';
        } else if (provider.includes('alibaba') || provider.includes('aliyun')) {
            return 'fab fa-alibaba';
        } else if (provider.includes('tencent')) {
            return 'fab fa-tencent-weixin';
        } else if (provider.includes('huawei')) {
            return 'fab fa-huawei';
        } else if (provider.includes('baidu')) {
            return 'fas fa-search';
        } else if (provider.includes('cloudflare')) {
            return 'fas fa-cloud';
        }
        return 'fas fa-cloud';
    }

    /**
     * 验证IP地址
     */
    validateIP(ip) {
        const ipv4Pattern = /^(\d{1,3})\.(\d{1,3})\.(\d{1,3})\.(\d{1,3})$/;
        const match = ip.match(ipv4Pattern);

        if (!match) return false;

        for (let i = 1; i <= 4; i++) {
            const octet = parseInt(match[i]);
            if (octet < 0 || octet > 255) return false;
        }

        return true;
    }

    /**
     * 添加查询到历史记录
     */
    addToHistory(data) {
        if (!data || !data.ip) return;

        // 检查是否已存在
        const existingIndex = this.history.findIndex(h => h.ip === data.ip);
        if (existingIndex !== -1) {
            this.history.splice(existingIndex, 1);
        }

        // 添加到开头
        this.history.unshift({
            ip: data.ip,
            location: data.location,
            asn: data.asn,
            cloud_provider: data.cloud_provider,
            query_time_ms: data.query_time_ms,
            timestamp: new Date().toISOString()
        });

        // 限制历史记录数量
        if (this.history.length > 50) {
            this.history = this.history.slice(0, 50);
        }

        // 保存到本地存储
        localStorage.setItem(this.config.storageKey, JSON.stringify(this.history));

        // 重新渲染历史
        this.renderHistory();
    }

    /**
     * 加载历史记录
     */
    loadHistory() {
        try {
            const stored = localStorage.getItem(this.config.storageKey);
            return stored ? JSON.parse(stored) : [];
        } catch (e) {
            return [];
        }
    }

    /**
     * 渲染历史记录
     */
    renderHistory() {
        const panel = document.getElementById('historyPanel');

        if (this.history.length === 0) {
            panel.innerHTML = `
                <p class="text-center text-muted mb-0 py-3">
                    <i class="fas fa-clock"></i>
                    暂无查询历史
                </p>
            `;
            return;
        }

        const html = `
            <table class="table table-sm table-hover mb-0">
                <thead class="table-light">
                    <tr>
                        <th width="20%">IP 地址</th>
                        <th width="15%">国家</th>
                        <th width="15%">城市</th>
                        <th width="20%">运营商</th>
                        <th width="20%">云服务商</th>
                        <th width="10%">操作</th>
                    </tr>
                </thead>
                <tbody>
                    ${this.history.slice(0, 10).map(h => `
                        <tr style="cursor: pointer;" onclick="app.querySingleIP('${h.ip}')">
                            <td><strong>${h.ip}</strong></td>
                            <td><small>${h.location?.country || '-'}</small></td>
                            <td><small>${h.location?.city?.substring(0, 10) || '-'}</small></td>
                            <td><small>${h.asn?.organization?.substring(0, 15) || '-'}...</small></td>
                            <td>
                                ${h.cloud_provider?.provider ?
                                    `<small class="badge ${this.getCloudProviderBadgeClass(h.cloud_provider.provider)} rounded-pill">${h.cloud_provider.provider}</small>` :
                                    '-'
                                }
                            </td>
                            <td>
                                <button class="btn btn-link btn-sm p-0" onclick="event.stopPropagation(); app.querySingleIP('${h.ip}')">
                                    <i class="fas fa-search text-muted"></i>
                                </button>
                            </td>
                        </tr>
                    `).join('')}
                </tbody>
            </table>
            ${this.history.length > 10 ? `
                <div class="text-center py-2">
                    <small class="text-muted">还有其他 ${this.history.length - 10} 条记录</small>
                </div>
            ` : ''}
        `;

        panel.innerHTML = html;
    }

    /**
     * 清空历史记录
     */
    clearHistory() {
        if (confirm('确定要清空查询历史吗？')) {
            this.history = [];
            localStorage.removeItem(this.config.storageKey);
            this.renderHistory();
            this.showToast('查询历史已清空', 'success');
        }
    }

    /**
     * 清空批量结果
     */
    clearBatchResults() {
        document.getElementById('batchResults').classList.add('d-none');
        document.getElementById('emptyState').classList.remove('d-none');
    }

    /**
     * 导出CSV
     */
    exportToCSV() {
        const table = document.getElementById('batchResultsTable');
        const rows = table.querySelectorAll('tr');

        let csv = [];
        for (let row of rows) {
            const cells = row.querySelectorAll('th, td');
            const rowData = Array.from(cells).map(cell => {
                let text = cell.innerText || '';
                text = text.replace(/"/g, '""');
                return `"${text}"`;
            });
            csv.push(rowData.join(','));
        }

        const csvContent = csv.join('\n');
        const blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8;' });
        const link = document.createElement('a');
        link.href = URL.createObjectURL(blob);
        link.download = `ip_batch_results_${new Date().toISOString().slice(0, 10)}.csv`;
        link.click();

        this.showToast('CSV 文件已导出', 'success');
    }

    /**
     * 显示/隐藏加载动画
     */
    showLoading(show) {
        document.getElementById('loadingOverlay').classList.toggle('d-none', !show);
        document.querySelectorAll('button').forEach(btn => {
            if (btn.id !== 'addToHistoryBtn') {
                btn.disabled = show;
            }
        });
    }

    /**
     * 显示提示消息
     */
    showToast(message, type = 'info') {
        const toastId = `toast_${Date.now()}`;
        const toastHTML = `
            <div id="${toastId}" class="toast align-items-center text-white bg-${this.getToastBgClass(type)} border-0" role="alert">
                <div class="d-flex">
                    <div class="toast-body">
                        ${message}
                    </div>
                    <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast"></button>
                </div>
            </div>
        `;

        const container = document.getElementById('toastContainer');
        container.insertAdjacentHTML('beforeend', toastHTML);

        const toast = new bootstrap.Toast(document.getElementById(toastId));
        toast.show();

        // 3秒后自动移除
        setTimeout(() => {
            const toastEl = document.getElementById(toastId);
            if (toastEl) {
                toastEl.remove();
            }
        }, 3000);
    }

    /**
     * 获取Toast背景样式
     */
    getToastBgClass(type) {
        switch (type) {
            case 'success': return 'success';
            case 'warning': return 'warning';
            case 'error': return 'danger';
            default: return 'primary';
        }
    }
}

// 初始化应用
const app = new IPQueryApp();
