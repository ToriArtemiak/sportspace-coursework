
document.addEventListener("DOMContentLoaded", () => {
    const dialog = document.getElementById("profileDialog");
    const openButton = document.getElementById("openProfileDialog");
    const closeButton = document.getElementById("closeProfileDialog");
    const cancelButton = document.getElementById("cancelProfileDialog");
    const form = document.getElementById("profileForm");
    const status = document.getElementById("profileStatus");
    const saveButton = document.getElementById("profileSaveButton");

    if (!dialog || !form || !openButton) return;

    const nameField = document.getElementById("profileName");
    const emailField = document.getElementById("profileEmail");
    const phoneField = document.getElementById("profilePhone");
    const preferencesField =
        document.getElementById("profilePreferences");

    const photoInput = document.getElementById("profilePhotoInput");
    const photoPreview = document.getElementById("profilePhotoPreview");
    const accountPhoto = document.getElementById("accountPhoto");
    const accountPhotoPlaceholder =
        document.getElementById("accountPhotoPlaceholder");
    const photoPlaceholder = document.getElementById("profilePhotoPlaceholder");
    const photoStatus = document.getElementById("profilePhotoStatus");

    function getToken() {
        return window.sportSpaceAuth?.getToken?.();
    }

    function closeDialog() {
        dialog.close();
    }


    function showProfilePhoto(photoPath) {
        const images = [photoPreview, accountPhoto];
        const placeholders = [
            photoPlaceholder,
            accountPhotoPlaceholder
        ];

        if (!photoPath) {
            images.forEach((img) => {
                if (!img) return;
                img.hidden = true;
                img.removeAttribute("src");
            });

            placeholders.forEach((item) => {
                if (item) item.hidden = false;
            });

            return;
        }

        const separator = photoPath.includes("?") ? "&" : "?";
        const photoUrl = `${photoPath}${separator}v=${Date.now()}`;

        images.forEach((img) => {
            if (!img) return;
            img.src = photoUrl;
            img.hidden = false;
        });

        placeholders.forEach((item) => {
            if (item) item.hidden = true;
        });
    }


    async function loadProfile() {
        status.textContent = "Завантаження профілю...";

        const token = getToken();

        if (!token) {
            status.textContent = "Спочатку увійди в акаунт.";
            return;
        }

        try {
            const response = await fetch("/api/profile/me", {
                headers: {
                    Authorization: `Bearer ${token}`
                }
            });

            if (!response.ok) {
                throw new Error("Не вдалося завантажити профіль.");
            }

            const profile = await response.json();

            nameField.value = profile.full_name || "";
            emailField.value = profile.email || "";
            phoneField.value = profile.phone || "";
            preferencesField.value =
                profile.sports_preferences || "";

            showProfilePhoto(profile.photo_path);

            status.textContent = "";
        } catch (error) {
            status.textContent = error.message;
        }
    }

        // Відображаємо фото після відкриття сторінки
    if (getToken()) {
        loadProfile();
    } else {
        showProfilePhoto(null);
    }

    openButton.addEventListener("click", () => {
        dialog.showModal();
        loadProfile();
    });

    closeButton.addEventListener("click", closeDialog);
    cancelButton.addEventListener("click", closeDialog);

    dialog.addEventListener("click", event => {
        if (event.target === dialog) {
            closeDialog();
        }
    });


    // Завантаження фотографії профілю
    photoInput.addEventListener("change", async () => {
        const file = photoInput.files[0];

        if (!file) return;

        const allowedTypes = [
            "image/jpeg",
            "image/png",
            "image/webp"
        ];

        if (!allowedTypes.includes(file.type)) {
            photoStatus.textContent =
                "Обери JPG, PNG або WEBP.";
            photoInput.value = "";
            return;
        }

        if (file.size > 2 * 1024 * 1024) {
            photoStatus.textContent =
                "Фото має бути меншим за 2 МБ.";
            photoInput.value = "";
            return;
        }

        const token = getToken();

        if (!token) {
            photoStatus.textContent =
                "Спочатку увійди в акаунт.";
            photoInput.value = "";
            return;
        }

        const formData = new FormData();
        formData.append("file", file);

        photoInput.disabled = true;
        photoStatus.textContent = "Завантаження фото...";

        try {
            const response = await fetch("/api/profile/me/photo", {
                method: "POST",
                headers: {
                    Authorization: `Bearer ${token}`
                },
                body: formData
            });

            const result = await response.json();

            if (!response.ok) {
                throw new Error(
                    typeof result.detail === "string"
                        ? result.detail
                        : "Не вдалося завантажити фото."
                );
            }

            showProfilePhoto(result.photo_path);

            photoStatus.textContent =
                "Фотографію успішно збережено!";
        } catch (error) {
            photoStatus.textContent = error.message;
        } finally {
            photoInput.disabled = false;
            photoInput.value = "";
        }
    });

    form.addEventListener("submit", async event => {
        event.preventDefault();

        const token = getToken();

        if (!token) {
            status.textContent = "Спочатку увійди в акаунт.";
            return;
        }

        saveButton.disabled = true;
        status.textContent = "Збереження...";

        try {
            const response = await fetch("/api/profile/me", {
                method: "PATCH",
                headers: {
                    "Content-Type": "application/json",
                    Authorization: `Bearer ${token}`
                },
                body: JSON.stringify({
                    full_name: nameField.value.trim(),
                    email: emailField.value.trim(),
                    phone: phoneField.value.trim(),
                    sports_preferences:
                        preferencesField.value.trim()
                })
            });

            if (!response.ok) {
                const errorData = await response.json();
                throw new Error(
                    typeof errorData.detail === "string"
                        ? errorData.detail
                        : "Не вдалося зберегти зміни."
                );
            }

            status.textContent = "Профіль успішно оновлено!";
        } catch (error) {
            status.textContent = error.message;
        } finally {
            saveButton.disabled = false;
        }
    });
});
