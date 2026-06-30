document.addEventListener("DOMContentLoaded", () => {
    const dateInputs = document.querySelectorAll('input[type="date"]');
    const today = new Date().toISOString().slice(0, 10);

    dateInputs.forEach((input) => {
        if (!input.value && ["data_refeicao", "data_custo"].includes(input.name)) {
            input.value = today;
        }
    });

    const fornecedorSelect = document.querySelector('select[name="fornecedor_id"]');
    const valorContratado = document.querySelector("#valor-contratado");

    if (fornecedorSelect && valorContratado) {
        const atualizarValor = () => {
            const option = fornecedorSelect.selectedOptions[0];
            const valor = Number(option?.dataset.valor || 0);
            valorContratado.textContent = valor.toLocaleString("pt-BR", {
                style: "currency",
                currency: "BRL",
            });
        };

        fornecedorSelect.addEventListener("change", atualizarValor);
        atualizarValor();
    }

    const itensNota = document.querySelector("#itens-nota");
    const adicionarFuncionario = document.querySelector("#adicionar-funcionario");

    if (itensNota && adicionarFuncionario) {
        const atualizarRemocao = () => {
            const rows = itensNota.querySelectorAll(".item-row");
            rows.forEach((row) => {
                const remover = row.querySelector(".remover-funcionario");
                remover.disabled = rows.length === 1;
            });
        };

        adicionarFuncionario.addEventListener("click", () => {
            const primeiraLinha = itensNota.querySelector(".item-row");
            const novaLinha = primeiraLinha.cloneNode(true);
            novaLinha.querySelector('select[name="funcionario_id"]').value = "";
            novaLinha.querySelector('input[name="quantidade"]').value = "1";
            itensNota.appendChild(novaLinha);
            atualizarRemocao();
        });

        itensNota.addEventListener("click", (event) => {
            if (!event.target.classList.contains("remover-funcionario")) {
                return;
            }

            const rows = itensNota.querySelectorAll(".item-row");
            if (rows.length > 1) {
                event.target.closest(".item-row").remove();
            }
            atualizarRemocao();
        });

        atualizarRemocao();
    }

    const chartCanvas = document.querySelector("#report-chart");
    const chartDataScript = document.querySelector("#report-chart-data");

    if (chartCanvas && chartDataScript) {
        const data = JSON.parse(chartDataScript.textContent || "{}");
        renderBarChart(chartCanvas, data);
    }
});

function renderBarChart(canvas, data) {
    const ctx = canvas.getContext("2d");
    const labels = data.labels || [];
    const values = (data.values || []).map(Number);
    const mode = data.mode || "number";
    const rect = canvas.parentElement.getBoundingClientRect();
    const dpr = window.devicePixelRatio || 1;
    const slotWidth = labels.length > 20 ? 36 : 48;
    const chartWidth = Math.max(rect.width, labels.length * slotWidth + 112, 760);

    canvas.style.width = `${chartWidth}px`;
    canvas.style.height = "360px";
    canvas.width = chartWidth * dpr;
    canvas.height = 360 * dpr;
    ctx.scale(dpr, dpr);

    const width = chartWidth;
    const height = canvas.height / dpr;
    const padding = { top: 24, right: 24, bottom: 112, left: 64 };
    const plotWidth = width - padding.left - padding.right;
    const plotHeight = height - padding.top - padding.bottom;
    const maxValue = Math.max(...values, 1);
    const steps = 5;

    ctx.clearRect(0, 0, width, height);
    ctx.fillStyle = "#ffffff";
    ctx.fillRect(0, 0, width, height);
    ctx.strokeStyle = "#d8dee6";
    ctx.fillStyle = "#687586";
    ctx.font = "12px Arial";

    for (let i = 0; i <= steps; i += 1) {
        const y = padding.top + plotHeight - (plotHeight / steps) * i;
        const value = (maxValue / steps) * i;
        ctx.beginPath();
        ctx.moveTo(padding.left, y);
        ctx.lineTo(width - padding.right, y);
        ctx.stroke();
        ctx.fillText(formatChartValue(value, mode), 8, y + 4);
    }

    if (!labels.length) {
        ctx.fillStyle = "#687586";
        ctx.font = "14px Arial";
        ctx.fillText("Sem dados para o periodo selecionado.", padding.left, padding.top + 32);
        return;
    }

    const gap = labels.length > 20 ? 10 : 12;
    const barWidth = Math.max(12, (plotWidth - gap * (labels.length - 1)) / Math.max(labels.length, 1));

    labels.forEach((label, index) => {
        const value = values[index] || 0;
        const barHeight = (value / maxValue) * plotHeight;
        const x = padding.left + index * (barWidth + gap);
        const y = padding.top + plotHeight - barHeight;

        ctx.fillStyle = "#f4a62a";
        ctx.fillRect(x, y, barWidth, barHeight);

        ctx.fillStyle = "#1f2933";
        ctx.font = "11px Arial";
        ctx.textAlign = "center";
        ctx.fillText(formatChartValue(value, mode), x + barWidth / 2, y - 5);

        ctx.save();
        ctx.translate(x + barWidth / 2, padding.top + plotHeight + 8);
        ctx.rotate(-Math.PI / 2);
        ctx.textAlign = "right";
        ctx.fillStyle = "#4b5563";
        ctx.fillText(String(label).slice(0, 28), 0, 4);
        ctx.restore();
    });

    ctx.textAlign = "left";
}

function formatChartValue(value, mode) {
    if (mode === "currency") {
        return Number(value).toLocaleString("pt-BR", {
            style: "currency",
            currency: "BRL",
            minimumFractionDigits: 2,
            maximumFractionDigits: 2,
        });
    }

    return Math.round(value).toLocaleString("pt-BR");
}
