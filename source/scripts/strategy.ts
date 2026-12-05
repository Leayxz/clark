interface AutomationConfigDTO {
    exchange: string;
    apiKey: string;
    apiSecret: string;
    apiPassphrase: string;
    isAutomationActive: boolean;
    marginUsd: number;
    leverage: number;
    percentageProfit: number;
    buyVariation: number;
}

class AutomationStrategyController {

    constructor() {
        this.initialize();
    }

    initialize(): void {
        this.setupInitialLoad();
        this.setupExchangeCardListeners();
        this.setupConfigurationFormListener();
        this.setupApiFormListener();
        this.setupAutomationToggleListener();
    }

    private setupInitialLoad(): void {
        document.addEventListener("DOMContentLoaded", async () => {await this.loadExchangeData()});
    }

    private setupExchangeCardListeners(): void {
        document.querySelectorAll(".clark-exchange-card").forEach((button) => {
            button.addEventListener("click", async () => {
                const exchangeCard = button as HTMLElement;
                await this.handleExchangeCardClick(exchangeCard);
            });
        });
    }

    private setupConfigurationFormListener(): void {
        document.getElementById("configuration_form")?.addEventListener("submit", async (event) => {
            event.preventDefault();
            await this.saveConfiguration();
        });
    }

    private setupApiFormListener(): void {
        document.getElementById("form_api")?.addEventListener("submit", async (event) => {
            event.preventDefault();
            await this.saveApiCredentials();
        });
    }

    private setupAutomationToggleListener(): void {
        document.getElementById("enable_automation")?.addEventListener("click", async () => {
            await this.toggleAutomation();
        });
    }

    private async loadExchangeData(): Promise<void> {
        this.setPreviewLoading(true);
        try {
            const exchange = this.resolveActiveExchange();
            const response = await this.fetchExchangeData(exchange);
            if (!response.ok) {
                this.handleExchangeLoadError();
                return;
            }
            const automationConfig: AutomationConfigDTO = await response.json();
            this.fillApiInputs(automationConfig);
            this.renderApiStatus(automationConfig);
            this.renderAutomationStatus(automationConfig);
            this.renderOperationValues(automationConfig);
        } catch {
            this.showNotAvailableValues();
        } finally {
            this.removeAllLoadingStates();
        }
    }

    private setPreviewLoading(isLoading: boolean): void {
        const preview = this.getElementById<HTMLElement>("strategy-preview");
        if (preview) preview.classList.toggle("is-loading", isLoading);
    }

    private resolveActiveExchange(): string {
        const activeCard = document.querySelector(".clark-exchange-card--active");
        if (activeCard) {
            return (activeCard as HTMLElement).dataset.exchange || "blofin";
        }
        return "blofin";
    }

    private fetchExchangeData(exchange: string): Promise<Response> {
        return fetch(`/api/v1/strategy/dashboard?exchange=${exchange}`, {
            method: "GET",
            credentials: "include",
        });
    }

    private handleExchangeLoadError(): void {
        this.setDotsInactive();
        this.setStatusLabel("Erro interno no servidor.");
        this.setSubStatus("Aguarde alguns minutos e tente novamente.");
        this.showNotAvailableValues();
    }

    private setDotsInactive(): void {
        const dots = this.getElementById<HTMLElement>("dot_animation");
        if (dots) {
            dots.classList.remove("active");
            dots.classList.add("inactive");
        }
    }

    private setStatusLabel(text: string): void {
        const label = this.getElementById<HTMLParagraphElement>("status_label");
        if (label) label.textContent = text;
    }

    private setSubStatus(text: string): void {
        const sub = this.getElementById<HTMLParagraphElement>("sub_status_automation");
        if (sub) sub.textContent = text;
    }

    private showNotAvailableValues(): void {
        this.fillInputIdsWithNotAvailable([
            "percentage_profit",
            "buy_variation",
            "margin_usd",
            "leverage",
            "api_key",
            "api_secret",
            "api_passphrase",
        ]);
        this.fillSpanIdsWithNotAvailable([
            "buy_variation_preview",
            "percentage_profit_preview",
            "margin_usd_preview",
            "leverage_preview",
        ]);
    }

