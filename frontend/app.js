const API_BASE = "http://127.0.0.1:8000/api";
let token = localStorage.getItem("nb_token") || null;
let currentUser = JSON.parse(localStorage.getItem("nb_user") || "null");

const STATUS_LABELS = {
    active: "Активен",
    blocked: "Заблокирован",
    closed: "Закрыт",
    completed: "Исполнено",
    failed: "Отклонено",
    open: "Открыто",
    in_progress: "В работе",
    resolved: "Решено",
    rejected: "Отклонено"
};

function formatStatus(code) {
    return STATUS_LABELS[code] || code;
}

function fillDemo(email, password) {
    document.getElementById("login-email").value = email;
    document.getElementById("login-password").value = password;
}

function showToast(msg, isError = false) {
    const el = document.getElementById("toast-msg");
    el.textContent = msg;
    el.className = `alert ${isError ? "alert-error" : "alert-success"}`;
    el.classList.remove("hidden");
    setTimeout(() => el.classList.add("hidden"), 4000);
}

async function apiRequest(path, options = {}) {
    const headers = { "Content-Type": "application/json", ...(options.headers || {}) };
    if (token) headers["Authorization"] = `Bearer ${token}`;

    const res = await fetch(`${API_BASE}${path}`, { ...options, headers });
    if (res.status === 204) return null;

    const data = await res.json();
    if (!res.ok) {
        throw new Error(data.detail || "Ошибка выполнения запроса");
    }
    return data;
}

// Переключение вкладок Вход и Регистрация
document.querySelectorAll(".tab-btn").forEach(btn => {
    btn.addEventListener("click", () => {
        document.querySelectorAll(".tab-btn").forEach(b => b.classList.remove("active"));
        btn.classList.add("active");
        const isLogin = btn.dataset.tab === "login";
        document.getElementById("login-form").classList.toggle("hidden", !isLogin);
        document.getElementById("register-form").classList.toggle("hidden", isLogin);
        document.getElementById("auth-error").classList.add("hidden");
    });
});

// Переключение вкладок личного кабинета
document.querySelectorAll(".ws-tab").forEach(btn => {
    btn.addEventListener("click", () => {
        document.querySelectorAll(".ws-tab").forEach(b => b.classList.remove("active"));
        btn.classList.add("active");
        document.querySelectorAll(".panel-block").forEach(p => p.classList.add("hidden"));
        document.getElementById(btn.dataset.panel).classList.remove("hidden");
    });
});

// Вход
document.getElementById("login-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
        const data = await apiRequest("/auth/login", {
            method: "POST",
            body: JSON.stringify({
                email: document.getElementById("login-email").value,
                password: document.getElementById("login-password").value
            })
        });
        saveSession(data);
    } catch (err) {
        const errBox = document.getElementById("auth-error");
        errBox.textContent = err.message;
        errBox.classList.remove("hidden");
    }
});

// Регистрация
document.getElementById("register-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
        const data = await apiRequest("/auth/register", {
            method: "POST",
            body: JSON.stringify({
                full_name: document.getElementById("reg-name").value,
                email: document.getElementById("reg-email").value,
                phone: document.getElementById("reg-phone").value,
                password: document.getElementById("reg-password").value
            })
        });
        saveSession(data);
    } catch (err) {
        const errBox = document.getElementById("auth-error");
        errBox.textContent = err.message;
        errBox.classList.remove("hidden");
    }
});

function saveSession(authData) {
    token = authData.access_token;
    currentUser = authData.user;
    localStorage.setItem("nb_token", token);
    localStorage.setItem("nb_user", JSON.stringify(currentUser));
    initWorkspace();
}

document.getElementById("logout-btn").addEventListener("click", () => {
    localStorage.removeItem("nb_token");
    localStorage.removeItem("nb_user");
    token = null;
    currentUser = null;
    location.reload();
});

