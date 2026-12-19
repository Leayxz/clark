interface AutomationConfigDTO {
    api_key: string;
    secret_key: string;
    passphrase: string;
    isAutomationActive: boolean;
    margin_usd: number;
    leverage: number;
    percentage_profit: number;
    buy_variation: number;
    exchange: string;
}

class AutomationStrategyController {

    private _exchange: string = "lnmarkets";

    constructor() { this.initialize(); }

    initialize(): void {
        this.setupInitialLoad();
        this.setupConfigurationFormListener();
        this.setupApiFormListener();
        this.setupAutomationToggleListener();
        this.setupApiInputListeners();
        this.setupExchangeButtonListener();
    }

    private setupExchangeButtonListener(): void {
        const exchangeButtons = document.querySelectorAll<HTMLElement>('.strategy-page__btn--exchange');
        exchangeButtons.forEach((button) => {
            button.addEventListener('click', () => {
                const exchange = button.getAttribute('data-exchange');
                if (!exchange) return;
                this.setExchangeValue(exchange);
                this._exchange = exchange;
                this.syncSelectedExchangeButton();
            });
        });
        this.syncSelectedExchangeButton();
    }

    private syncSelectedExchangeButton(): void {
        document.querySelectorAll<HTMLElement>('.strategy-page__btn--exchange').forEach((button) => {
            button.classList.remove('strategy-page__btn--exchange--selected');
            if (button.getAttribute('data-exchange') === this._exchange) {
                button.classList.add('strategy-page__btn--exchange--selected');
            }
        });
    }

    private setExchangeValue(exchange: string): void {
        const input = this.getElementById<HTMLInputElement>('api_exchange');
        if (input) input.value = exchange;
    }

    private setupInitialLoad(): void {
        document.addEventListener("DOMContentLoaded", async () => {await this.loadExchangeData()});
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
        document.getElementById("enable_automation")?.addEventListener("click", async () => { await this.toggleAutomation(); });
    }

    private async loadExchangeData(): Promise<void> {
        this.setPreviewLoading(true);
        this.disableFormElements(true);

        try {
            const response = await this.fetchExchangeData();

            if (!response.ok) {
                this.handleExchangeLoadError();
                return;
            }

            const responseData = await response.json();
            this._exchange = responseData.exchange || "lnmarkets";
            this.syncSelectedExchangeButton();
            const automationConfig: AutomationConfigDTO = {
                api_key: responseData.api_key,
                secret_key: responseData.secret_key,
                passphrase: responseData.passphrase,
                isAutomationActive: Boolean(responseData.status_automation),
                margin_usd: responseData.margin_usd,
                leverage: responseData.leverage,
                percentage_profit: responseData.percentage_profit,
                buy_variation: responseData.buy_variation,
                exchange: this._exchange,
            };
            this.fillApiInputs(automationConfig);
            this.renderApiStatus(automationConfig);
            this.renderAutomationStatus(automationConfig);
            this.renderOperationValues(automationConfig);
            this.disableFormElements(false);
            this.togglePasswordPlaceholders(false);
            this.updateToggleButtonState();
        }

        catch {
            this.disableFormElements(true);
            this.showNotAvailableValues();
        }

        finally {
            this.removeAllLoadingStates();
        }
    }

    private setPreviewLoading(isLoading: boolean): void {
        const preview = this.getElementById<HTMLElement>("strategy-preview");
        if (preview) preview.classList.toggle("is-loading", isLoading);
    }

    private fetchExchangeData(): Promise<Response> {
        return fetch(`/api/v1/strategy/dashboard`, { method: "GET", credentials: "include", });
    }

    private handleExchangeLoadError(): void {
        this.setDotsInactive();
        this.disableFormElements(true);
        this.togglePasswordPlaceholders(true);
        this.showNotAvailableValues();
        this.showAutomationError("Erro interno no servidor. Aguarde e atualize a página.");
    }

    private setDotsInactive(): void {
        const dots = this.getElementById<HTMLElement>("dot_animation");

        if (dots) {
            dots.classList.remove("active");
            dots.classList.add("inactive");
        }
    }

