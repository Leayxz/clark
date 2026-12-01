interface OperationsProtocol {
    today_operations: number
    today_profit: number
    month_operations: number
    month_profit: number
    all_time_operations: number
    all_time_profit: number
    total_balance: number
    total_balance_available: number
    total_balance_exposed: number
}

const SATS = 100_000_000;
type Mode = "usd" | "sats";

function setOperationsLoading(isLoading: boolean): void {
    document.querySelectorAll(".clark-summary-card, .clark-capital").forEach((element) => element.classList.toggle("is-loading", isLoading));
}

class Operations {

    constructor() { this.get_all_period_data(); this.start_listening(); }

    start_listening(): void {}

    async get_all_period_data(): Promise<void> {
        
        setOperationsLoading(true);

        const response = await fetch(`/api/v1/operations`, {method: "GET", credentials: "include"});

        if (response.status === 401) {
            setOperationsLoading(false);
            window.location.href = "/";
            return;
        }

        if (!response.ok) {
            setOperationsLoading(false);
            return;
        }

        const data: OperationsProtocol = await response.json();
        if (!data) {
            setOperationsLoading(false);
            return;
        }

        const todayOperationsEl = document.getElementById("today_operations");
        if (todayOperationsEl) todayOperationsEl.textContent = `${data.today_operations} operações`
        const todayProfitEl = document.getElementById("today_profit");
        if (todayProfitEl) todayProfitEl.textContent = `${data.today_profit} BTC`

        const monthOperationsEl = document.getElementById("month_operations");
        if (monthOperationsEl) monthOperationsEl.textContent = `${data.month_operations} operações`
        const monthProfitEl = document.getElementById("month_profit");
        if (monthProfitEl) monthProfitEl.textContent = `${data.month_profit} BTC`

        const allTimeOperationsEl = document.getElementById("all_time_operations");
        if (allTimeOperationsEl) allTimeOperationsEl.textContent = `${data.all_time_operations} operações`
        const allTimeProfitEl = document.getElementById("all_time_profit");
        if (allTimeProfitEl) allTimeProfitEl.textContent = `${data.all_time_profit} BTC`

        const totalBalanceEl = document.getElementById("total_balance");
        if (totalBalanceEl) totalBalanceEl.textContent = `${data.total_balance} BTC`
        const totalBalanceAvailableEl = document.getElementById("total_balance_available");
        if (totalBalanceAvailableEl) totalBalanceAvailableEl.textContent = `${data.total_balance_available} BTC`
        const totalBalanceExposedEl = document.getElementById("total_balance_exposed");
        if (totalBalanceExposedEl) totalBalanceExposedEl.textContent = `${data.total_balance_exposed} BTC`

        setOperationsLoading(false);
    }
}

class Calculator {

    private mode: Mode = "usd";

    constructor() { this.bind(); this.refresh(); }

    bind(): void {

        const inputs = ["calc_value", "calc_entry", "calc_exit", "calc_leverage", "calc_ops", "calc_fee"];

        inputs.forEach(id => {
            const inputElement = document.getElementById(id);
            if (!inputElement) return;
            inputElement.addEventListener("input", () => this.refresh());
            inputElement.addEventListener("change", () => this.refresh());
        });

        const modeUsdElem = document.getElementById("calc_mode_usd");
        if (modeUsdElem) modeUsdElem.addEventListener("click", () => this.setMode("usd"));
        const modeSatsElem = document.getElementById("calc_mode_sats");
        if (modeSatsElem) modeSatsElem.addEventListener("click", () => this.setMode("sats"));
    }

    private setMode(next: Mode): void {
        if (next === this.mode) return;

        const entry = this.inputNumber("calc_entry");
        const exit = this.inputNumber("calc_exit");
        const quantidadeOperacoes = this.operationCount();
        const satsPerUsd = this.satsPerUsd(entry, exit);
        const value = this.inputNumber("calc_value");

        if (satsPerUsd > 0 && value > 0) {

            if (this.mode === "usd") {
                this.setInput("calc_value", String(Math.floor(value * satsPerUsd) * quantidadeOperacoes))
            }

            else {
                this.setInput("calc_value", (value / quantidadeOperacoes / satsPerUsd).toFixed(2));
            }
        }

        this.mode = next;
        const modeUsdElem = document.getElementById("calc_mode_usd");
        if (modeUsdElem) modeUsdElem.classList.toggle("is-active", next === "usd");
        const modeSatsElem = document.getElementById("calc_mode_sats");
        if (modeSatsElem) modeSatsElem.classList.toggle("is-active", next === "sats");
        this.setText("calc_value_label", next === "usd"
            ? "Quantidade por ordem (USD)"
            : "Quantos sats você quer no total");
        this.refresh();
    }

    private inputNumber(id: string): number {
        const inputElement = document.getElementById(id) as HTMLInputElement | null;
        return inputElement ? parseFloat(inputElement.value) || 0 : 0;
    }

    private setInput(id: string, value: string): void {
        const inputElement = document.getElementById(id) as HTMLInputElement | null;
        if (inputElement) inputElement.value = value;
    }

