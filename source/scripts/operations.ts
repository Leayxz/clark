interface CalculatorInputs {
    entry: number
    exit: number
    value: number
    leverage: number
    quantity: number
}

interface CalculatorResults {
    sats_per_usd: number
    quantity_usd: number
    total_sats: number
    per_order: number
    position_sats: number
    margin_sats: number
    margin_usd: number
    fees: number
    net: number
    liquidation_price: number | null
}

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

class Operations {
    constructor() { this.get_all_period_data(); }

    async get_all_period_data(): Promise<void> {
        const data = await this.fetch_operations_overview();
        if (!data) return;
        this.render_operations_overview(data);
    }

    private async fetch_operations_overview(): Promise<OperationsProtocol | null> {
        set_operations_loading(true);

        try {
            const response = await fetch(`/api/v1/operations`, { method: "GET", credentials: "include" });
            if (response.status === 401) { window.location.href = "/"; return null; }
            if (!response.ok) return null;

            const data: OperationsProtocol = await response.json();
            return data ?? null;
        }

        finally {
            set_operations_loading(false);
        }
    }

    private render_operations_overview(data: OperationsProtocol): void {
        this.render_summary(data);
        this.render_capital(data);
    }

    private render_summary(data: OperationsProtocol): void {
        set_element_text("today_operations", `${data.today_operations} operações`);
        set_element_text("today_profit", `${data.today_profit} BTC`);
        set_element_text("month_operations", `${data.month_operations} operações`);
        set_element_text("month_profit", `${data.month_profit} BTC`);
        set_element_text("all_time_operations", `${data.all_time_operations} operações`);
        set_element_text("all_time_profit", `${data.all_time_profit} BTC`);
    }

    private render_capital(data: OperationsProtocol): void {
        set_element_text("total_balance", `${data.total_balance} BTC`);
        set_element_text("total_balance_available", `${data.total_balance_available} BTC`);
        set_element_text("total_balance_exposed", `${data.total_balance_exposed} BTC`);
    }
}

class Calculator {

    private mode: Mode = "usd"

    constructor() { this.bind(); this.refresh(); }

    bind(): void {
        this.bind_input_listeners();
        this.bind_mode_listeners();
    }

    refresh(): void {
        const inputs = this.read_calculator_inputs();
        if (!this.are_calculator_inputs_valid(inputs)) return;
        const sats_per_usd = this.sats_per_usd(inputs.entry, inputs.exit);

        if (sats_per_usd <= 0) {
            set_element_text("calc_display_answer", "Preço de entrada e de saída iguais — não há lucro nesse cenário.");
            return;
        }

        const results = this.calculate_calculator_results(inputs, sats_per_usd);
        this.render_calculator_results(inputs, results);
    }

    private bind_input_listeners(): void {
        const input_ids = ["calc_value", "calc_entry", "calc_exit", "calc_leverage", "calc_number_of_operations", "calc_fee"];
        input_ids.forEach(id => this.bind_input_listener(id));
    }

    private bind_input_listener(id: string): void {
        const element = document.getElementById(id);
        if (!element) return;
        element.addEventListener("input", () => this.refresh());
        element.addEventListener("change", () => this.refresh());
    }

    private bind_mode_listeners(): void {
        this.bind_mode_button("calc_mode_usd", "usd");
        this.bind_mode_button("calc_mode_sats", "sats");
    }

    private bind_mode_button(id: string, mode: Mode): void {
        const element = document.getElementById(id);
        if (element) element.addEventListener("click", () => this.set_mode(mode));
    }

    private set_mode(next: Mode): void {
        if (next === this.mode) return;
        this.convert_input_value_for_mode(next);
        this.mode = next;
        this.update_mode_toggle_ui();
        this.update_value_label();
        this.refresh();
    }