    private showNotAvailableValues(): void {

        this.fillInputIdsWithNotAvailable([
            "percentage_profit",
            "buy_variation",
            "margin_usd",
            "leverage",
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
            const element = this.getElementById<HTMLInputElement>(id);
            if (element) element.value = "N/A";
        });
    }

    private fillSpanIdsWithNotAvailable(ids: string[]): void {
        ids.forEach((id) => {
            const element = this.getElementById(id);
            if (element) element.textContent = "N/A";
        });
    }

    private fillApiInputs(data: AutomationConfigDTO): void {
        this.setInputValue("api_key", data.api_key || "");
        this.setInputValue("api_secret", data.secret_key || "");
        this.setInputValue("api_passphrase", data.passphrase || "");
    }

    private renderApiStatus(data: AutomationConfigDTO): void {
        const apiStatus = this.getElementById<HTMLDivElement>("api-status");
        const apiStatusText = this.getElementById<HTMLSpanElement>("api-status-text");
        const isConnected = Boolean(data.api_key && data.secret_key);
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
        }

        else {
            this.setDotsInactive();
            this.deactivateToggleButton(toggleButton);
            if (statusLabel) statusLabel.textContent = "Automação Inativa";
            if (subStatus) subStatus.textContent = "Execução Parada!";
            if (toggleButton) toggleButton.textContent = "Ativar Automação";
        }
        
        if (toggleButton) toggleButton.dataset.enabled = String(data.isAutomationActive);

