
// Елементи інтерфейсу абонементів
const subscriptionPlans = document.getElementById(
    "subscriptionPlans"
);

const subscriptionsStatus = document.getElementById(
    "subscriptionsStatus"
);

const activeSubscriptionPanel = document.getElementById(
    "activeSubscriptionPanel"
);

const activeSubscriptionCard = document.getElementById(
    "activeSubscriptionCard"
);

const activeSubscriptionStatus = document.getElementById(
    "activeSubscriptionStatus"
);

let plans = [];
let activeSubscription = null;
let activeLoaded = false;
let purchaseInProgress = false;


// Створення безпечних HTML-елементів
function subscriptionElement(tag, text, className = "") {
    const element = document.createElement(tag);
    element.textContent = text;
    element.className = className;
    return element;
}


// Форматування дати з UTC
function subscriptionDate(value) {
    const normalized = /Z$|[+-]\d{2}:\d{2}$/.test(value)
        ? value
        : value + "Z";

    return new Date(normalized).toLocaleDateString(
        "uk-UA",
        {
            timeZone: "Europe/Kyiv",
            day: "2-digit",
            month: "2-digit",
            year: "numeric"
        }
    );
}


// Створення карток тарифів
function renderSubscriptionPlans() {
    subscriptionPlans.replaceChildren();

    const token = window.sportSpaceAuth?.getToken();

    plans.forEach((plan) => {
        const card = subscriptionElement(
            "article",
            "",
            "subscription-card"
        );

        if (plan.code === "active") {
            card.classList.add("featured");
        }

        card.appendChild(
            subscriptionElement("h3", plan.name)
        );

        card.appendChild(
            subscriptionElement(
                "strong",
                `${plan.price_uah} ₴`,
                "subscription-price"
            )
        );

        card.appendChild(
            subscriptionElement(
                "p",
                plan.description,
                "subscription-description"
            )
        );

        const button = subscriptionElement(
            "button",
            "Придбати",
            "subscription-button"
        );

        button.type = "button";

        if (!token) {
            button.textContent = "Увійти, щоб придбати";
        } else if (!activeLoaded || purchaseInProgress) {
            button.textContent = "Перевіряємо...";
            button.disabled = true;
        } else if (activeSubscription) {
            button.textContent = "У вас є активний абонемент";
            button.disabled = true;
        }

        button.addEventListener("click", () => {
            purchaseSubscription(plan.code);
        });

        card.appendChild(button);
        subscriptionPlans.appendChild(card);
    });
}


// Завантаження доступних планів
async function loadSubscriptionPlans() {
    subscriptionsStatus.textContent =
        "Завантаження абонементів...";

    try {
        const response = await fetch(
            "/api/subscriptions/plans"
        );

        if (!response.ok) {
            throw new Error(`Помилка ${response.status}`);
        }

        plans = await response.json();

        renderSubscriptionPlans();

        subscriptionsStatus.textContent =
            plans.length
                ? ""
                : "Доступних абонементів поки немає.";

    } catch (error) {
        subscriptionsStatus.textContent = error.message;
    }
}


