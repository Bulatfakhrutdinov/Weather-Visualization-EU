document.addEventListener('DOMContentLoaded', () => {
    const API_URL = window.appConfig.API_BASE_URL;
    const svg = d3.select('#precipitation-chart');
    const margin = { top: 20, right: 30, bottom: 50, left: 60 };
    const width = +svg.attr('width') - margin.left - margin.right;
    const height = +svg.attr('height') - margin.top - margin.bottom;

    // Находим контейнер, в котором лежит SVG
    const chartContainer = document.getElementById('precipitation-chart').parentElement;

    const g = svg.append('g').attr('transform', `translate(${margin.left},${margin.top})`);

    const x = d3.scaleTime().range([0, width]);
    const y = d3.scaleLinear().range([height, 0]);

    const xAxis = g.append('g').attr('transform', `translate(0,${height})`);
    const yAxis = g.append('g');

    const line = d3.line()
        .x(d => x(new Date(d.date)))
        .y(d => y(d.precipitation));

    g.append('path')
        .attr('class', 'line')
        .attr('fill', 'none')
        .attr('stroke', 'steelblue')
        .attr('stroke-width', 2);

    // Функция для отображения ошибки
    const showError = (country, year) => {
        svg.style('display', 'none'); // Прячем SVG

        // Удаляем старое сообщение, если оно было
        const oldMsg = chartContainer.querySelector('.precipitation-error');
        if (oldMsg) oldMsg.remove();

        // Создаем элемент ошибки
        const errorDiv = document.createElement('div');
        errorDiv.className = 'error-msg precipitation-error';
        errorDiv.style.height = '400px';
        errorDiv.style.display = 'flex';
        errorDiv.style.alignItems = 'center';
        errorDiv.style.justifyContent = 'center';
        errorDiv.textContent = `No precipitation data available for ${country} in ${year}.`;

        chartContainer.appendChild(errorDiv);
    };

    // Функция для очистки ошибки перед новым поиском
    const clearError = () => {
        const oldMsg = chartContainer.querySelector('.precipitation-error');
        if (oldMsg) oldMsg.remove();
        svg.style('display', 'block');
    };

    document.getElementById('load-precipitation').addEventListener('click', async () => {
        const select = document.getElementById('precipitation-country');
        const country = select.value;
        const countryName = select.options[select.selectedIndex]?.text || country;
        const year = document.getElementById('precipitation-year').value;

        clearError(); // Убираем старые ошибки при новом клике

        try {
            const res = await axios.get(`${API_URL}/api/precipitation`, {
                params: { country, year }
            });
            const raw = res.data;

            // Проверка на пустой объект или ошибку в данных
            if (!raw || Object.keys(raw).length === 0) {
                showError(countryName, year);
                return;
            }

            // Преобразуем в массив
            const data = Object.entries(raw).map(([date, obj]) => ({
                date,
                precipitation: obj.precipitation
            })).sort((a, b) => new Date(a.date) - new Date(b.date));

            if (data.length === 0) {
                showError(countryName, year);
                return;
            }

            // Если данные есть, рисуем график
            x.domain(d3.extent(data, d => new Date(d.date)));
            y.domain([0, d3.max(data, d => d.precipitation)]);

            xAxis.call(d3.axisBottom(x).ticks(12).tickFormat(d3.timeFormat('%b')));
            yAxis.call(d3.axisLeft(y));

            g.select('.line')
                .datum(data)
                .transition()
                .duration(1000)
                .attr('d', line);

        } catch (err) {
            console.error('Error loading precipitation data:', err);
            showError(countryName, year);
        }
    });

    // --- FIX: заполняем dropdown полными названиями ---
    Promise.all([
        axios.get(`${API_URL}/api/country_names`),
        axios.get(`${API_URL}/api/countries`)
    ])
    .then(([namesRes, codesRes]) => {
        const namesMap = namesRes.data || {};
        const codes = codesRes.data || [];

        const select = document.getElementById('precipitation-country');
        select.innerHTML = '';

        codes.forEach(code => {
            const option = document.createElement('option');
            option.value = code; // код остаётся кодом (для API)
            option.textContent = namesMap[code] || code; // отображаем полное имя
            select.appendChild(option);
        });

        const preferred = 'AM';
        const hasPreferred = Array.from(select.options).some(o => o.value === preferred);

        if (hasPreferred) {
            select.value = preferred;
        } else {
            const firstValid = Array.from(select.options).find(o => o.value && o.value !== '').value;
            if (firstValid) select.value = firstValid;
        }

        document.getElementById('load-precipitation').click();
    })
    .catch(err => {
        console.error('Error loading precipitation countries:', err);
    });
});