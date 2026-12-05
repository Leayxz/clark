interface OperationRecord {
    tipo: string;
    profit: number | null;
    closed_at: string | null;
}

interface OverviewData {
    btc_usd_price: number;
    total_patrimony: number;
    total_margin_exposed: number;
    open_orders: number;
    goal_target: number;
    all_time_profit: number;
    last_month_profit: number;
    last_operations: OperationRecord[];
}

interface PeriodOverviewData {
    btc_usd_price: number;
    total_profit: number;
    total_operations: number;
    total_fees: number;
}

type PeriodType = "today" | "month" | "all_time";

class Dashboard {

    constructor() {
        this.loadInitialData();
        this.startListening();
    }

    async loadInitialData(): Promise<void> {
        await Promise.all([
            this.loadDashboardOverview(),
            this.loadPeriodOverview("today"),
        ]);
    }

    startListening(): void {
        document.getElementById("info_today")?.addEventListener("click", () => {
            this.loadPeriodOverview("today");
        });
        document.getElementById("info_month")?.addEventListener("click", () => {
            this.loadPeriodOverview("month");
        });
        document.getElementById("info_all_time")?.addEventListener("click", () => {
            this.loadPeriodOverview("all_time");
        });
    }

    async loadPeriodOverview(period: PeriodType): Promise<void> {
        try {
            const response = await fetch(
                `/api/v1/dashboard/period?period=${period}`,
                { method: "GET", credentials: "include" }
            );
            if (response.status === 401) {
                this.redirectToLogin();
                return;
            }

            const data: PeriodOverviewData = await response.json();
            this.renderPeriodOverview(data, period);
        } catch {
            this.showNotAvailable();
        } finally {
            this.removeLoadingState();
        }
    }

    async loadDashboardOverview(): Promise<void> {
        try {
            const response = await fetch("/api/v1/dashboard", {
                method: "GET",
                credentials: "include",
            });
            if (response.status === 401) {
                this.redirectToLogin();
                return;
            }

            const data: OverviewData = await response.json();
            this.renderDashboardOverview(data);
        } catch {
            this.showNotAvailable();
        } finally {
            this.removeLoadingState();
        }
    }

    private redirectToLogin(): void {
        window.location.href = "/";
    }

    private removeLoadingState(): void {
        document.querySelectorAll(".is-loading").forEach((element) => {
            element.classList.remove("is-loading");
        });
    }

    private showNotAvailable(): void {
        this.setAllOverviewFieldsToNotAvailable();
        this.resetGoalProgressBar();
    }

    private setAllOverviewFieldsToNotAvailable(): void {
        const fieldIds = [
            "total_patrimony", "usd_patrimony",
            "resultado_acumulado", "resultado_acumulado_usd",
            "goal_target", "current_goal_state", "goal_remaining",
            "total_operations", "open_orders", "total_fees", "total_fees_usd",
            "total_margin_used", "total_margin_used_usd",
        ];
        fieldIds.forEach((fieldId) => {
            const element = document.getElementById(fieldId);
            if (element) {
                element.textContent = "N/A";
            }
        });
    }

    private resetGoalProgressBar(): void {
        const bar = document.getElementById("goal_progress_bar");
        if (bar) {
            bar.style.width = "0%";
        }
    }

    private renderPeriodOverview(data: PeriodOverviewData, period: PeriodType): void {
        this.renderPeriodOverviewButtons(period);
        this.renderPeriodOverviewValues(data);
    }

    private renderPeriodOverviewButtons(period: PeriodType): void {
        this.setButtonActive("info_today", period === "today");
        this.setButtonActive("info_month", period === "month");
        this.setButtonActive("info_all_time", period === "all_time");
    }

    private renderPeriodOverviewValues(data: PeriodOverviewData): void {
        this.setFieldText("total_operations", String(data.total_operations));
        this.setFieldText("total_fees", `丰 ${data.total_fees}`);
        this.setFieldText("total_fees_usd", this.formatUsdFromSatoshis(data.total_fees, data.btc_usd_price));
        this.setFieldText("resultado_acumulado_usd", this.formatUsdFromSatoshis(data.total_profit, data.btc_usd_price));
        this.setFieldText("resultado_acumulado", this.formatProfitSats(data.total_profit));
    }

    private setButtonActive(elementId: string, isActive: boolean): void {
        const element = document.getElementById(elementId);
        if (element) {
            element.classList.toggle("active", isActive);
        }
    }