    private leverage(): number {
        const leverageValue = parseInt((document.getElementById("calc_leverage") as HTMLSelectElement).value);
        return leverageValue > 0 ? leverageValue : 1;
    }

    private operationCount(): number {
        const quantidadeOperacoes = Math.floor(this.inputNumber("calc_ops"));
        return quantidadeOperacoes > 0 ? quantidadeOperacoes : 100;
    }

    private setText(id: string, text: string): void {
        const inputElement = document.getElementById(id);
        if (inputElement) inputElement.textContent = text;
    }

    private formatNumber(value: number, decimals: number = 0): string {
        return value.toLocaleString("pt-BR", {
            minimumFractionDigits: decimals,
            maximumFractionDigits: decimals,
        });
    }

    private satsPerUsd(entry: number, exit: number): number {
        if (entry <= 0 || exit <= 0) return 0;
        return SATS * Math.abs(1 / entry - 1 / exit);
    }
    
    private positionSats(quantity: number, price: number): number {
        return (quantity * SATS) / price;
    }
    
    private grossPnlSats(quantity: number, entry: number, exit: number): number {
        const diff = quantity * SATS * (1 / entry - 1 / exit);
        return diff;
    }
    
    private feeSats(quantity: number, entry: number, exit: number): number {
        const feeRate = this.inputNumber("calc_fee") / 100;
        const open = Math.floor(this.positionSats(quantity, entry) * feeRate);
        const close = Math.floor(this.positionSats(quantity, exit) * feeRate);
        return open + close;
    }
    
    private liquidationPrice(quantity: number, entry: number, marginSats: number): number | null {
        if (quantity <= 0) return null;
        const marginBtc = marginSats / SATS; 
        const inverso = 1 / entry + marginBtc / quantity;
        return inverso > 0 ? 1 / inverso : null;
    }

    refresh(): void {
        const entry = this.inputNumber("calc_entry");
        const exit = this.inputNumber("calc_exit");
        const value = this.inputNumber("calc_value");
        const leverage = this.leverage();
        const quantidadeOperacoes = this.operationCount();

        if (entry <= 0 || exit <= 0 || value <= 0) return;

        const satsPerUsd = this.satsPerUsd(entry, exit);
        if (satsPerUsd <= 0) {
            this.setText("calc_answer", "Preço de entrada e de saída iguais — não há lucro nesse cenário.");
            return;
        }

        let quantity: number;   
        let totalSats: number;  

        if (this.mode === "usd") {
            quantity = value;
            totalSats = Math.floor(quantity * satsPerUsd) * quantidadeOperacoes;
        } else {
            totalSats = value;
            const perOrder = totalSats / quantidadeOperacoes;
            quantity = Math.ceil((perOrder / satsPerUsd) * 100) / 100;
        }

        const perOrder = Math.floor(this.grossPnlSats(quantity, entry, exit));
        const positionSats = this.positionSats(quantity, entry);
        const marginSats = Math.floor(positionSats / leverage);
        const marginUsd = marginSats / SATS * entry;      
        const fees = this.feeSats(quantity, entry, exit);
        const net = perOrder - fees;
        const liquidacaoPrice = this.liquidationPrice(quantity, entry, marginSats);

        this.setText("calc_answer", this.mode === "usd"
            ? `Com ${this.formatNumber(quantity, 2)} USD de quantidade por ordem você faz ${this.formatNumber(perOrder)} sats brutos por ordem — ${this.formatNumber(totalSats)} sats em ${this.formatNumber(quantidadeOperacoes)} operações.`
            : `Para fazer ${this.formatNumber(totalSats)} sats brutos em ${this.formatNumber(quantidadeOperacoes)} operações você precisa de ${this.formatNumber(quantity, 2)} USD de quantidade por ordem (${this.formatNumber(marginUsd, 2)} USD de margem).` +
              (perOrder * quantidadeOperacoes !== totalSats
                  ? ` Com esse arredondamento a meta real fica em ${this.formatNumber(perOrder * quantidadeOperacoes)} sats.`
                  : ""));

        this.setText("calc_ans_quantity", `$${this.formatNumber(quantity, 2)}`);
        this.setText("calc_ans_margin_sats", `${this.formatNumber(marginSats)} sats`);
        this.setText("calc_ans_margin_usd", `$${this.formatNumber(marginUsd, 2)}`);
        this.setText("calc_ans_pnl_order", `${this.formatNumber(perOrder)} sats`);
        this.setText("calc_ans_net_order", `${this.formatNumber(net)} sats`);
        this.setText("calc_ans_liquidation", liquidacaoPrice !== null ? `$${this.formatNumber(liquidacaoPrice, 1)}` : "—");

        
        const root = document.getElementById("calc_answer");
        if (root) {
            root.dataset.quantity = String(quantity);
            root.dataset.totalSats = String(totalSats);
            root.dataset.marginSats = String(marginSats);
            root.dataset.marginUsd = String(marginUsd);
            root.dataset.pnlPerOrder = String(perOrder);
            root.dataset.fees = String(fees);
            root.dataset.netPerOrder = String(net);
        }
    }
}

new Operations();
new Calculator();