async function initWorkspace() {
    if (!token || !currentUser) return;
    document.getElementById("auth-section").classList.add("hidden");
    document.getElementById("dashboard-section").classList.remove("hidden");
    document.getElementById("user-nav").classList.remove("hidden");
    document.getElementById("user-name").textContent = currentUser.full_name;
    document.getElementById("user-badge").textContent = currentUser.role === "admin" ? "Операционист" : "Клиент";

    if (currentUser.role === "admin") {
        document.getElementById("transfer-card").classList.add("hidden");
        document.getElementById("new-ticket-card").classList.add("hidden");
        document.getElementById("toggle-new-acc").classList.add("hidden");
        loadAdminStats();
    }

    await Promise.all([loadAccounts(), loadTransactions(), loadTickets()]);
}

async function loadAdminStats() {
    try {
        const stats = await apiRequest("/admin/stats");
        const bar = document.getElementById("admin-stats-bar");
        bar.classList.remove("hidden");
        bar.innerHTML = `
            <div class="stat-box"><span>Клиентов в базе</span><strong>${stats.total_users}</strong></div>
            <div class="stat-box"><span>Активных счетов</span><strong>${stats.active_accounts}</strong></div>
            <div class="stat-box"><span>Заблокировано</span><strong>${stats.blocked_accounts}</strong></div>
            <div class="stat-box"><span>Всего переводов</span><strong>${stats.total_transactions}</strong></div>
            <div class="stat-box"><span>Открытых тикетов</span><strong>${stats.open_tickets}</strong></div>
        `;
    } catch (e) { console.error(e); }
}

async function loadAccounts() {
    const accounts = await apiRequest("/accounts");
    const listEl = document.getElementById("accounts-list");
    const selectEl = document.getElementById("transfer-from");
    listEl.innerHTML = "";
    selectEl.innerHTML = "";

    accounts.forEach(acc => {
        if (acc.status === "active") {
            const opt = document.createElement("option");
            opt.value = acc.id;
            opt.textContent = `${acc.title} (${acc.balance} ${acc.currency_code})`;
            selectEl.appendChild(opt);
        }

        const adminBtns = currentUser.role === "admin"
            ? (acc.status === "active"
                ? `<button class="btn btn-danger btn-sm" onclick="toggleAccountStatus(${acc.id}, 'blocked')">Заблокировать</button>`
                : `<button class="btn btn-success btn-sm" onclick="toggleAccountStatus(${acc.id}, 'active')">Разблокировать</button>`)
            : (acc.status !== "closed"
                ? `<button class="btn btn-outline btn-sm" onclick="closeAccount(${acc.id})">Закрыть</button>`
                : "");

        listEl.innerHTML += `
            <div class="item-box">
                <div>
                    <strong>${acc.title}</strong> 
                    <span class="badge badge-${acc.status}">${formatStatus(acc.status)}</span>
                    <div class="acc-num">№ ${acc.account_number}</div>
                    <div class="acc-balance">${Number(acc.balance).toLocaleString("ru-RU")} ${acc.currency_code}</div>
                </div>
                <div>${adminBtns}</div>
            </div>
        `;
    });
}

document.getElementById("toggle-new-acc").addEventListener("click", () => {
    document.getElementById("new-account-form").classList.toggle("hidden");
});

document.getElementById("new-account-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
        await apiRequest("/accounts", {
            method: "POST",
            body: JSON.stringify({
                title: document.getElementById("acc-title").value,
                currency_code: document.getElementById("acc-currency").value,
                initial_deposit: Number(document.getElementById("acc-deposit").value)
            })
        });
        e.target.reset();
        e.target.classList.add("hidden");
        showToast("Новый банковский счёт успешно открыт");
        await Promise.all([loadAccounts(), loadTransactions()]);
    } catch (err) {
        showToast(err.message, true);
    }
});

async function toggleAccountStatus(id, status) {
    try {
        await apiRequest(`/accounts/${id}/status`, {
            method: "PATCH",
            body: JSON.stringify({ status })
        });
        showToast("Статус счёта обновлён");
        await Promise.all([loadAccounts(), loadAdminStats()]);
    } catch (err) {
        showToast(err.message, true);
    }
}