    private setFieldText(elementId: string, text: string): void {
        const element = document.getElementById(elementId);
        if (element) {
            element.textContent = text;
        }
    }

    private formatProfitSats(profit: number): string {
        if (profit) {
            return this.formatNumberWithSatsSuffix(profit);
        }
        return `丰 ${profit.toFixed(5)}`;
    }

    private formatNumberWithSatsSuffix(value: number): string {
        const format = new Intl.NumberFormat("en-US", { maximumFractionDigits: 8 });
        return `丰 ${format.format(value)} Sats`;
    }

    private formatUsdFromSatoshis(satoshis: number, btcPrice: number): string {
        const usd = (satoshis / 100_000_000) * btcPrice;
        return `$${usd.toFixed(2)}`;
    }

    private renderDashboardOverview(data: OverviewData): void {
        this.renderPatrimony(data);
        this.renderMarginExposed(data);
        this.renderOpenOrders(data);
        this.renderGoal(data);
        this.renderOperationsList(data);
    }

    private renderPatrimony(data: OverviewData): void {
        this.setFieldText("total_patrimony", `丰 ${data.total_patrimony} Sats`);
        this.setFieldText("usd_patrimony", this.formatUsdFromSatoshis(data.total_patrimony, data.btc_usd_price));
    }

    private renderMarginExposed(data: OverviewData): void {
        this.setFieldText("total_margin_used", `丰 ${data.total_margin_exposed}`);
        this.setFieldText("total_margin_used_usd", this.formatUsdFromSatoshis(data.total_margin_exposed, data.btc_usd_price));
    }

    private renderOpenOrders(data: OverviewData): void {
        this.setFieldText("open_orders", String(data.open_orders));
    }

    private renderGoal(data: OverviewData): void {
        this.renderGoalTargetAndState(data);
        this.renderGoalProgress(data);
    }

    private renderGoalTargetAndState(data: OverviewData): void {
        this.setFieldText("goal_target", `${this.formatSatoshis(data.goal_target)} Sats`);
        this.setFieldText("current_goal_state", `+${data.all_time_profit} Sats`);
    }

    private renderGoalProgress(data: OverviewData): void {
        const progressPercent = Math.max((data.all_time_profit / data.goal_target) * 100, 0);
        this.setFieldText("goal_progress_bar", `${progressPercent}%`);
        this.setFieldText("goal_remaining", `· ${Math.abs(data.all_time_profit - data.goal_target)} sats restantes`);
    }

    private formatSatoshis(value: number): string {
        const format = new Intl.NumberFormat("en-US", { maximumFractionDigits: 8 });
        return format.format(value);
    }

    private renderOperationsList(data: OverviewData): void {
        const container = this.getOperationsContainer();
        const template = this.getOperationTemplate();
        if (!container || !template) return;

        container.replaceChildren();

        for (const operation of data.last_operations) {
            const row = this.createOperationRow(operation, template);
            container.appendChild(row);
        }
    }

    private getOperationsContainer(): HTMLElement | null {
        return document.getElementById("last_operations");
    }

    private getOperationTemplate(): HTMLTemplateElement | null {
        const element = document.getElementById("op-template");
        if (!(element instanceof HTMLTemplateElement)) return null;
        return element;
    }

    private createOperationRow(operation: OperationRecord, template: HTMLTemplateElement): HTMLElement {
        const row = template.content.firstElementChild;
        if (!(row instanceof HTMLElement)) {
            throw new Error("Operation template row is not an HTMLElement");
        }
        return this.cloneAndFillRow(row, operation);
    }

    private cloneAndFillRow(row: HTMLElement, operation: OperationRecord): HTMLElement {
        const clone = row.cloneNode(true);
        if (!(clone instanceof HTMLElement)) {
            throw new Error("Cloned row is not an HTMLElement");
        }
        this.fillOperationRow(clone, operation);
        return clone;
    }

    private fillOperationRow(row: HTMLElement, operation: OperationRecord): void {
        const side = this.determineOperationSide(operation);
        const icon = row.querySelector(".clark-op-icon");
        const type = row.querySelector(".clark-op-type");
        const time = row.querySelector(".clark-op-time");
        const result = row.querySelector(".clark-op-result");
        if (!icon || !type || !time || !result) {
            throw new Error("Operation row is missing required child elements");
        }
        const operationSide = side as "buy" | "sell";
        icon.classList.add(operationSide);
        type.classList.add(operationSide);
        type.textContent = this.isBuyOperation(operation) ? "Compra" : "Venda";
        time.textContent = operation.closed_at ?? "";
        this.setResultText(result, operation.profit);
    }

