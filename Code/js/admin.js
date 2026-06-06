document.addEventListener('DOMContentLoaded', () => {
    const token = localStorage.getItem('token');
    if (!token) window.location.href = 'index.html';

    const headers = { 'Authorization': `Bearer ${token}`, 'Content-Type': 'application/json' };

    document.getElementById('logoutBtn').addEventListener('click', () => {
        localStorage.removeItem('token');
        window.location.href = 'index.html';
    });

    // ==================== 全局看板 ====================
    const loadDashboard = async () => {
        const res = await fetch(`${CONFIG.API_BASE}/admin/dashboard`, { headers });
        const data = await res.json();
        document.getElementById('kpiBeds').innerText = data.kpi.emptyBeds;
        document.getElementById('kpiMaintenance').innerText = data.kpi.pendingMaint;
        document.getElementById('kpiFees').innerText = data.kpi.unpaidCount;

        document.getElementById('overviewTableBody').innerHTML = data.overview.map(r => `
            <tr>
                <td>${r.Building_Name}</td>
                <td>${r.Room_Number}</td>
                <td>${r.Current_Count}</td>
                <td>${r.Capacity}</td>
            </tr>
        `).join('');
    };

    // 住宿管理
    const loadAccommodation = async (query = '') => {
        const res = await fetch(`${CONFIG.API_BASE}/admin/accommodation?q=${query}&t=${Date.now()}`, {headers: headers, cache: 'no-store'});
        const data = await res.json();
        document.getElementById('accTableBody').innerHTML = data.map(s => `
            <tr>
                <td>${s.Student_ID}</td>
                <td>${s.Student_Name}</td>
                <td>${s.Building_Name}</td>
                <td>${s.Room_ID}</td>
                <td>${s.Room_Number}</td>
                <td>
                    <button class="btn btn-sm btn-danger co-btn" data-id="${s.Student_ID}">退宿</button>
                    <button class="btn btn-sm btn-warning archive-one-btn" data-id="${s.Student_ID}">手动归档</button>
                </td>
            </tr>
        `).join('');

        document.querySelectorAll('.co-btn').forEach(btn => {
            btn.addEventListener('click', async (e) => {
                const id = e.target.getAttribute('data-id');
                if (!confirm(`确定要为学号 ${id} 的学生办理退宿吗？`)) return;
                const res = await fetch(`${CONFIG.API_BASE}/admin/accommodation/checkout`, {
                    method: 'POST',
                    headers,
                    body: JSON.stringify({ studentId: id })
                });
                const result = await res.json();
                if (res.ok) {
                    alert('退宿成功');
                } else {
                    alert('退宿失败: ' + result.message);
                }
                loadAccommodation();
                loadDashboard();
            });
        });

        document.querySelectorAll('.archive-one-btn').forEach(btn => {  // 手动归档
            btn.addEventListener('click', async (e) => {
                const id = e.target.getAttribute('data-id');
                if (!confirm(`确定要归档学号 ${id} 的学生吗？此操作不可逆！`)) return;
                const res = await fetch(`${CONFIG.API_BASE}/admin/archive/graduate/single`, {
                    method: 'POST',
                    headers,
                    body: JSON.stringify({ studentId: id })
                });
                const result = await res.json();
                if (res.ok) {
                    alert(result.message);
                } else {
                    alert('归档失败: ' + result.message);
                }
                loadAccommodation();
                loadDashboard();
            });
        });
    };

    document.getElementById('checkInForm').addEventListener('submit', async (e) => {
        e.preventDefault();
        const studentId = document.getElementById('ciStudentId').value;
        const roomId = document.getElementById('ciRoomId').value;
        const res = await fetch(`${CONFIG.API_BASE}/admin/accommodation/checkin`, {
            method: 'POST',
            headers,
            body: JSON.stringify({ studentId, roomId })
        });
        const result = await res.json();
        if (res.ok) {
            alert('登记成功');
        } else {
            alert('登记失败: ' + result.message);
        }
        document.getElementById('checkInForm').reset();
        loadAccommodation();
        loadDashboard();
    });

    // 调换宿舍
    document.getElementById('swapRoomForm').addEventListener('submit', async (e) => {
        e.preventDefault();
        const studentId = document.getElementById('swapStudentId').value;
        const newRoomId = document.getElementById('swapNewRoomId').value;

        try {
            const res = await fetch(`${CONFIG.API_BASE}/admin/accommodation/swap`, {
                method: 'POST',
                headers,
                body: JSON.stringify({ studentId, newRoomId })
            });
            const data = await res.json();

            if (!res.ok) {
                alert(data.message);
            } else {
                alert('调换成功！');
                document.getElementById('swapRoomForm').reset();
                loadAccommodation();
                loadDashboard();
            }
        } catch (err) {
            alert('网络请求出错');
        }
    });

    document.getElementById('accSearch').addEventListener('input', (e) => loadAccommodation(e.target.value));

    // 添加学生账号
    document.getElementById('confirmAddStudentBtn').addEventListener('click', async () => {
        const studentId = document.getElementById('addStudentId').value;
        const username = document.getElementById('addUsername').value;
        const password = document.getElementById('addPassword').value;
        const name = document.getElementById('addName').value;

        if (!studentId || !username || !password || !name) {
            alert('请填写所有字段');
            return;
        }

        try {
            const res = await fetch(`${CONFIG.API_BASE}/admin/student`, {
                method: 'POST',
                headers,
                body: JSON.stringify({ studentId, username, password, name })
            });
            const data = await res.json();
            if (res.ok) {
                alert('学生添加成功');
                const modal = bootstrap.Modal.getOrCreateInstance(document.getElementById('addStudentModal'));
                modal.hide();
                document.getElementById('addStudentForm').reset();
                loadAccommodation();
            } else {
                alert('添加失败: ' + data.message);
            }
        } catch (err) {
            alert('网络请求出错');
        }
    });

    // 费用管理
    const loadFees = async () => {
        const res = await fetch(`${CONFIG.API_BASE}/admin/fees`, { headers });
        const data = await res.json();
        document.getElementById('feeGridBody').innerHTML = data.map((f, idx) => `
            <tr data-id="${f.Fee_ID}">
                <td>${f.Fee_ID}</td>
                <td>${f.Student_ID}</td>
                <td>${f.Building_ID ?? '-'}</td>
                <td>${f.Academic_Year}</td>
                <td><input type="number" class="form-control form-control-sm amount-due" value="${f.Amount_Due}"></td>
                <td><input type="number" class="form-control form-control-sm amount-paid" value="${f.Amount_Paid}"></td>
                <td>${f.State}</td>
                <td><button class="btn btn-sm btn-primary save-fee-btn">保存修改</button></td>
            </tr>
        `).join('');

        document.querySelectorAll('.save-fee-btn').forEach(btn => {
            btn.addEventListener('click', async (e) => {
                const row = e.target.closest('tr');
                const feeId = row.getAttribute('data-id');
                const amountDue = row.querySelector('.amount-due').value;
                const amountPaid = row.querySelector('.amount-paid').value;

                try {
                    const response = await fetch(`${CONFIG.API_BASE}/admin/fees`, {
                        method: 'PUT',
                        headers,
                        body: JSON.stringify({ feeId, amountDue, amountPaid })
                    });
                    if (response.ok) {
                        alert('保存成功');
                        loadFees();
                        loadDashboard();
                    } else {
                        const errorData = await response.json();
                        alert('保存失败: ' + errorData.message);
                    }
                } catch (err) {
                    alert('网络错误');
                }
            });
        });
    };

    // 批量生成住宿费账单
    document.getElementById('confirmImportBtn').addEventListener('click', async () => {
        const year = document.getElementById('importYear').value;
        const semester = document.getElementById('importSemester').value;
        const amount = document.getElementById('importAmount').value;

        try {
            const res = await fetch(`${CONFIG.API_BASE}/admin/fees/import`, {
                method: 'POST',
                headers,
                body: JSON.stringify({ year, semester, amount })
            });
            const data = await res.json();
            if (res.ok) {
                alert('账单生成成功');
                const modal = bootstrap.Modal.getOrCreateInstance(document.getElementById('importFeeModal'));
                modal.hide();
                loadFees();
                loadDashboard();
            } else {
                alert('生成失败：' + data.message);
            }
        } catch (error) {
            alert('网络请求出错');
        }
    });

    // 水电费录入
    document.getElementById('utilityImportForm').addEventListener('submit', async (e) => {
        e.preventDefault();
        const roomId = document.getElementById('utilRoomId').value;
        const month = document.getElementById('utilMonth').value + '-01';
        const amount = document.getElementById('utilAmount').value;

        try {
            const res = await fetch(`${CONFIG.API_BASE}/admin/utility/import`, {
                method: 'POST',
                headers,
                body: JSON.stringify({ roomId, month, amount })
            });
            const data = await res.json();
            if (res.ok) {
                alert('水电费录入成功');
                document.getElementById('utilityImportForm').reset();
            } else {
                alert('录入失败: ' + data.message);
            }
        } catch (err) {
            alert('网络请求出错');
        }
    });

    // 住宿费批量调价
    document.getElementById('adjustFeeForm').addEventListener('submit', async (e) => {
        e.preventDefault();
        const buildingId = document.getElementById('adjustBuildingId').value;
        const academicYear = document.getElementById('adjustAcademicYear').value;
        const ratePercent = parseFloat(document.getElementById('adjustRate').value);

        if (!buildingId || !academicYear || isNaN(ratePercent)) {
            alert('请填写所有字段');
            return;
        }

        const rate = ratePercent / 100;

        try {
            const res = await fetch(`${CONFIG.API_BASE}/admin/fees/adjust`, {
                method: 'POST',
                headers,
                body: JSON.stringify({ buildingId, rate, academicYear })
            });
            const data = await res.json();
            if (res.ok) {
                alert('批量调价成功');
                document.getElementById('adjustFeeForm').reset();
                loadFees();
                loadDashboard();
            } else {
                alert(data.message);
            }
        } catch (err) {
            alert('网络请求出错');
        }
    });

    // 维修处理
    const loadMaintenance = async () => {
        const res = await fetch(`${CONFIG.API_BASE}/admin/maintenance`, { headers });
        const data = await res.json();
        document.getElementById('adminMaintenanceBody').innerHTML = data.map(m => `
            <tr>
                <td>${m.Building_Name} ${m.Room_Number}</td>
                <td>${m.Issue_Type}</td>
                <td>${m.State}</td>
                <td>
                    ${m.State === '待处理' ? `<button class="btn btn-sm btn-info status-btn" data-id="${m.Record_ID}" data-status="处理中">联系人员</button>` : ''}
                    <button class="btn btn-sm btn-success status-btn" data-id="${m.Record_ID}" data-status="已处理">结束</button>
                </td>
            </tr>
        `).join('');

        document.querySelectorAll('.status-btn').forEach(btn => {
            btn.addEventListener('click', async (e) => {
                const id = e.target.getAttribute('data-id');
                const status = e.target.getAttribute('data-status');
                await fetch(`${CONFIG.API_BASE}/admin/maintenance`, {
                    method: 'PUT',
                    headers,
                    body: JSON.stringify({ recordId: id, status })
                });
                loadMaintenance();
                loadDashboard();
            });
        });
    };

    let previewStudentIds = [];

    // 归档管理
    document.getElementById('previewArchiveBtn').addEventListener('click', async () => {
        const year = document.getElementById('graduateYear').value;
        if (!year) {
            alert('请先选择年级');
            return;
        }
        const res = await fetch(`${CONFIG.API_BASE}/admin/students?year=${year}`, { headers });
        const data = await res.json();
        previewStudentIds = data.map(s => s.Student_ID);
        const previewDiv = document.getElementById('archivePreviewList');
        if (data.length === 0) {
            previewDiv.innerHTML = '<span class="text-warning">该年级没有在住学生</span>';
        } else {
            previewDiv.innerHTML = `<strong>将归档 ${data.length} 名学生：</strong><br>`
                + data.map(s => `${s.Student_ID} (${s.Name})`).join('、');
        }
    });

    // 一键毕业归档
    document.getElementById('graduateArchiveBtn').addEventListener('click', async () => {
        const year = document.getElementById('graduateYear').value;
        if (!year) {
            alert('请先选择年级');
            return;
        }

        if (previewStudentIds.length === 0) {
            alert('请先预览名单确认归档范围');
            return;
        }

        if (!confirm(`确定要归档 ${previewStudentIds.length} 名学生吗？此操作不可逆！`)) return;

        const res = await fetch(`${CONFIG.API_BASE}/admin/archive/graduate`, {
            method: 'POST',
            headers,
            body: JSON.stringify({ studentIds: previewStudentIds })
        });
        const data = await res.json();
        if (res.ok) {
            alert(data.message);
            previewStudentIds = [];
            document.getElementById('archivePreviewList').innerHTML = '';
        } else {
            alert('归档失败: ' + data.message);
        }
    });

    // 档案查询
    document.getElementById('archiveSearchForm').addEventListener('submit', async (e) => {
        e.preventDefault();
        const id = document.getElementById('arcSearchId').value;
        const type = document.getElementById('arcSearchType').value;
        const res = await fetch(`${CONFIG.API_BASE}/admin/archive?type=${type}&id=${id}`, { headers });
        const data = await res.json();

        const head = document.getElementById('archiveTableHead');
        const body = document.getElementById('archiveTableBody');

        if (type === 'student') {
            head.innerHTML = '<tr><th>学号</th><th>姓名</th><th>性别</th><th>归档日期</th><th>原因</th></tr>';
            body.innerHTML = data.map(d => `<tr><td>${d.Student_ID}</td><td>${d.Name}</td><td>${d.Gender}</td><td>${formatDate(d.Archive_Date)}</td><td>${d.Reason}</td></tr>`).join('');
        } else {
            head.innerHTML = '<tr><th>流水号</th><th>学号</th><th>学年</th><th>应缴</th><th>状态</th></tr>';
            body.innerHTML = data.map(d => `<tr><td>${d.Fee_ID}</td><td>${d.Student_ID}</td><td>${d.Academic_Year}</td><td>${d.Amount_Due}</td><td>${d.State}</td></tr>`).join('');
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

    document.querySelectorAll('#sidebar-wrapper button[data-bs-toggle="pill"]').forEach(tab => {
        tab.addEventListener('shown.bs.tab', (e) => {
            const target = e.target.getAttribute('data-bs-target');
            if (target === '#dashboard') loadDashboard();
            if (target === '#accommodation') loadAccommodation();
            if (target === '#fees') loadFees();
            if (target === '#maintenance') loadMaintenance();
        });
    });

    loadDashboard();
});