    private convert_input_value_for_mode(next: Mode): void {
        const entry = this.input_number("calc_entry");
        const exit = this.input_number("calc_exit");
        const quantity = this.operation_count();
        const sats_per_usd = this.sats_per_usd(entry, exit);
        const value = this.input_number("calc_value");
        const converted = this.compute_converted_value(this.mode, next, quantity, sats_per_usd, value);
        if (converted !== null) this.set_input("calc_value", converted);
    }

    private compute_converted_value(from: Mode, to: Mode, quantity: number, sats_per_usd: number, value: number): string | null {
        if (sats_per_usd <= 0 || value <= 0) return null;
        if (from === "usd") return String(Math.floor(value * sats_per_usd) * quantity);
        return (value / quantity / sats_per_usd).toFixed(2);
    }

    private update_mode_toggle_ui(): void {
        this.toggle_mode_button("calc_mode_usd", this.mode === "usd");
        this.toggle_mode_button("calc_mode_sats", this.mode === "sats");
    }

    private toggle_mode_button(id: string, is_active: boolean): void {
        const element = document.getElementById(id);
        if (element) element.classList.toggle("is-active", is_active);
    }

    private update_value_label(): void {
        const text = this.mode === "usd" ? "Quantidade por ordem (USD)" : "Quantos sats você quer no total";
        set_element_text("calc_value_label", text);
    }

    private input_number(id: string): number {
        const input_element = document.getElementById(id) as HTMLInputElement | null;
        return input_element ? parseFloat(input_element.value) || 0 : 0;
    }

    private set_input(id: string, value: string): void {
        const input_element = document.getElementById(id) as HTMLInputElement | null;
        if (input_element) input_element.value = value;
    }

    private leverage(): number {
        const leverage_value = parseInt((document.getElementById("calc_leverage") as HTMLSelectElement).value);
        return leverage_value > 0 ? leverage_value : 1;
    }

    private operation_count(): number {
        const quantidade_operacoes = Math.floor(this.input_number("calc_number_of_operations"));
        return quantidade_operacoes > 0 ? quantidade_operacoes : 100;
    }

    private format_number(value: number, decimals: number = 0): string {
        return value.toLocaleString("pt-BR", {
            minimumFractionDigits: decimals,
            maximumFractionDigits: decimals,
        });
    }

    private sats_per_usd(entry: number, exit: number): number {
        if (entry <= 0 || exit <= 0) return 0;
        return SATS * Math.abs(1 / entry - 1 / exit);
    }

    private position_sats(quantity: number, price: number): number {
        return (quantity * SATS) / price;
    }

    private gross_pnl_sats(quantity: number, entry: number, exit: number): number {
        return quantity * SATS * (1 / entry - 1 / exit);
    }

    private fee_sats(quantity: number, entry: number, exit: number): number {
        const fee_rate = this.input_number("calc_fee") / 100;
        const open = Math.floor(this.position_sats(quantity, entry) * fee_rate);
        const close = Math.floor(this.position_sats(quantity, exit) * fee_rate);
        return open + close;
    }

    private liquidation_price(quantity: number, entry: number, margin_sats: number): number | null {
        if (quantity <= 0) return null;
        const margin_btc = margin_sats / SATS;
        const inverso = 1 / entry + margin_btc / quantity;
        return inverso > 0 ? 1 / inverso : null;
    }

    private read_calculator_inputs(): CalculatorInputs {
        return {
            entry: this.input_number("calc_entry"),
            exit: this.input_number("calc_exit"),
            value: this.input_number("calc_value"),
            leverage: this.leverage(),
            quantity: this.operation_count(),
        };
    }

    private are_calculator_inputs_valid(inputs: CalculatorInputs): boolean {
        return inputs.entry > 0 && inputs.exit > 0 && inputs.value > 0;
    }