    private determineOperationSide(operation: OperationRecord): "buy" | "sell" {
        return this.isBuyOperation(operation) ? "buy" : "sell";
    }

    private isBuyOperation(operation: OperationRecord): boolean {
        return String(operation.tipo).toUpperCase().includes("COMPRA");
    }

    private setResultText(result: Element, profit: number | null): void {
        const value = profit ?? 0;
        const isPositive = value >= 0;
        result.textContent = isPositive
            ? `+ ${value} Sats`
            : `− ${Math.abs(value)}`;
        if (isPositive) {
            result.classList.add("clark-positive");
        } else {
            result.classList.add("clark-negative");
        }
    }
}


class LogOut {
    constructor() {
        this.startListening();
    }

    startListening(): void {
        document.getElementById("button_logout")?.addEventListener("click", async () => {
            await this.logoutUser();
        });
    }

    async logoutUser(): Promise<void> {
        const csrf = this.getCsrfToken();
        if (!csrf) { return; }
        await fetch("/api/v1/logout", {method: "POST", credentials: "include", headers: { "content-type": "application/json", "x-csrftoken": csrf.value}});
        window.location.href = "/";
    }

    private getCsrfToken(): HTMLInputElement | null {
        return document.querySelector("[name=csrfmiddlewaretoken]") as HTMLInputElement;
    }
}


class GoalModal {
    constructor(dashboard: Dashboard) {
        this.dashboard = dashboard;
        this.startListening();
    }

    private dashboard: Dashboard;

    startListening(): void {
        document.getElementById("change-goal")?.addEventListener("click", () => {
            this.openModal();
        });
        document.getElementById("goal-cancel")?.addEventListener("click", () => {
            this.closeModal();
        });
        document.getElementById("goal-save")?.addEventListener("click", async () => {
            await this.saveGoal();
        });
    }

    private openModal(): void {
        const modal = this.getGoalModal();
        const input = this.getGoalInput();
        const error = this.getGoalError();
        if (!modal || !input || !error) {
            return;
        }
        error.hidden = true;
        input.value = "";
        modal.classList.add("active");
        input.focus();
    }

    private closeModal(): void {
        const modal = document.getElementById("modal-goal");
        if (modal) {
            modal.classList.remove("active");
        }
    }

    private async saveGoal(): Promise<void> {
        const input = this.getGoalInput();
        const error = this.getGoalError();
        if (!input || !error) {
            return;
        }
        const value = Number(input.value);
        if (!this.isValidGoalValue(value)) {
            error.textContent = "Informe um valor maior que zero.";
            error.hidden = false;
            return;
        }
        const csrf = this.getCsrfToken();
        if (!csrf) {
            error.textContent = "Não foi possível enviar: token de segurança ausente.";
            error.hidden = false;
            return;
        }
        const response = await fetch("/api/v1/dashboard/goal", {method: "PATCH", credentials: "include", headers: { "content-type": "application/json", "x-csrftoken": csrf.value, }, body: JSON.stringify({ goal_target: value }), });
        if (response.status === 401) {
            this.redirectToLogin();
            return;
        }
        if (!response.ok) {
            await this.handleGoalSaveError(response, error);
            return;
        }
        this.closeModal();
        await this.dashboard.loadDashboardOverview();
    }

    private isValidGoalValue(value: number): boolean {
        return Number.isInteger(value) && value > 0;
    }

    private async handleGoalSaveError(response: Response, error: HTMLElement): Promise<void> {
        const body = await response.json().catch(() => ({}));
        const message = body && body.error ? String(body.error) : "Não foi possível salvar o objetivo.";
        error.textContent = message;
        error.hidden = false;
    }

    private getCsrfToken(): HTMLInputElement | null {
        return document.querySelector("[name=csrfmiddlewaretoken]") as HTMLInputElement;
    }

    private redirectToLogin(): void {
        window.location.href = "/";
    }

    private getGoalModal(): HTMLDivElement | null {
        return document.getElementById("modal-goal") as HTMLDivElement;
    }

    private getGoalInput(): HTMLInputElement | null {
        return document.getElementById("goal-input") as HTMLInputElement;
    }

    private getGoalError(): HTMLParagraphElement | null {
        return document.getElementById("goal-error") as HTMLParagraphElement;
    }
}


document.addEventListener("DOMContentLoaded", async () => {
    const dashboard = new Dashboard();
    new LogOut();
    new GoalModal(dashboard);
});