        const errorMessage = this.getElementById<HTMLParagraphElement>("automation_error_message");
        if (errorMessage) errorMessage.hidden = true;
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
        this.setInputValue("margin_usd", String(data.margin_usd));
        this.setInputValue("leverage", String(data.leverage));
        this.setInputValue("percentage_profit", String(data.percentage_profit));
        this.setInputValue("buy_variation", String(data.buy_variation));
        this.setSpanText("buy_variation_preview", String(data.buy_variation));
        this.setSpanText("percentage_profit_preview", String(data.percentage_profit));
        this.setSpanText("margin_usd_preview", String(data.margin_usd));
        this.setSpanText("leverage_preview", String(data.leverage));
    }

    private setInputValue(id: string, value: string): void {
        const element = this.getElementById<HTMLInputElement>(id);
        if (element) element.value = value;
    }

    private setSpanText(id: string, text: string): void {
        const element = this.getElementById(id);
        if (element) element.textContent = text;
    }

    private disableFormElements(disabled: boolean): void {

        const inputIds = [
            "percentage_profit",
            "buy_variation",
            "margin_usd",
            "leverage",
            "api_key",
            "api_secret",
            "api_passphrase",
        ];

        inputIds.forEach((id) => {
            const element = this.getElementById<HTMLInputElement>(id);
            if (element) element.disabled = disabled;
        });

        const buttonIds = ["save-strategy", "save-api", "enable_automation"];

        buttonIds.forEach((id) => {
            const element = this.getElementById<HTMLButtonElement>(id);
            if (element) element.disabled = disabled;
        });
    }

    private togglePasswordPlaceholders(hidden: boolean): void {
        const passwordIds = ["api_key", "api_secret", "api_passphrase"];

        passwordIds.forEach((id) => {
            const input = this.getElementById<HTMLInputElement>(id);
            const wrapper = input?.parentElement as HTMLElement | null;

            if (wrapper) {
                wrapper.classList.toggle("input-wrapper--placeholder-hidden", hidden);
            }
        });
    }

    private setupApiInputListeners(): void {
        const apiInputIds = ["api_key", "api_secret"];

        apiInputIds.forEach((id) => {
            const input = this.getElementById<HTMLInputElement>(id);
            input?.addEventListener("input", () => this.updateToggleButtonState());
        });
    }

    private updateToggleButtonState(): void {
        const button = this.getElementById<HTMLButtonElement>("enable_automation");
        if (!button) return;

        const apiKey = this.getInputValueById("api_key").trim();
        const apiSecret = this.getInputValueById("api_secret").trim();

        button.disabled = !(apiKey.length >= 32 && apiSecret.length >= 32);
    }

    private removeAllLoadingStates(): void {
        document.querySelectorAll(".is-loading").forEach((element) => {
            element.classList.remove("is-loading");
        });
    }

    private async saveConfiguration(): Promise<void> {
        const messageElement = this.getElementById<HTMLParagraphElement>("configuration_message");
        const csrf = this.resolveCsrfToken();
        if (!messageElement || !csrf) return;

        const marginUsd = this.getInputValueById("margin_usd");
        const leverage = this.getInputValueById("leverage");
        const buyVariation = this.getInputValueById("buy_variation");
        const percentageProfit = this.getInputValueById("percentage_profit");

        if (!marginUsd || !leverage || !buyVariation || !percentageProfit) {
            this.showConfigurationError(messageElement);
            return;
        }

        const saveStrategyButton = this.getElementById<HTMLButtonElement>("save-strategy");
        if (saveStrategyButton) saveStrategyButton.disabled = true;

        this.showConfigurationSaving(messageElement);
        const body = this.buildConfigurationRequestBody();
        const response = await this.sendConfigurationRequest(body, csrf.value);

        if (!response.ok) {
            this.showConfigurationError(messageElement);
            if (saveStrategyButton) saveStrategyButton.disabled = false;
            return;
        }

        const responseData = await response.json();

        if (responseData.message) {
            this.showConfigurationSuccess(messageElement);
        }
    }

    private buildConfigurationRequestBody(): object {
        return {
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

    private showConfigurationSaving(element: HTMLParagraphElement): void {
        element.hidden = true;
        element.textContent = `Salvando configuração para ${this._exchange}...`;
        element.className = "strategy-page__message strategy-page__message--warning";
        element.hidden = false;
    }

    private sendConfigurationRequest(body: object, csrf: string): Promise<Response> {
        return fetch("/api/v1/strategy/configuration", {method: "POST", credentials: "include", headers: { "Content-Type": "application/json", "x-csrftoken": csrf, }, body: JSON.stringify(body)});
    }

    private showConfigurationError(element: HTMLParagraphElement): void {
        element.textContent = `Erro ao salvar configuração para ${this._exchange}. Tente novamente.`;
        element.className = "strategy-page__message strategy-page__message--error";
        element.hidden = false;
    }

    private showConfigurationSuccess(element: HTMLParagraphElement): void {
        element.className = "strategy-page__message strategy-page__message--success";
        element.textContent = `Configuração salva com sucesso para ${this._exchange}.`;
        setTimeout(() => { element.hidden = true; window.location.href = "/strategy/"; }, 2000); }

    private async saveApiCredentials(): Promise<void> {
        const messageElement = this.getElementById<HTMLParagraphElement>("api_message");
        const csrf = this.resolveCsrfToken();
        if (!messageElement || !csrf) return;

        const credentials = this.extractApiCredentialsFromDom();

        if (!credentials.api_key) {
            this.showCredentialValidationError(messageElement, "API Key é obrigatória.");
            return;
        }

        if (!credentials.secret_key) {
            this.showCredentialValidationError(messageElement, "Secret Key é obrigatória.");
            return;
        }

        const payload = this.buildApiCredentialsPayload(credentials);

        const saveApiButton = this.getElementById<HTMLButtonElement>("save-api");
        if (saveApiButton) saveApiButton.disabled = true;

        this.showApiSaving(messageElement);
        const response = await this.sendApiCredentialsRequest(payload, csrf.value);

        if (!response.ok) {
            this.showApiCredentialsError(messageElement);
            if (saveApiButton) saveApiButton.disabled = false;
            return;
        }

        const responseData = await response.json();
        if (responseData.message) {
            this.showApiCredentialsSuccess(messageElement);
        }
    }

    private showCredentialValidationError(element: HTMLParagraphElement | null, message: string): void {
        if (element) {
            element.textContent = message;
            element.className = "strategy-page__message strategy-page__message--error";
            element.hidden = false;
        }
    }

    private extractApiCredentialsFromDom(): { api_key: string; secret_key: string; passphrase: string; exchange: string } {
        return {
            api_key: this.getInputValueById("api_key").trim(),
            secret_key: this.getInputValueById("api_secret").trim(),
            passphrase: this.getInputValueById("api_passphrase").trim(),
            exchange: this.getInputValueById("api_exchange").trim(),
        };
    }

    private buildApiCredentialsPayload(credentials: { api_key: string; secret_key: string; passphrase: string; exchange: string }): object {
        return {
            api_key: credentials.api_key,
            secret_key: credentials.secret_key,
            passphrase: credentials.passphrase,
            exchange: credentials.exchange,
        };
    }

    private sendApiCredentialsRequest(payload: object, csrf: string): Promise<Response> {
        return fetch("/api/v1/strategy/api", {method: "POST", credentials: "include", headers: { "content-type": "application/json", "x-csrftoken": csrf, }, body: JSON.stringify(payload)});
    }

    private showApiSaving(element: HTMLParagraphElement): void {
        element.hidden = true;
        element.textContent = `Salvando conexão da API para ${this._exchange}...`;
        element.className = "strategy-page__message strategy-page__message--warning";
        element.hidden = false;
    }

    private showApiCredentialsError(element: HTMLParagraphElement): void {
        element.textContent = `Erro ao salvar API para ${this._exchange}. Tente novamente.`;
        element.className = "strategy-page__message strategy-page__message--error";
        element.hidden = false;
    }

    private showApiCredentialsSuccess(element: HTMLParagraphElement): void {
        element.className = "strategy-page__message strategy-page__message--success";
        element.hidden = false;
        element.textContent = "API salva com sucesso.";
        const saveApiButton = this.getElementById<HTMLButtonElement>("save-api");
        setTimeout(() => { element.hidden = true; element.textContent = ""; element.className = "strategy-page__message"; if (saveApiButton) saveApiButton.disabled = false; }, 2000);
    }

    private async toggleAutomation(): Promise<void> {
        const button = this.getElementById<HTMLButtonElement>("enable_automation");
        if (!button) return;
        button.disabled = true;

        const enabled = button.dataset.enabled === "true";
        const endpoint = this.resolveAutomationEndpoint(enabled);
        const payload = this.buildTogglePayload();
        const csrf = this.resolveCsrfToken();

        if (!csrf) return;
        const response = await this.sendAutomationToggleRequest(endpoint, payload, csrf.value);

        if (response.status === 402) {
            await this.handlePaymentRequired(button, enabled, response);
            return;
        }

        if (!response.ok) {
            this.handleToggleFailure(button, enabled);
            return;
        }

        this.redirectToStrategyPage();
    }

    private resolveAutomationEndpoint(enabled: boolean): string {
        return enabled ? "/api/v1/strategy/disable" : "/api/v1/strategy/enable";
    }

    private buildTogglePayload(): object {
        return { exchange: this._exchange };
    }

    private sendAutomationToggleRequest(endpoint: string, payload: object, csrf: string, ): Promise<Response> {
        return fetch(endpoint, {method: "POST", credentials: "include", headers: { "content-type": "application/json", "x-csrftoken": csrf, }, body: JSON.stringify(payload)});
    }

    private handleToggleFailure(button: HTMLButtonElement, enabled: boolean): void {
        button.textContent = enabled ? "Desativar Automação" : "Ativar Automação";
        button.disabled = true;
        this.showAutomationError("Erro interno no servidor. Aguarde e atualize a página.");
    }

    private async handlePaymentRequired(button: HTMLButtonElement, enabled: boolean, response: Response): Promise<void> {
        button.textContent = enabled ? "Desativar Automação" : "Ativar Automação";
        button.disabled = false;

        const errorData = await this.readToggleErrorBody(response);
        const message = errorData?.error ?? "Pagamento necessário. Assine um plano para continuar.";
        this.showAutomationError(message);
    }

    private async readToggleErrorBody(response: Response): Promise<{ error?: string } | null> {

        try {
            return (await response.json()) as { error?: string };
        }

        catch {
            return null;
        }
    }

    private showAutomationError(message: string): void {
        const element = this.getElementById<HTMLParagraphElement>("automation_error_message");
        if (element) {
            element.textContent = message;
            element.hidden = false;
        }
    }

    private redirectToStrategyPage(): void {
        window.location.href = "/strategy/";
    }

    private getElementById<T extends HTMLElement>(id: string): T | null {
        return document.getElementById(id) as T;
    }
}

new AutomationStrategyController();