    private fillInputIdsWithNotAvailable(ids: string[]): void {
        ids.forEach((id) => {
            const el = this.getElementById<HTMLInputElement>(id);
            if (el) el.value = "N/A";
        });
    }

    private fillSpanIdsWithNotAvailable(ids: string[]): void {
        ids.forEach((id) => {
            const el = this.getElementById(id);
            if (el) el.textContent = "N/A";
        });
    }

    private fillApiInputs(data: AutomationConfigDTO): void {
        this.setInputValue("api_key", data.apiKey || "");
        this.setInputValue("api_secret", data.apiSecret || "");
        this.setInputValue("api_passphrase", data.apiPassphrase || "");
    }

    private renderApiStatus(data: AutomationConfigDTO): void {
        const apiStatus = this.getElementById<HTMLDivElement>("api-status");
        const apiStatusText = this.getElementById<HTMLSpanElement>("api-status-text");
        const isConnected = Boolean(data.apiKey && data.apiSecret);
        if (apiStatus) apiStatus.classList.toggle("disconnected", !isConnected);
        if (apiStatusText) {
            apiStatusText.textContent = isConnected
                ? "Api conectada — exchange ok"
                : "Api Desconectada — Configure Suas Chaves";
        }
    }

    private renderAutomationStatus(data: AutomationConfigDTO): void {
        const statusLabel = this.getElementById<HTMLParagraphElement>("status_label");
        const subStatus = this.getElementById<HTMLParagraphElement>("sub_status_automation");
        const toggleButton = this.getElementById<HTMLButtonElement>("enable_automation");
        const dots = this.getElementById<HTMLElement>("dot_animation");
        if (data.isAutomationActive) {
            this.setDotsActive(dots);
            this.activateToggleButton(toggleButton);
            if (statusLabel) statusLabel.textContent = "Automação Ativa";
            if (subStatus) subStatus.textContent = "Em execução...";
            if (toggleButton) toggleButton.textContent = "Desativar Automação";
        } else {
            this.setDotsInactive();
            this.deactivateToggleButton(toggleButton);
            if (statusLabel) statusLabel.textContent = "Automação Inativa";
            if (subStatus) subStatus.textContent = "Execução Parada!";
            if (toggleButton) toggleButton.textContent = "Ativar Automação";
        }
        if (toggleButton) toggleButton.dataset.enabled = String(data.isAutomationActive);
    }

    private setDotsActive(dots: HTMLElement | null): void {
        if (dots) {
            dots.classList.add("active");
            dots.classList.remove("inactive");
        }
    }

    private activateToggleButton(button: HTMLButtonElement | null): void {
        if (button) button.classList.add("active");
    }

    private deactivateToggleButton(button: HTMLButtonElement | null): void {
        if (button) button.classList.remove("active");
    }

    private renderOperationValues(data: AutomationConfigDTO): void {
        this.setInputValue("margin_usd", String(data.marginUsd));
        this.setInputValue("leverage", String(data.leverage));
        this.setInputValue("percentage_profit", String(data.percentageProfit));
        this.setInputValue("buy_variation", String(data.buyVariation));
        this.setSpanText("buy_variation_preview", String(data.buyVariation));
        this.setSpanText("percentage_profit_preview", String(data.percentageProfit));
        this.setSpanText("margin_usd_preview", String(data.marginUsd));
        this.setSpanText("leverage_preview", String(data.leverage));
    }

    private setInputValue(id: string, value: string): void {
        const el = this.getElementById<HTMLInputElement>(id);
        if (el) el.value = value;
    }

    private setSpanText(id: string, text: string): void {
        const el = this.getElementById(id);
        if (el) el.textContent = text;
    }

    private removeAllLoadingStates(): void {
        document.querySelectorAll(".is-loading").forEach((element) => {
            element.classList.remove("is-loading");
        });
    }

