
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


// Завантаження бонусної картки
async function loadLoyaltyCard() {
    const token = window.sportSpaceAuth?.getToken();

    if (!token) {
        loyaltyPanel.hidden = true;
        return;
    }

    loyaltyPanel.hidden = false;
    loyaltyStatus.textContent =
        "Завантаження бонусної картки...";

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
