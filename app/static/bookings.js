
const scheduleList = document.getElementById("scheduleList");
const scheduleStatus = document.getElementById("scheduleStatus");

const myBookingsList = document.getElementById("myBookingsList");
const myBookingsStatus = document.getElementById("myBookingsStatus");

let bookedSessionIds = new Set();


// Створення HTML-елементів
function makeElement(tag, text = "", className = "") {
    const element = document.createElement(tag);
    element.textContent = text;
    element.className = className;
    return element;
}


// Форматування дати
function formatDate(date, start, end) {
    const [year, month, day] = date.split("-");

    return `${day}.${month}.${year} · ` +
        `${start.slice(0, 5)}–${end.slice(0, 5)}`;
}


// Отримання повідомлення про помилку
async function readApiError(response) {
    if (response.status === 401) {
        return "Авторизація завершилася. Увійдіть повторно.";
    }

    const data = await response.json().catch(() => null);

    const messages = {
        "No available places": "Вільних місць більше немає.",
        "You have already booked this session":
            "Ви вже забронювали це заняття.",
        "This training session has already started":
            "Заняття вже розпочалося.",
        "Booking is already cancelled":
            "Бронювання вже скасоване.",
        "Booking not found": "Бронювання не знайдено."
    };

    return messages[data?.detail] ||
        (typeof data?.detail === "string"
            ? data.detail
            : `Помилка ${response.status}`);
}


// Створення картки тренування
function createScheduleCard(session) {
    const card = makeElement("article", "", "schedule-card");

    card.appendChild(
        makeElement("span", session.sport_type, "schedule-category")
    );

    card.appendChild(
        makeElement("h3", session.section_name)
    );

    card.appendChild(
        makeElement(
            "p",
            formatDate(
                session.session_date,
                session.start_time,
                session.end_time
            ),
            "schedule-detail"
        )
    );

    card.appendChild(
        makeElement(
            "p",
            `Тренер: ${session.trainer_name}`,
            "schedule-detail"
        )
    );

    card.appendChild(
        makeElement(
            "p",
            `Зал: ${session.hall_name}`,
            "schedule-detail"
        )
    );

    card.appendChild(
        makeElement(
            "p",
            `Вільних місць: ${session.available_places}`,
            "schedule-detail"
        )
    );

    const footer = makeElement("div", "", "schedule-footer");

    footer.appendChild(
        makeElement(
            "strong",
            `${session.price_uah} ₴`,
            "schedule-price"
        )
    );

    const button = makeElement(
        "button",
        "Забронювати",
        "booking-button"
    );

    button.type = "button";

    if (bookedSessionIds.has(session.id)) {
        button.textContent = "Вже заброньовано";
        button.disabled = true;

    } else if (session.available_places <= 0) {
        button.textContent = "Немає місць";
        button.disabled = true;

    } else {
        button.addEventListener("click", () => {
            bookSession(session.id, button);
        });
    }

    footer.appendChild(button);
    card.appendChild(footer);

    return card;
}


// Завантаження розкладу з FastAPI
async function loadSchedule() {
    scheduleStatus.textContent = "Завантаження розкладу...";
    scheduleList.replaceChildren();

    try {
        const response = await fetch("/api/schedule");

        if (!response.ok) {
            throw new Error(await readApiError(response));
        }

        const sessions = await response.json();

        if (sessions.length === 0) {
            scheduleStatus.textContent =
                "Майбутніх тренувань поки немає.";
            return;
        }

        sessions.forEach((session) => {
            scheduleList.appendChild(
                createScheduleCard(session)
            );
        });

        scheduleStatus.textContent =
            `Доступних тренувань у розкладі: ${sessions.length}`;

    } catch (error) {
        scheduleStatus.textContent = error.message;
    }
}


