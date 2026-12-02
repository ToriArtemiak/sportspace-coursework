
const loyaltyPanel = document.getElementById(
    "loyaltyPanel"
);

const loyaltyTier = document.getElementById(
    "loyaltyTier"
);

const loyaltyPoints = document.getElementById(
    "loyaltyPoints"
);

const loyaltyPercent = document.getElementById(
    "loyaltyPercent"
);

const loyaltyStatus = document.getElementById(
    "loyaltyStatus"
);

const loyaltyHistoryList = document.getElementById(
    "loyaltyHistoryList"
);

const loyaltyHistoryStatus = document.getElementById(
    "loyaltyHistoryStatus"
);

// Завантаження бонусної картки
async function loadLoyaltyCard() {
    const token = window.sportSpaceAuth?.getToken();

    if (!token) {
        loyaltyPanel.hidden = true;
        return;
    }

    if (!token) {
    loyaltyPanel.hidden = true;
    loyaltyHistoryList.replaceChildren();
    loyaltyHistoryStatus.textContent = "";
    return;
    }

    loyaltyPanel.hidden = false;
    loyaltyStatus.textContent =
        "Завантаження бонусної картки...";
    
    await loadLoyaltyHistory(token);

    try {
        const response = await fetch("/api/loyalty/me", {
            headers: {
                "Authorization": `Bearer ${token}`
            }
        });

        if (!response.ok) {
            throw new Error(
                `Помилка завантаження: ${response.status}`
            );
        }

        const data = await response.json();

        // Не показуємо дані після виходу з акаунта
        if (window.sportSpaceAuth.getToken() !== token) {
            return;
        }

        const tierNames = {
            standard: "Standard",
            premium: "Premium",
            corporate: "Corporate"
        };

        loyaltyTier.textContent =
            tierNames[data.tier] || data.tier;

        loyaltyPoints.textContent =
            data.points_balance;

        loyaltyPercent.textContent =
            `${data.bonus_percent}%`;

        loyaltyStatus.textContent = "";

    } catch (error) {
        if (window.sportSpaceAuth?.getToken() === token) {
            loyaltyStatus.textContent = error.message;
        }
    }
}


// Оновлення після входу або виходу
window.addEventListener(
    "sportspace:auth-changed",
    loadLoyaltyCard
);


// Оновлення після бронювання або скасування
window.addEventListener(
    "sportspace:bookings-changed",
    loadLoyaltyCard
);


// Завантаження при відкритті сторінки
loadLoyaltyCard();


// Завантаження історії бонусних операцій
async function loadLoyaltyHistory(token) {

    loyaltyHistoryList.replaceChildren();

    loyaltyHistoryStatus.textContent =
        "Завантаження історії...";

    try {
        const response = await fetch(
            "/api/loyalty/me/history",
            {
                headers: {
                    "Authorization": `Bearer ${token}`
                }
            }
        );

        if (!response.ok) {
            throw new Error(
                `Помилка історії: ${response.status}`
            );
        }

        const history = await response.json();

        // Захист від показу даних після виходу
        if (window.sportSpaceAuth.getToken() !== token) {
            return;
        }

        if (history.length === 0) {
            loyaltyHistoryStatus.textContent =
                "Бонусних операцій поки немає.";
            return;
        }

        loyaltyHistoryStatus.textContent = "";

        history.forEach((transaction) => {

            const item = document.createElement("div");
            item.className = "loyalty-history-item";

            const info = document.createElement("div");
            info.className = "loyalty-history-info";

            const title = document.createElement("strong");
            title.textContent = transaction.section_name;

            const description = document.createElement("p");

            const reason = transaction.reason === "earned"
                ? "Нарахування"
                : "Скасування";

            // Час із бази зберігається у UTC
            const rawDate = transaction.created_at;

            const normalizedDate =
                /Z$|[+-]\d{2}:\d{2}$/.test(rawDate)
                    ? rawDate
                    : `${rawDate}Z`;

            const date = new Date(normalizedDate);

            const formattedDate = Number.isNaN(date.getTime())
                ? rawDate
                : date.toLocaleString("uk-UA", {
                    timeZone: "Europe/Kyiv",
                    dateStyle: "short",
                    timeStyle: "short"
                });

            description.textContent =
                `${reason} · ${formattedDate}`;

            info.appendChild(title);
            info.appendChild(description);

            const points = document.createElement("strong");
            points.className = "loyalty-history-points";

            const change = Number(
                transaction.points_change
            );

            points.textContent =
                `${change > 0 ? "+" : ""}${change}`;

            if (change > 0) {
                points.classList.add("history-plus");
            } else if (change < 0) {
                points.classList.add("history-minus");
            }

            item.appendChild(info);
            item.appendChild(points);

            loyaltyHistoryList.appendChild(item);
        });

    } catch (error) {
        if (window.sportSpaceAuth.getToken() === token) {
            loyaltyHistoryStatus.textContent =
                error.message;
        }
    }
}