// Завантаження активного абонемента
async function loadActiveSubscription() {
    const token = window.sportSpaceAuth?.getToken();

    activeSubscription = null;
    activeLoaded = false;
    activeSubscriptionCard.replaceChildren();

    if (!token) {
        activeSubscriptionPanel.hidden = true;
        activeLoaded = true;
        renderSubscriptionPlans();
        return;
    }

    activeSubscriptionPanel.hidden = false;
    activeSubscriptionStatus.textContent =
        "Перевіряємо абонемент...";

    renderSubscriptionPlans();

    try {
        const response = await fetch(
            "/api/subscriptions/my/active",
            {
                headers: {
                    "Authorization": `Bearer ${token}`
                }
            }
        );

        if (!response.ok) {
            throw new Error(`Помилка ${response.status}`);
        }

        const data = await response.json();

        // Не показуємо дані іншого користувача
        if (window.sportSpaceAuth.getToken() !== token) {
            return;
        }

        activeSubscription = data;
        activeLoaded = true;

        if (!data) {
            activeSubscriptionStatus.textContent =
                "У вас поки немає активного абонемента.";
        } else {
            activeSubscriptionStatus.textContent = "";


        const card = subscriptionElement(
            "div",
            "",
            "active-subscription-card"
        );

        // Верхня частина картки
        const header = subscriptionElement(
            "div", "", "active-subscription-header"
        );

        const info = subscriptionElement("div", "");

        info.appendChild(
            subscriptionElement(
                "p",
                "МІЙ АБОНЕМЕНТ",
                "my-subscription-card-label"
            )
        );

        info.appendChild(
            subscriptionElement("h4", data.plan_name)
        );

        // Вартість праворуч
        const priceBlock = subscriptionElement(
            "div", "", "active-subscription-price-block"
        );

        priceBlock.appendChild(
            subscriptionElement(
                "span"
            )
        );

        priceBlock.appendChild(
            subscriptionElement(
                "strong",
                `${Number(data.price_paid_uah).toLocaleString("uk-UA")} ₴`,
                "active-subscription-price"
            )
        );

        header.appendChild(info);
        header.appendChild(priceBlock);
        card.appendChild(header);

        // Деталі абонемента
        const details = subscriptionElement(
            "div", "", "active-subscription-details"
        );

        details.appendChild(
            subscriptionElement(
                "p",
                `Діє до: ${subscriptionDate(data.ends_at)}`
            )
        );

        const visits = data.remaining_visits === null
            ? "Без обмежень"
            : data.remaining_visits;

        details.appendChild(
            subscriptionElement(
                "p",
                `Залишилося занять: ${visits}`
            )
        );

        details.appendChild(
            subscriptionElement("p", )
        );

        card.appendChild(details);
        activeSubscriptionCard.appendChild(card);

        }

        renderSubscriptionPlans();

    } catch (error) {
        if (window.sportSpaceAuth?.getToken() === token) {
            activeSubscriptionStatus.textContent = error.message;
        }
    }
}


// Демонстраційне придбання абонемента
async function purchaseSubscription(code) {
    const token = window.sportSpaceAuth?.getToken();

    if (!token) {
        window.sportSpaceAuth.openLogin();
        return;
    }

    if (purchaseInProgress || !activeLoaded || activeSubscription) {
        return;
    }

    const selectedPlan = plans.find(plan => plan.code === code);

    if (!selectedPlan) {
        subscriptionsStatus.textContent =
            "Не вдалося знайти обраний абонемент.";
        return;
    }

    const confirmed = window.confirm(
        `Підтвердити демонстраційну оплату?\n\n` +
        `Абонемент: ${selectedPlan.name}\n` +
        `Сума: ${Number(selectedPlan.price_uah).toLocaleString("uk-UA")} ₴\n\n` +
        `Це навчальна імітація. Реальні кошти не списуються.`
    );

    if (!confirmed) {
        return;
    }

    purchaseInProgress = true;
    renderSubscriptionPlans();

    subscriptionsStatus.textContent =
        "Оформлюємо демонстраційне придбання...";

    try {
        const response = await fetch(
            "/api/subscriptions/purchase",
            {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                    "Authorization": `Bearer ${token}`
                },
                body: JSON.stringify({ code })
            }
        );

        if (!response.ok) {
            const errorData = await response.json()
                .catch(() => ({}));

            throw new Error(
                errorData.detail || `Помилка ${response.status}`
            );
        }

        if (window.sportSpaceAuth.getToken() !== token) {
            return;
        }

        await loadActiveSubscription();

        window.dispatchEvent(
            new Event("sportspace:subscription-purchased")
        );

        subscriptionsStatus.textContent =
            "Абонемент успішно активовано!";

    } catch (error) {
        if (window.sportSpaceAuth?.getToken() === token) {
            subscriptionsStatus.textContent = error.message;
            await loadActiveSubscription();
        }
    } finally {
        purchaseInProgress = false;
        renderSubscriptionPlans();
    }
}


// Оновлення після входу або виходу
window.addEventListener(
    "sportspace:auth-changed",
    loadActiveSubscription
);


// Початкове завантаження
loadSubscriptionPlans();
loadActiveSubscription();


// Оновлення абонемента після бронювання або скасування
window.addEventListener(
    "sportspace:bookings-changed",
    loadActiveSubscription
);