    private async handleExchangeCardClick(exchangeCard: HTMLElement): Promise<void> {
        const exchange = exchangeCard.dataset.exchange!;
        this.activateExchangeCard(exchange);
        await this.loadExchangeData();
    }

    private activateExchangeCard(exchange: string): void {
        document.querySelectorAll(".clark-exchange-card").forEach((button) => {
            const card = button as HTMLElement;
            const isActive = card.dataset.exchange === exchange;
            card.classList.toggle("clark-exchange-card--active", isActive);
            card.setAttribute("aria-checked", String(isActive));
            card.setAttribute("role", "radio");
        });
    }

    private async saveConfiguration(): Promise<void> {
        const exchange = this.resolveActiveExchange();
        const exchangeLabel = this.resolveExchangeLabel(exchange);
        const messageElement = this.getElementById<HTMLParagraphElement>("configuration_message");
        const body = this.buildConfigurationRequestBody(exchange);
        const csrf = this.resolveCsrfToken();
        if (!messageElement || !csrf) return;
        this.showConfigurationSaving(messageElement, exchangeLabel);
        const response = await this.sendConfigurationRequest(body, csrf.value);
        if (!response.ok) {
            this.showConfigurationError(messageElement, exchangeLabel);
            return;
        }
        const responseData = await response.json();
        if (responseData.message) {
            this.showConfigurationSuccess(messageElement, exchangeLabel);
        }
    }

    private buildConfigurationRequestBody(exchange: string): object {
        return {
            exchange: exchange,
            margin_usd: this.getInputValueById("margin_usd"),
            leverage: this.getInputValueById("leverage"),
            buy_variation: this.getInputValueById("buy_variation"),
            percentage_profit: this.getInputValueById("percentage_profit"),
        };
    }

    private getInputValueById(id: string): string {
        return this.getElementById<HTMLInputElement>(id)?.value || "";
    }

    private resolveCsrfToken(): HTMLInputElement | null {
        return document.querySelector("[name=csrfmiddlewaretoken]") as HTMLInputElement;
    }

    private showConfigurationSaving(element: HTMLParagraphElement, exchangeLabel: string): void {
        element.hidden = true;
        element.textContent = `Salvando configuração para ${exchangeLabel}...`;
        element.className = "temporary_message warning";
        element.hidden = false;
    }

    private sendConfigurationRequest(body: object, csrf: string): Promise<Response> {
        return fetch("/api/v1/strategy/configuration", {method: "POST", credentials: "include", headers: { "Content-Type": "application/json", "x-csrftoken": csrf, }, body: JSON.stringify(body)});
    }

    private showConfigurationError(element: HTMLParagraphElement, exchangeLabel: string): void {
        element.textContent = `Erro ao salvar configuração para ${exchangeLabel}. Tente novamente.`;
        element.className = "temporary_message error";
        element.hidden = false;
    }

    private showConfigurationSuccess(element: HTMLParagraphElement, exchangeLabel: string): void {
        element.className = "temporary_message success";
        element.textContent = `Configuração salva com sucesso para ${exchangeLabel}.`;
        setTimeout(() => {
            element.hidden = true;
            window.location.href = "/strategy/";
        }, 2000);
    }

    private async saveApiCredentials(): Promise<void> {
        const exchange = this.resolveActiveExchange();
        const exchangeLabel = this.resolveExchangeLabel(exchange);
        const messageElement = this.getElementById<HTMLParagraphElement>("api_message");
        const apiKey = this.getInputValueById("api_key").trim();
        const apiSecret = this.getInputValueById("api_secret").trim();
        const apiPassphrase = this.getInputValueById("api_passphrase").trim();
        if (!this.validateApiCredentials(apiKey, apiSecret)) {
            this.showCredentialValidationError(messageElement);
            return;
        }
        const payload = this.buildApiCredentialsPayload(exchange, apiKey, apiSecret, apiPassphrase);
        const csrf = this.resolveCsrfToken();
        if (!messageElement || !csrf) return;
        this.showApiSaving(messageElement, exchangeLabel);
        const response = await this.sendApiCredentialsRequest(payload, csrf.value);
        if (!response.ok) {
            this.showApiCredentialsError(messageElement, exchangeLabel);
            return;
        }
        const responseData = await response.json();
        if (responseData.message) {
            this.showApiCredentialsSuccess(messageElement);
        }
    }

