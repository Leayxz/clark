interface SidebarStatusProtocol {
    last_operation: string;
    status_automation: boolean;
    status_telegram: boolean;
    leverage: number;
    percentage_profit: number;
}

class SideBar {

    constructor() { this.refreshSidebar(); }

    async refreshSidebar(): Promise<void> {

        const controller = new AbortController();
        const timeoutId = setTimeout(() => controller.abort(), 10000);

        try {
            const response = await fetch(`/api/v1/sidebar?exchange=${this.getActiveExchange()}`, { method: "GET", credentials: "include", signal: controller.signal });
            clearTimeout(timeoutId);
            if (response.status === 401) { window.location.href = "/"; return; }
            if (!response.ok) { return; }

            const data: SidebarStatusProtocol = await response.json();

            this.updateLastOperation(data);
            this.updateStrategy(data);
            this.updateTelegramStatus(data);
            this.updateAutomationStatus(data);
        }

        catch (error) {

            clearTimeout(timeoutId);

            if ((error as DOMException).name === "AbortError") {
                console.warn("[Sidebar] request timed out after 10s");
            }

            else {
                console.error("[Sidebar] request failed:", error);
            }
        }

        finally {
            const block = document.getElementById("automation-block");
            block?.classList.remove("clark-sidebar__automation-block--loading");
        }
    }

    private getActiveExchange(): string {
        const activeElement = document.querySelector(".clark-exchange-card--active") as HTMLElement | null;
        return activeElement?.dataset.exchange || "lnmarkets";
    }

    private updateLastOperation(data: SidebarStatusProtocol): void {
        const lastOperationElement = document.getElementById("last_operation");
        if (lastOperationElement) { lastOperationElement.textContent = data.last_operation; }
    }

    private updateStrategy(data: SidebarStatusProtocol): void {
        const strategyElement = document.getElementById("estrategia_sidebar");
        if (strategyElement) { strategyElement.textContent = `Target ${data.percentage_profit}% | Leverage ${data.leverage}x`; }
    }

    private updateTelegramStatus(data: SidebarStatusProtocol): void {
        const telegramElement = document.getElementById("status_telegram");
        if (telegramElement) { telegramElement.textContent = data.status_telegram ? "Conectado" : "Desconectado"; }
    }

    private updateAutomationStatus(data: SidebarStatusProtocol): void {

        const statusDotElement = document.getElementById("status-dot");
        const automationTextElement = document.getElementById("automation-text");
        const automationStatusElement = document.querySelector(".clark-sidebar__automation-status") as HTMLElement;
        const automationLabelElement = document.querySelector(".clark-sidebar__automation-label") as HTMLElement;

        if (data.status_automation) {
            statusDotElement?.classList.remove("clark-sidebar__status-dot--inactive");
            statusDotElement?.classList.add("clark-sidebar__status-dot--active");
            automationStatusElement?.classList.remove("clark-sidebar__automation-status--inactive");
            automationLabelElement?.classList.remove("clark-sidebar__automation-label--inactive");
            if (automationTextElement) { automationTextElement.textContent = "Executando"; }
        }

        else {
            statusDotElement?.classList.remove("clark-sidebar__status-dot--active");
            statusDotElement?.classList.add("clark-sidebar__status-dot--inactive");
            automationStatusElement?.classList.add("clark-sidebar__automation-status--inactive");
            automationLabelElement?.classList.add("clark-sidebar__automation-label--inactive");
            if (automationTextElement) { automationTextElement.textContent = "Inativo"; }
        }
    }
}

class LogOut {

    constructor() { this.start_listener_logout_button(); }

    start_listener_logout_button() {
        document.getElementById("button_logout")?.addEventListener("click", async () => { this.logout_user(); });
    }

    private async logout_user() {
        const csrf = document.querySelector("[name=csrfmiddlewaretoken]") as HTMLInputElement;
        await fetch("/api/v1/logout", {method: "POST", credentials: "include", headers: {"content-type": "application/json", "x-csrftoken": csrf.value}});
        window.location.href = "/";
    }
}

document.addEventListener("DOMContentLoaded", () => {
    new SideBar();
    new LogOut();
});
