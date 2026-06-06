document.addEventListener('DOMContentLoaded', () => {
    const tabs = document.querySelectorAll('button[data-bs-toggle="tab"]');
    const roleInput = document.getElementById('roleType');
    const loginForm = document.getElementById('loginForm');

    tabs.forEach(tab => {
        tab.addEventListener('shown.bs.tab', (e) => {
            roleInput.value = e.target.id === 'student-tab' ? 'student' : 'admin';
        });
    });

    loginForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        const role = roleInput.value;
        const username = document.getElementById('username').value;
        const password = document.getElementById('password').value;

        try {
            const response = await fetch(`${CONFIG.API_BASE}/login`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ role, username, password })
            });
            const data = await response.json();
            if (response.ok) {
                localStorage.setItem('token', data.token);
                window.location.href = role === 'student' ? 'student.html' : 'admin.html';
            } else {
                alert('登录失败：' + data.message);
            }
        } catch (error) {
            alert('网络错误');
        }
    });
});