// Завантаження власних бронювань
async function loadMyBookings() {
    const token = window.sportSpaceAuth.getToken();

    myBookingsList.replaceChildren();
    bookedSessionIds = new Set();

    if (!token) {
        myBookingsStatus.textContent =
            "Увійдіть, щоб переглянути бронювання.";
        return;
    }

    myBookingsStatus.textContent =
        "Завантаження бронювань...";

    try {
        const response = await fetch("/api/bookings/my", {
            headers: {
                "Authorization": `Bearer ${token}`
            }
        });

        if (!response.ok) {
            throw new Error(await readApiError(response));
        }

        const bookings = await response.json();

        // Не показуємо дані після виходу з акаунта
        if (window.sportSpaceAuth.getToken() !== token) {
            return;
        }

        bookedSessionIds = new Set(
            bookings
                .filter((booking) => booking.status === "confirmed")
                .map((booking) => booking.training_session_id)
        );

        if (bookings.length === 0) {
            myBookingsStatus.textContent =
                "У вас поки немає бронювань.";
            return;
        }

        bookings.forEach((booking) => {
            myBookingsList.appendChild(
                createMyBookingCard(booking)
            );
        });

        myBookingsStatus.textContent =
            `Усього бронювань: ${bookings.length}`;

    } catch (error) {
        myBookingsStatus.textContent = error.message;
    }
}


// Картка бронювання в особистому кабінеті
function createMyBookingCard(booking) {
    const card = makeElement(
        "article",
        "",
        "my-booking-card"
    );

    const info = makeElement("div");

    info.appendChild(
        makeElement("h4", booking.section_name)
    );

    info.appendChild(
        makeElement(
            "p",
            formatDate(
                booking.session_date,
                booking.start_time,
                booking.end_time
            )
        )
    );

    info.appendChild(
        makeElement("p", `${booking.price_uah} ₴`)
    );

    const isConfirmed = booking.status === "confirmed";

    info.appendChild(
        makeElement(
            "p",
            isConfirmed ? "Підтверджено" : "Скасовано",
            isConfirmed
                ? "booking-confirmed"
                : "booking-cancelled"
        )
    );

    card.appendChild(info);

    if (isConfirmed) {
        const button = makeElement(
            "button",
            "Скасувати бронювання",
            "cancel-booking-button"
        );

        button.type = "button";

        button.addEventListener("click", () => {
            cancelBooking(booking.id, button);
        });

        card.appendChild(button);
    }

    return card;
}


// Оновлення розкладу та бронювань
async function refreshBookingData() {
    await loadMyBookings();
    await loadSchedule();
}


// Створення бронювання
async function bookSession(sessionId, button) {
    const token = window.sportSpaceAuth.getToken();

    if (!token) {
        scheduleStatus.textContent =
            "Спочатку увійдіть в акаунт.";
        window.sportSpaceAuth.openLogin();
        return;
    }

    button.disabled = true;
    scheduleStatus.textContent = "Створення бронювання...";

    try {
        const response = await fetch("/api/bookings", {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
                "Authorization": `Bearer ${token}`
            },
            body: JSON.stringify({
                training_session_id: sessionId
            })
        });

        if (!response.ok) {
            throw new Error(await readApiError(response));
        }

        await refreshBookingData();

        window.dispatchEvent(
            new Event("sportspace:bookings-changed")
        );

        scheduleStatus.textContent =
            "Місце успішно заброньовано!";

    } catch (error) {
        scheduleStatus.textContent = error.message;
        button.disabled = false;
    }
}


// Скасування бронювання
async function cancelBooking(bookingId, button) {
    const token = window.sportSpaceAuth.getToken();

    if (!token) {
        myBookingsStatus.textContent =
            "Для скасування увійдіть повторно.";
        return;
    }

    button.disabled = true;
    myBookingsStatus.textContent =
        "Скасування бронювання...";

    try {
        const response = await fetch(
            `/api/bookings/${bookingId}`,
            {
                method: "DELETE",
                headers: {
                    "Authorization": `Bearer ${token}`
                }
            }
        );

        if (!response.ok) {
            throw new Error(await readApiError(response));
        }

        await refreshBookingData();

        window.dispatchEvent(
            new Event("sportspace:bookings-changed")
        );

        myBookingsStatus.textContent =
            "Бронювання успішно скасовано.";

    } catch (error) {
        myBookingsStatus.textContent = error.message;
        button.disabled = false;
    }
}


// Реакція на вхід або вихід користувача
window.addEventListener(
    "sportspace:auth-changed",
    refreshBookingData
);


// Початкове завантаження
refreshBookingData();

// Оновлення розкладу після дій адміністратора
window.addEventListener(
    "sportspace:schedule-changed",
    loadSchedule
);