    private calculate_calculator_results(inputs: CalculatorInputs, sats_per_usd: number): CalculatorResults {
        const { quantity_usd, total_sats } = this.compute_quantity_and_total_sats(inputs, sats_per_usd);
        const per_order = Math.floor(this.gross_pnl_sats(quantity_usd, inputs.entry, inputs.exit));
        const position_sats = this.position_sats(quantity_usd, inputs.entry);
        const margin_sats = Math.floor(position_sats / inputs.leverage);
        const margin_usd = margin_sats / SATS * inputs.entry;
        const fees = this.fee_sats(quantity_usd, inputs.entry, inputs.exit);
        const net = per_order - fees;
        const liquidation_price = this.liquidation_price(quantity_usd, inputs.entry, margin_sats);

        return {
            sats_per_usd,
            quantity_usd,
            total_sats,
            per_order,
            position_sats,
            margin_sats,
            margin_usd,
            fees,
            net,
            liquidation_price,
        };
    }

    private compute_quantity_and_total_sats(inputs: CalculatorInputs, sats_per_usd: number): { quantity_usd: number; total_sats: number } {
        if (this.mode === "usd") {
            const quantity_usd = inputs.value;
            const total_sats = Math.floor(quantity_usd * sats_per_usd) * inputs.quantity;
            return { quantity_usd, total_sats };
        }

        const total_sats = inputs.value;
        const per_order = total_sats / inputs.quantity;
        const quantity_usd = Math.ceil((per_order / sats_per_usd) * 100) / 100;
        return { quantity_usd, total_sats };
    }

    private render_calculator_results(inputs: CalculatorInputs, results: CalculatorResults): void {
        this.render_main_answer(inputs, results);
        this.render_answer_grid(results);
        this.persist_dataset(inputs, results);
    }

    private render_main_answer(inputs: CalculatorInputs, results: CalculatorResults): void {
        const answer = this.mode === "usd"
            ? `Com ${this.format_number(results.quantity_usd, 2)} USD de quantidade por ordem você faz ${this.format_number(results.per_order)} sats brutos por ordem — ${this.format_number(results.total_sats)} sats em ${this.format_number(inputs.quantity)} operações.`
            : `Para fazer ${this.format_number(results.total_sats)} sats brutos em ${this.format_number(inputs.quantity)} operações você precisa de ${this.format_number(results.quantity_usd, 2)} USD de quantidade por ordem (${this.format_number(results.margin_usd, 2)} USD de margem).` +
              (results.per_order * inputs.quantity !== results.total_sats
                  ? ` Com esse arredondamento a meta real fica em ${this.format_number(results.per_order * inputs.quantity)} sats.`
                  : "");
        set_element_text("calc_display_answer", answer);
    }

    private render_answer_grid(results: CalculatorResults): void {
        set_element_text("calc_result_quantity", `$${this.format_number(results.quantity_usd, 2)}`);
        set_element_text("calc_result_margin_sats", `${this.format_number(results.margin_sats)} sats`);
        set_element_text("calc_result_margin_usd", `$${this.format_number(results.margin_usd, 2)}`);
        set_element_text("calc_result_pnl_order", `${this.format_number(results.per_order)} sats`);
        set_element_text("calc_result_net_order", `${this.format_number(results.net)} sats`);
        set_element_text("calc_result_liquidation", results.liquidation_price !== null ? `$${this.format_number(results.liquidation_price, 1)}` : "—");
    }

    private persist_dataset(inputs: CalculatorInputs, results: CalculatorResults): void {
        const root = document.getElementById("calc_display_answer");
        if (!root) return;
        root.dataset.quantity = String(results.quantity_usd);
        root.dataset.total_sats = String(results.total_sats);
        root.dataset.margin_sats = String(results.margin_sats);
        root.dataset.margin_usd = String(results.margin_usd);
        root.dataset.pnl_per_order = String(results.per_order);
        root.dataset.fees = String(results.fees);
        root.dataset.net_per_order = String(results.net);
    }
}

function set_operations_loading(is_loading: boolean): void {
    document.querySelectorAll(".clark-summary-card, .clark-capital, .clark-calculator").forEach((element) => element.classList.toggle("is-loading", is_loading));
}

function set_element_text(id: string, text: string): void {
    const element = document.getElementById(id);
    if (element) element.textContent = text;
}

new Operations();
new Calculator();
