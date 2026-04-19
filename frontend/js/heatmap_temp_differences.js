document.addEventListener("DOMContentLoaded", () => {
    const container = document.getElementById("heatmap-diff-container");
    const year1Input = document.getElementById("diff-year1");
    const year2Input = document.getElementById("diff-year2");
    const btn = document.getElementById("diff-update-btn");
    const API_URL = window.appConfig.API_BASE_URL;

    const showError = (message) => {
        container.innerHTML = `<p class="error-msg" style="color:#d32f2f; font-weight:500;">${message}</p>`;
    };

    const update = async () => {
        const year1 = parseInt(year1Input.value);
        const year2 = parseInt(year2Input.value);

        if (!year1 || !year2) return;

        const url = `${API_URL}/api/heatmap_temp_difference?year1=${year1}&year2=${year2}`;

        try {
            const res = await fetch(url);

            if (!res.ok) {
                const legendImg = document.getElementById("heatmap-diff-legend");
                if (legendImg) legendImg.style.display = "none";
                let errorText = `Failed to load difference heatmap (${year2} - ${year1}).`;

                try {
                    const data = await res.json();
                    if (data && data.error) {
                        errorText = data.error;
                    }
                } catch (e) {
                    const text = await res.text();
                    if (text) errorText = text;
                }

                showError(errorText);
                return;
            }

            // Если всё хорошо — показываем картинку
            const blob = await res.blob();
            const imgUrl = URL.createObjectURL(blob);

            const img = new Image();
            img.className = "heatmap-image";
            img.alt = `Temperature difference (${year2} - ${year1})`;

            img.onload = () => {
                container.innerHTML = "";
                container.appendChild(img);
                URL.revokeObjectURL(imgUrl);
            };

            img.src = imgUrl;

            const legendImg = document.getElementById("heatmap-diff-legend");
            if (legendImg) {
              legendImg.style.display = "block";
            }
            legendImg.src = `${API_URL}/api/heatmap_temp_difference_legend?year1=${year1}&year2=${year2}`;

        } catch (err) {
            showError("Network error. Please check if backend is running.");
            const legendImg = document.getElementById("heatmap-diff-legend");
            if (legendImg) legendImg.style.display = "none";
        }
    };

    btn.addEventListener("click", update);
    // Загрузка при открытии страницы
    update();
});