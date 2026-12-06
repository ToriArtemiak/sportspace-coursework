
// Адміністративна панель SportSpace
(() => {
    const panel = document.getElementById("adminDashboard");
    const statsContainer = document.getElementById("adminStats");
    const bookingsBody = document.getElementById("adminBookingsBody");
    const bookingsCount = document.getElementById("adminBookingsCount");
    const statusFilter = document.getElementById("adminStatusFilter");
    const message = document.getElementById("adminMessage");
    const refreshButton = document.getElementById("adminRefreshBtn");

    if (!panel) return;

    let bookings = [];

    // Допоміжне створення HTML-елементів
    function createElement(tag, text = "", className = "") {
        const element = document.createElement(tag);
        element.textContent = String(text);
        element.className = className;
        return element;
    }

    // Форматування дати тренування
    function formatDate(value) {
        const parts = value.split("-");

        if (parts.length !== 3) return value;

        return `${parts[2]}.${parts[1]}.${parts[0]}`;
    }

    // Статистичні картки
    function renderStats(stats) {
        statsContainer.replaceChildren();

        const items = [
            ["Користувачі", stats.total_users],
            ["Секції", stats.total_sections],
            ["Тренування", stats.total_sessions],
            ["Підтверджені", stats.confirmed_bookings],
            ["Скасовані", stats.cancelled_bookings],
        ];

        items.forEach(([label, value]) => {
            const card = createElement(
                "div",
                "",
                "admin-stat-card"
            );

            card.appendChild(
                createElement("strong", value)
            );

            card.appendChild(
                createElement("span", label)
            );

            statsContainer.appendChild(card);
        });
    }

    // Створення комірки таблиці
    function addCell(row, text) {
        const cell = createElement("td", text);
        row.appendChild(cell);
        return cell;
    }

    // Таблиця бронювань із фільтрацією
    function renderBookings() {
        bookingsBody.replaceChildren();

        const selected = statusFilter.value;

        const filtered = bookings.filter((booking) =>
            selected === "all" || booking.status === selected
        );

        if (filtered.length === 0) {
            const row = document.createElement("tr");
            const cell = addCell(
                row,
                "Бронювань за цим фільтром немає."
            );

            cell.colSpan = 4;
            bookingsBody.appendChild(row);
        }

        filtered.forEach((booking) => {
            const row = document.createElement("tr");

            // Клієнт
            const clientCell = addCell(
                row,
                booking.client_name
            );

            clientCell.appendChild(
                createElement("small", booking.client_email)
            );

            // Тренування
            addCell(row, booking.section_name);

            // Дата та час
            addCell(
                row,
                `${formatDate(booking.session_date)} ` +
                `${booking.start_time.slice(0, 5)}–` +
                `${booking.end_time.slice(0, 5)}`
            );

            // Статус
            const statusCell = addCell(row, "");

            const confirmed = booking.status === "confirmed";

            const badge = createElement(
                "span",
                confirmed ? "Підтверджено" : "Скасовано",
                "admin-booking-status"
            );

            badge.classList.add(
                confirmed ? "confirmed" : "cancelled"
            );

            statusCell.appendChild(badge);

            bookingsBody.appendChild(row);
        });

        bookingsCount.textContent =
            `Показано ${filtered.length} із ` +
            `${bookings.length} завантажених бронювань ` +
            `(максимум 50 останніх).`;
    }

    // Завантаження адмін-панелі
    async function loadAdminDashboard() {
        const token = window.sportSpaceAuth?.getToken();

        panel.hidden = true;
        bookings = [];
        statsContainer.replaceChildren();
        bookingsBody.replaceChildren();

        if (!token) return;

        const headers = {
            "Authorization": `Bearer ${token}`
        };

        try {
            // Спершу перевіряємо права через захищене API
            const statsResponse = await fetch(
                "/api/admin/stats",
                {
                    headers,
                    cache: "no-store"
                }
            );

            if (window.sportSpaceAuth.getToken() !== token) {
                return;
            }

            // Звичайним користувачам панель не показуємо
            if (
                statsResponse.status === 403 ||
                statsResponse.status === 401
            ) {
                return;
            }

            if (!statsResponse.ok) {
                throw new Error(
                    `Помилка статистики: ${statsResponse.status}`
                );
            }

            const stats = await statsResponse.json();

            if (window.sportSpaceAuth.getToken() !== token) {
                return;
            }

            panel.hidden = false;
            message.textContent = "Завантаження бронювань...";

            renderStats(stats);

            const response = await fetch(
                "/api/admin/bookings?limit=50&offset=0",
                {
                    headers,
                    cache: "no-store"
                }
            );

            if (!response.ok) {
                throw new Error(
                    `Помилка бронювань: ${response.status}`
                );
            }

            const result = await response.json();

            if (window.sportSpaceAuth.getToken() !== token) {
                return;
            }

            bookings = result;
            renderBookings();
            message.textContent = "";

        } catch (error) {
            if (window.sportSpaceAuth?.getToken() === token) {
                panel.hidden = false;
                message.textContent =
                    `Не вдалося завантажити дані: ${error.message}`;
            }
        }
    }

    // Фільтр бронювань
    statusFilter.addEventListener(
        "change",
        renderBookings
    );

    // Кнопка оновлення
    refreshButton.addEventListener(
        "click",
        loadAdminDashboard
    );

    // Після входу або виходу
    window.addEventListener(
        "sportspace:auth-changed",
        loadAdminDashboard
    );

    // Після зміни бронювань
    window.addEventListener(
        "sportspace:bookings-changed",
        () => {
            if (!panel.hidden) {
                loadAdminDashboard();
            }
        }
    );


    // Форма створення тренування
    const sessionForm = document.getElementById(
        "adminSessionForm"
    );

    const sectionSelect = document.getElementById(
        "adminSectionSelect"
    );

    const sessionMessage = document.getElementById(
        "adminSessionMessage"
    );

    const createSessionButton = document.getElementById(
        "adminCreateSessionBtn"
    );


    // Завантажуємо спортивні секції
    async function loadAdminSections() {
        const token = window.sportSpaceAuth?.getToken();

        sectionSelect.replaceChildren();

        const placeholder = document.createElement("option");
        placeholder.value = "";
        placeholder.textContent = "Оберіть секцію";

        sectionSelect.appendChild(placeholder);

        if (!token) {
            return;
        }

        try {
            const response = await fetch("/api/sections");

            if (!response.ok) {
                throw new Error(
                    `Помилка завантаження: ${response.status}`
                );
            }

            const sections = await response.json();

            // Не показуємо результат після виходу
            if (window.sportSpaceAuth?.getToken() !== token) {
                return;
            }

            sections.forEach((section) => {
                const option = document.createElement("option");

                option.value = section.id;
                option.textContent = section.name;

                sectionSelect.appendChild(option);
            });

        } catch (error) {
            if (window.sportSpaceAuth?.getToken() === token) {
                sessionMessage.textContent = error.message;
            }
        }
    }


    // Створення нового тренування
    sessionForm.addEventListener("submit", async (event) => {
        event.preventDefault();

        const token = window.sportSpaceAuth?.getToken();

        if (!token) {
            sessionMessage.textContent =
                "Спочатку увійдіть в акаунт.";
            return;
        }

        const sectionId = Number(sectionSelect.value);
        const sessionDate = document.getElementById(
            "adminSessionDate"
        ).value;

        const startTime = document.getElementById(
            "adminStartTime"
        ).value;

        const endTime = document.getElementById(
            "adminEndTime"
        ).value;

        if (!sectionId || !sessionDate || !startTime || !endTime) {
            sessionMessage.textContent =
                "Заповніть усі поля.";
            return;
        }

        if (startTime >= endTime) {
            sessionMessage.textContent =
                "Час завершення має бути пізніше початку.";
            return;
        }

        createSessionButton.disabled = true;
        sessionMessage.textContent =
            "Створюємо тренування...";

        try {
            const response = await fetch(
                "/api/admin/sessions",
                {
                    method: "POST",
                    headers: {
                        "Content-Type": "application/json",
                        "Authorization": `Bearer ${token}`
                    },
                    body: JSON.stringify({
                        section_id: sectionId,
                        session_date: sessionDate,
                        start_time: startTime,
                        end_time: endTime
                    })
                }
            );

            const result = await response.json();

            if (!response.ok) {
                const detail = result.detail;

                throw new Error(
                    typeof detail === "string"
                        ? detail
                        : `Помилка ${response.status}`
                );
            }

            if (window.sportSpaceAuth?.getToken() !== token) {
                return;
            }

            sessionForm.reset();

            sessionMessage.textContent =
                `Тренування №${result.id} успішно створено!`;

            
            // Оновлюємо статистику адміністратора
            await loadAdminDashboard();

            // Безпосередньо перезавантажуємо розклад
            if (typeof window.loadSchedule === "function") {
                await window.loadSchedule();
            }


        } catch (error) {
            if (window.sportSpaceAuth?.getToken() === token) {
                sessionMessage.textContent = error.message;
            }
        } finally {
            createSessionButton.disabled = false;
        }
    });


    // Оновлюємо список секцій після авторизації
    window.addEventListener(
        "sportspace:auth-changed",
        loadAdminSections
    );

    loadAdminSections();

    loadAdminDashboard();
})();
