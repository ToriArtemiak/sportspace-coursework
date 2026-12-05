
// Елементи сповіщень
const notificationWidget = document.getElementById(
    "notificationWidget"
);

const notificationBell = document.getElementById(
    "notificationBell"
);

const notificationCount = document.getElementById(
    "notificationCount"
);

const notificationPopover = document.getElementById(
    "notificationPopover"
);

const notificationList = document.getElementById(
    "notificationList"
);

const notificationStatus = document.getElementById(
    "notificationStatus"
);


// Допоміжна функція створення елементів
function makeNotificationElement(tag, text, className = "") {
    const element = document.createElement(tag);
    element.textContent = text;
    element.className = className;
    return element;
}


// Закриття вікна сповіщень
function closeNotificationPopover() {
    notificationPopover.hidden = true;
    notificationBell.setAttribute("aria-expanded", "false");
}


// Завантаження сповіщень із FastAPI
async function loadNotifications() {
    const token = window.sportSpaceAuth?.getToken();

    if (!token) {
        notificationWidget.hidden = true;
        notificationCount.hidden = true;
        notificationList.replaceChildren();
        closeNotificationPopover();
        return;
    }

    notificationWidget.hidden = false;
    notificationStatus.textContent = "Завантаження...";

    try {
        const response = await fetch("/api/notifications", {
            headers: {
                "Authorization": `Bearer ${token}`
            }
        });

        if (!response.ok) {
            throw new Error(`Помилка ${response.status}`);
        }

        const notifications = await response.json();

        // Переконуємося, що користувач не вийшов
        if (window.sportSpaceAuth.getToken() !== token) {
            return;
        }

        notificationList.replaceChildren();

        // Кількість непрочитаних
        const unreadCount = notifications.filter(
            item => !item.is_read
        ).length;

        notificationCount.textContent =
            unreadCount > 99 ? "99+" : unreadCount;

        notificationCount.hidden = unreadCount === 0;

        notificationStatus.textContent =
            notifications.length === 0
                ? "У вас поки немає сповіщень."
                : "";

        // Виводимо всі повідомлення
        notifications.forEach(notification => {
            const item = makeNotificationElement(
                "div",
                "",
                "notification-item"
            );

            if (!notification.is_read) {
                item.classList.add("unread");
            }

            item.appendChild(
                makeNotificationElement(
                    "strong",
                    notification.title
                )
            );

            item.appendChild(
                makeNotificationElement(
                    "p",
                    notification.message
                )
            );

            // У базі час зберігається в UTC
            const raw = notification.created_at;
            const normalized =
                /Z$|[+-]\d{2}:\d{2}$/.test(raw)
                    ? raw
                    : raw + "Z";

            const date = new Date(normalized);

            item.appendChild(
                makeNotificationElement(
                    "small",
                    Number.isNaN(date.getTime())
                        ? raw
                        : date.toLocaleString("uk-UA", {
                            timeZone: "Europe/Kyiv",
                            dateStyle: "short",
                            timeStyle: "short"
                        })
                )
            );

            if (!notification.is_read) {
                const button = makeNotificationElement(
                    "button",
                    "Позначити прочитаним",
                    "notification-read-button"
                );

                button.type = "button";

                button.addEventListener("click", () => {
                    markNotificationRead(
                        notification.id,
                        button
                    );
                });

                item.appendChild(button);
            }

            notificationList.appendChild(item);
        });

    } catch (error) {
        if (window.sportSpaceAuth?.getToken() === token) {
            notificationStatus.textContent = error.message;
        }
    }
}


// Позначення повідомлення прочитаним
async function markNotificationRead(id, button) {
    const token = window.sportSpaceAuth?.getToken();

    if (!token) return;

    button.disabled = true;

    try {
        const response = await fetch(
            `/api/notifications/${id}/read`,
            {
                method: "PATCH",
                headers: {
                    "Authorization": `Bearer ${token}`
                }
            }
        );

        if (!response.ok) {
            throw new Error(`Помилка ${response.status}`);
        }

        await loadNotifications();

    } catch (error) {
        notificationStatus.textContent = error.message;
        button.disabled = false;
    }
}


// Відкриття дзвіночка
notificationBell.addEventListener("click", () => {
    const shouldOpen = notificationPopover.hidden;

    notificationPopover.hidden = !shouldOpen;

    notificationBell.setAttribute(
        "aria-expanded",
        String(shouldOpen)
    );

    if (shouldOpen) {
        loadNotifications();
    }
});


// Закриття при натисканні поза вікном
document.addEventListener("click", event => {
    if (!notificationWidget.contains(event.target)) {
        closeNotificationPopover();
    }
});


// Закриття клавішею Escape
document.addEventListener("keydown", event => {
    if (event.key === "Escape") {
        closeNotificationPopover();
    }
});


// Після входу або виходу
window.addEventListener(
    "sportspace:auth-changed",
    loadNotifications
);


// Після бронювання або скасування
window.addEventListener(
    "sportspace:bookings-changed",
    loadNotifications
);


// Після придбання абонемента
window.addEventListener(
    "sportspace:subscription-purchased",
    loadNotifications
);


// Початкове завантаження
loadNotifications();
