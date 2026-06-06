document.addEventListener('DOMContentLoaded', () => {
    const token = localStorage.getItem('token');
    if (!token) window.location.href = 'index.html';

    const headers = { 'Authorization': `Bearer ${token}`, 'Content-Type': 'application/json' };

    document.getElementById('logoutBtn').addEventListener('click', () => {
        localStorage.removeItem('token');
        window.location.href = 'index.html';
    });

    // 主页
    const loadDashboard = async () => {
        const res = await fetch(`${CONFIG.API_BASE}/student/dashboard`, { headers });
        const data = await res.json();

        document.getElementById('userInfoPanel').innerHTML = `
            <h4 class="mb-3">${data.info.Student_Name} (${data.info.Student_ID})</h4>
            <p class="mb-1">楼栋: ${data.info.Building_Name}</p>
            <p class="mb-0">房间: ${data.info.Room_Number}</p>
        `;

        if (data.warningAmount > 0) {
            document.getElementById('feeWarningCard').classList.remove('d-none');
            document.getElementById('feeWarningText').innerText = `本月有未缴清费用，总计 ￥${data.warningAmount}`;
        }

        const latestState = data.latestMaintenance ? data.latestMaintenance.State : '无近期报修记录';
        const maintenanceClass = latestState === '待处理' ? 'text-danger' : (latestState === '处理中' ? 'text-warning' : 'text-success');
        document.getElementById('latestMaintenance').innerHTML = `<strong class="${maintenanceClass}">${latestState}</strong>`;
    };

    // 宿舍成员
    const loadRoommates = async () => {
        const res = await fetch(`${CONFIG.API_BASE}/student/roommates`, { headers });
        const data = await res.json();
        const grid = document.getElementById('roommateGrid');
        grid.innerHTML = data.map(r => `
            <div class="col-md-6 col-lg-4">
                <div class="card shadow-sm">
                    <div class="card-body">
                        <h5 class="card-title">${r.Name}</h5>
                        <p class="card-text text-muted">${r.Student_ID}</p>
                    </div>
                </div>
            </div>
        `).join('');
    };

    // 住宿费和水电费
    const loadFinances = async () => {
        const res = await fetch(`${CONFIG.API_BASE}/student/finances`, { headers });
        const data = await res.json();

        document.getElementById('accTotalDue').innerText = `￥${data.accTotal}`;
        document.getElementById('accFeeTableBody').innerHTML = data.accFees.map(f => `
            <tr>
                <td>${f.Academic_Year}</td>
                <td>${f.Semester}</td>
                <td>${f.Amount_Due}</td>
                <td>${f.Amount_Paid}</td>
                <td><span class="badge ${f.State === '已缴清' ? 'bg-success' : 'bg-danger'}">${f.State}</span></td>
            </tr>
        `).join('');

        document.getElementById('utilTotalDue').innerText = `￥${data.utilTotal}`;
        document.getElementById('utilFeeTableBody').innerHTML = data.utilFees.map(f => `
            <tr>
                <td>${formatDate(f.Month)}</td>
                <td>${f.Amount_Due}</td>
                <td><span class="badge ${f.State === '已支付' ? 'bg-success' : 'bg-danger'}">${f.State}</span></td>
                <td>${formatDate(f.Date_Paid)}</td>
                <td>
                    ${f.State === '未支付'
                        ? `<button class="btn btn-sm btn-primary pay-util-btn" data-bill="${f.Bill_ID || ''}" data-month="${f.Month}">缴费</button>`
                        : ''}
                </td>
            </tr>
        `).join('');

        // 单笔水电费支付
        document.querySelectorAll('.pay-util-btn').forEach(btn => {
            btn.addEventListener('click', async (e) => {
                const billId = e.target.getAttribute('data-bill');
                const month = e.target.getAttribute('data-month');
                if (!confirm(`确定要支付 ${formatDate(month)} 的水电费吗？`)) return;
                try {
                    const res = await fetch(`${CONFIG.API_BASE}/student/pay`, {
                        method: 'POST',
                        headers,
                        body: JSON.stringify({ type: 'utility', billId })
                    });
                    if (res.ok) {
                        alert('支付成功！');
                    } else {
                        const data = await res.json();
                        alert('支付失败: ' + data.message);
                    }
                } catch (err) {
                    alert('网络错误');
                } finally {
                    loadFinances();
                    loadDashboard();
                }
            });
        });
    };

    // 保修
    const loadMaintenance = async () => {
        const res = await fetch(`${CONFIG.API_BASE}/student/maintenance`, { headers });
        const data = await res.json();
        document.getElementById('maintenanceTableBody').innerHTML = data.map(m => `
            <tr>
                <td>${m.Record_ID}</td>
                <td>${m.Issue_Type}</td>
                <td><span class="badge ${m.State === '已处理' ? 'bg-success' : (m.State === '处理中' ? 'bg-warning' : 'bg-secondary')}">${m.State}</span></td>
            </tr>
        `).join('');
    };

    document.getElementById('maintenanceForm').addEventListener('submit', async (e) => {
        e.preventDefault();
        const type = document.getElementById('issueType').value;
        const desc = document.getElementById('issueDesc').value;
        await fetch(`${CONFIG.API_BASE}/student/maintenance`, {
            method: 'POST',
            headers,
            body: JSON.stringify({ type, desc })
        });
        document.getElementById('maintenanceForm').reset();
        loadMaintenance();
        loadDashboard();
    });

    // 住宿费一键缴纳
    document.getElementById('payAccBtn').addEventListener('click', async () => {
        if (!confirm('确定要缴清所有住宿费吗？')) return;
        try {
            const res = await fetch(`${CONFIG.API_BASE}/student/pay`, {
                method: 'POST',
                headers,
                body: JSON.stringify({ type: 'accommodation' })
            });
            if (res.ok) {
                alert('支付成功！');
            } else {
                const data = await res.json();
                alert('支付失败: ' + data.message);
            }
        } catch (err) {
            alert('网络错误');
        } finally {
            loadFinances();
            loadDashboard();
        }
    });

    // 修改密码
    document.getElementById('changePasswordForm').addEventListener('submit', async (e) => {
        e.preventDefault();
        const oldPassword = document.getElementById('oldPassword').value;
        const newPassword = document.getElementById('newPassword').value;
        const confirmNewPassword = document.getElementById('confirmNewPassword').value;

        if (newPassword !== confirmNewPassword) {
            alert('两次输入的新密码不一致');
            return;
        }

        try {
            const res = await fetch(`${CONFIG.API_BASE}/student/password`, {
                method: 'PUT',
                headers,
                body: JSON.stringify({ oldPassword, newPassword })
            });
            const data = await res.json();
            if (res.ok) {
                alert(data.message);
                document.getElementById('changePasswordForm').reset();
                localStorage.removeItem('token');
                window.location.href = 'index.html';
            } else {
                alert('修改失败: ' + data.message);
            }
        } catch (err) {
            alert('网络错误');
        }
    });

    document.querySelectorAll('#studentNav button[data-bs-toggle="pill"]').forEach(tab => {
        tab.addEventListener('shown.bs.tab', (e) => {
            const target = e.target.getAttribute('data-bs-target');
            if (target === '#dashboard') loadDashboard();
            if (target === '#roommates') loadRoommates();
            if (target === '#finances') loadFinances();
            if (target === '#maintenance') loadMaintenance();
        });
    });

    loadDashboard();
});