async function closeAccount(id) {
    try {
        await apiRequest(`/accounts/${id}`, { method: "DELETE" });
        showToast("Счёт закрыт");
        await loadAccounts();
    } catch (err) {
        showToast(err.message, true);
    }
}

document.getElementById("transfer-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
        await apiRequest("/transactions/transfer", {
            method: "POST",
            body: JSON.stringify({
                from_account_id: Number(document.getElementById("transfer-from").value),
                to_account_number: document.getElementById("transfer-to").value.trim(),
                amount: Number(document.getElementById("transfer-amount").value),
                description: document.getElementById("transfer-desc").value
            })
        });
        e.target.reset();
        showToast("Перевод успешно выполнен!");
        await Promise.all([loadAccounts(), loadTransactions()]);
    } catch (err) {
        showToast(err.message, true);
    }
});

async function loadTransactions(search = "") {
    const query = search ? `?search=${encodeURIComponent(search)}` : "";
    const txs = await apiRequest(`/transactions${query}`);
    const tbody = document.getElementById("transactions-tbody");
    tbody.innerHTML = txs.map(t => `
        <tr>
            <td>#${t.id}</td>
            <td>${new Date(t.created_at).toLocaleString("ru-RU")}</td>
            <td>${t.from_account_id || "Пополнение"}</td>
            <td>${t.to_account_id || "Списание"}</td>
            <td><strong>${Number(t.amount).toLocaleString("ru-RU")}</strong></td>
            <td>${t.description || "-"}</td>
            <td><span class="badge badge-${t.status}">${formatStatus(t.status)}</span></td>
        </tr>
    `).join("");
}

document.getElementById("tx-search-btn").addEventListener("click", () => {
    loadTransactions(document.getElementById("tx-search").value);
});

async function loadTickets() {
    const tickets = await apiRequest("/tickets");
    const listEl = document.getElementById("tickets-list");
    listEl.innerHTML = tickets.map(t => `
        <div class="item-box">
            <div style="width:100%">
                <div style="display:flex; justify-content:space-between; align-items:center">
                    <strong>${t.subject}</strong>
                    <span class="badge badge-${t.status}">${formatStatus(t.status)}</span>
                </div>
                <p style="margin:6px 0; font-size:0.92rem">${t.message}</p>
                ${t.admin_reply ? `<div style="background:#f1f5f9; padding:8px; border-radius:6px; font-size:0.88rem"><strong>Ответ банка:</strong> ${t.admin_reply}</div>` : ""}
                <div style="margin-top:8px; display:flex; gap:8px">
                    ${currentUser.role === "admin"
                        ? `<button class="btn btn-primary btn-sm" onclick="replyTicket(${t.id})">Ответить / Закрыть</button>`
                        : (t.status === "open" ? `<button class="btn btn-danger btn-sm" onclick="deleteTicket(${t.id})">Отозвать</button>` : "")
                    }
                </div>
            </div>
        </div>
    `).join("");
}

document.getElementById("ticket-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
        await apiRequest("/tickets", {
            method: "POST",
            body: JSON.stringify({
                subject: document.getElementById("ticket-subject").value,
                message: document.getElementById("ticket-message").value
            })
        });
        e.target.reset();
        showToast("Обращение отправлено в службу поддержки");
        await loadTickets();
    } catch (err) {
        showToast(err.message, true);
    }
});

async function replyTicket(id) {
    const reply = prompt("Введите ответ клиенту:");
    if (!reply) return;
    try {
        await apiRequest(`/tickets/${id}/reply`, {
            method: "PATCH",
            body: JSON.stringify({ status: "resolved", admin_reply: reply })
        });
        showToast("Ответ отправлен, тикет закрыт");
        await Promise.all([loadTickets(), loadAdminStats()]);
    } catch (err) {
        showToast(err.message, true);
    }
}

async function deleteTicket(id) {
    try {
        await apiRequest(`/tickets/${id}`, { method: "DELETE" });
        showToast("Обращение удалено");
        await loadTickets();
    } catch (err) {
        showToast(err.message, true);
    }
}

initWorkspace();