    private validateApiCredentials(apiKey: string, apiSecret: string): boolean {
        return Boolean(apiKey && apiSecret);
    }

    private showCredentialValidationError(element: HTMLParagraphElement | null): void {
        if (element) {
            element.textContent = "Api Key e Secret Key são obrigatórios.";
            element.className = "temporary_message error";
            element.hidden = false;
        }
    }

    private buildApiCredentialsPayload(exchange: string, apiKey: string, apiSecret: string, apiPassphrase: string): object {
        return {
            exchange: exchange,
            API_KEY: apiKey,
            API_SECRET: apiSecret,
            API_PASSPHRASE: apiPassphrase,
        };
    }

    private sendApiCredentialsRequest(payload: object, csrf: string): Promise<Response> {
        return fetch("/api/v1/strategy/api", {method: "POST", credentials: "include", headers: { "content-type": "application/json", "x-csrftoken": csrf, }, body: JSON.stringify(payload)});
    }

    private showApiSaving(element: HTMLParagraphElement, exchangeLabel: string): void {
        element.hidden = true;
        element.textContent = `Salvando conexão da API para ${exchangeLabel}...`;
        element.className = "temporary_message warning";
        element.hidden = false;
    }

    private showApiCredentialsError(element: HTMLParagraphElement, exchangeLabel: string): void {
        element.textContent = `Erro ao salvar API para ${exchangeLabel}. Tente novamente.`;
        element.className = "temporary_message error";
        element.hidden = false;
    }

    private showApiCredentialsSuccess(element: HTMLParagraphElement): void {
        element.className = "temporary_message success";
        element.textContent = "API salva com sucesso.";
        setTimeout(() => {
            element.hidden = true;
            element.textContent = "";
        }, 2000);
    }

    private async toggleAutomation(): Promise<void> {
        const button = this.getElementById<HTMLButtonElement>("enable_automation");
        if (!button) return;
        const enabled = button.dataset.enabled === "true";
        const endpoint = this.resolveAutomationEndpoint(enabled);
        const exchange = this.resolveActiveExchange();
        const payload = this.buildTogglePayload(exchange);
        const csrf = this.resolveCsrfToken();
        if (!csrf) return;
        const response = await this.sendAutomationToggleRequest(endpoint, payload, csrf.value);
        if (!response.ok) {
            this.handleToggleFailure(button, enabled);
            return;
        }
        this.redirectToStrategyPage();
    }

    private resolveAutomationEndpoint(enabled: boolean): string {
        return enabled ? "/api/v1/strategy/disable" : "/api/v1/strategy/enable";
    }

    private buildTogglePayload(exchange: string): object {
        return { exchange: exchange };
    }

    private sendAutomationToggleRequest(endpoint: string, payload: object, csrf: string, ): Promise<Response> {
        return fetch(endpoint, {method: "POST", credentials: "include", headers: { "content-type": "application/json", "x-csrftoken": csrf, }, body: JSON.stringify(payload)});
    }

    private handleToggleFailure(button: HTMLButtonElement, enabled: boolean): void {
        button.textContent = enabled ? "Desativar Automação" : "Ativar Automação";
    }

    private redirectToStrategyPage(): void {
        window.location.href = "/strategy/";
    }

    private resolveExchangeLabel(exchange: string): string {
        return exchange.charAt(0).toUpperCase() + exchange.slice(1);
    }

    private getElementById<T extends HTMLElement>(id: string): T | null {
        return document.getElementById(id) as T;
    }
}

new AutomationStrategyController();
