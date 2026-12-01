interface AutomationConfigDTO {
    exchange: string
    apiKey: string
    apiSecret: string
    apiPassphrase: string
    isAutomationActive: boolean
    marginUsd: number
    leverage: number
    percentageProfit: number
    buyVariation: number
}


class AutomationStrategyController {

    constructor() { this.initialize() }

    private initialize(): void {
        document.addEventListener("DOMContentLoaded", async () => {
            await this.loadExchangeData()
        })

        document.querySelectorAll(".clark-exchange-card").forEach((button) => {
            button.addEventListener("click", async () => {
                const exchangeCard = button as HTMLElement
                await this.exchangeCardClickHandler(exchangeCard)
            })
        })

        document.getElementById("configuration_form")?.addEventListener("submit", async (event) => {
            event.preventDefault()
            await this.saveConfiguration()
        })

        document.getElementById("form_api")?.addEventListener("submit", async (event) => {
            event.preventDefault()
            await this.saveApiCredentials()
        })

        document.getElementById("enable_automation")?.addEventListener("click", async () => {
            await this.toggleAutomation()
        })
    }
    private getActiveExchange(): string {
        const activeExchangeCard = document.querySelector(".clark-exchange-card--active")
        if (activeExchangeCard) {
            return (activeExchangeCard as HTMLElement).dataset.exchange || "blofin_perp"
        }
        return "blofin_perp"
    }

    private setActiveExchange(exchange: string): void {
        document.querySelectorAll(".clark-exchange-card").forEach((button) => {
            const exchangeCard = button as HTMLElement
            const isCardActive = exchangeCard.dataset.exchange === exchange
            exchangeCard.classList.toggle("clark-exchange-card--active", isCardActive)
            exchangeCard.setAttribute("aria-checked", String(isCardActive))
            exchangeCard.setAttribute("role", "radio")
        })
    }

    private getExchangeLabel(exchange: string): string {
        return "BloFin"
    }


    private async loadExchangeData(): Promise<void> {
        const exchange = this.getActiveExchange()
        const response = await fetch(`/api/v1/strategy/dashboard?exchange=${exchange}`, {method: "GET", credentials: "include"})

        if (!response.ok) {
            const dotAnimationElement = document.getElementById("dot_animation") as HTMLElement
            dotAnimationElement.classList.remove("active")
            dotAnimationElement.classList.add("inactive")
            const statusLabelElement = document.getElementById("status_label") as HTMLParagraphElement
            statusLabelElement.textContent = "Erro interno no servidor."
            const subStatusAutomationElement = document.getElementById("sub_status_automation") as HTMLParagraphElement
            subStatusAutomationElement.textContent = "Aguarde alguns minutos e tente novamente."
            return
        }

        const automationConfig: AutomationConfigDTO = await response.json();

        (document.getElementById("api_key") as HTMLInputElement).value = automationConfig.apiKey || "";
        (document.getElementById("api_secret") as HTMLInputElement).value = automationConfig.apiSecret || "";
        (document.getElementById("api_passphrase") as HTMLInputElement).value = automationConfig.apiPassphrase || "";

        const apiStatusElement = document.getElementById("api-status") as HTMLDivElement
        const apiStatusTextElement = document.getElementById("api-status-text") as HTMLSpanElement
        const isApiConnected = Boolean(automationConfig.apiKey && automationConfig.apiSecret)

        apiStatusElement.classList.toggle("disconnected", !isApiConnected)
        apiStatusTextElement.textContent = isApiConnected
            ? "Api conectada — exchange ok"
            : "Api Desconectada — Configure Suas Chaves"

        const statusLabelElement = document.getElementById("status_label") as HTMLParagraphElement
        const subStatusAutomationElement = document.getElementById("sub_status_automation") as HTMLParagraphElement
        const automationToggleButton = document.getElementById("enable_automation") as HTMLButtonElement
        const dotAnimationElement = document.getElementById("dot_animation") as HTMLElement

        if (automationConfig.isAutomationActive) {
            dotAnimationElement.classList.add("active")
            dotAnimationElement.classList.remove("inactive")
            automationToggleButton.classList.add("active")
            statusLabelElement.textContent = "Automação Ativa"
            subStatusAutomationElement.textContent = "Em execução..."
            automationToggleButton.textContent = "Desativar Automação"
        } else {
            dotAnimationElement.classList.remove("active")
            dotAnimationElement.classList.add("inactive")
            automationToggleButton.classList.remove("active")
            statusLabelElement.textContent = "Automação Inativa"
            subStatusAutomationElement.textContent = "Execução Parada!"
            automationToggleButton.textContent = "Ativar Automação"
        }

        automationToggleButton.dataset.enabled = String(automationConfig.isAutomationActive);

        (document.getElementById("margin_usd") as HTMLInputElement).value = String(automationConfig.marginUsd);
        (document.getElementById("leverage") as HTMLInputElement).value = String(automationConfig.leverage);
        (document.getElementById("percentage_profit") as HTMLInputElement).value = String(automationConfig.percentageProfit);
        (document.getElementById("buy_variation") as HTMLInputElement).value = String(automationConfig.buyVariation);

        (document.getElementById("buy_variation_preview") as HTMLSpanElement).textContent = String(automationConfig.buyVariation);
        (document.getElementById("percentage_profit_preview") as HTMLSpanElement).textContent = String(automationConfig.percentageProfit);
        (document.getElementById("margin_usd_preview") as HTMLSpanElement).textContent = String(automationConfig.marginUsd);
        (document.getElementById("leverage_preview") as HTMLSpanElement).textContent = String(automationConfig.leverage);
    }


    private async exchangeCardClickHandler(exchangeCard: HTMLElement): Promise<void> {
        const exchange = exchangeCard.dataset.exchange!
        this.setActiveExchange(exchange)
        await this.loadExchangeData()
    }

    private async saveConfiguration(): Promise<void> {
        const exchange = this.getActiveExchange()
        const exchangeLabelText = this.getExchangeLabel(exchange)
        const configurationMessageElement = document.getElementById("configuration_message") as HTMLParagraphElement

        const requestBody = {
            exchange: exchange,
            margin_usd: (document.getElementById("margin_usd") as HTMLInputElement).value,
            leverage: (document.getElementById("leverage") as HTMLInputElement).value,
            buy_variation: (document.getElementById("buy_variation") as HTMLInputElement).value,
            percentage_profit: (document.getElementById("percentage_profit") as HTMLInputElement).value,
        }

        const csrfTokenElement = document.querySelector("[name=csrfmiddlewaretoken]") as HTMLInputElement

        configurationMessageElement.hidden = true
        configurationMessageElement.textContent = `Salvando configuração para ${exchangeLabelText}...`
        configurationMessageElement.className = "temporary_message warning"
        configurationMessageElement.hidden = false

        const response = await fetch("/api/v1/strategy/configuration", {method: "POST", credentials: "include", headers: {"Content-Type": "application/json", "x-csrftoken": csrfTokenElement.value}, body: JSON.stringify(requestBody)})

        if (!response.ok) {
            configurationMessageElement.textContent = `Erro ao salvar configuração para ${exchangeLabelText}. Tente novamente.`
            configurationMessageElement.className = "temporary_message error"
            configurationMessageElement.hidden = false
            return
        }

        const responseData = await response.json()

        if (responseData.message) {
            configurationMessageElement.className = "temporary_message success"
            configurationMessageElement.textContent = `Configuração salva com sucesso para ${exchangeLabelText}.`
            setTimeout(() => {configurationMessageElement.hidden = true; window.location.href = "/strategy/"}, 2000)
        }
    }

    private async saveApiCredentials(): Promise<void> {
        const exchange = this.getActiveExchange()
        const exchangeLabelText = this.getExchangeLabel(exchange)
        const apiMessageElement = document.getElementById("api_message") as HTMLParagraphElement

        const apiKeyValue = (document.getElementById("api_key") as HTMLInputElement).value.trim()
        const apiSecretValue = (document.getElementById("api_secret") as HTMLInputElement).value.trim()
        const apiPassphraseValue = (document.getElementById("api_passphrase") as HTMLInputElement).value.trim()

        if (!apiKeyValue || !apiSecretValue) {
            apiMessageElement.textContent = "Api Key e Secret Key são obrigatórios."
            apiMessageElement.className = "temporary_message error"
            apiMessageElement.hidden = false
            return
        }

        const apiPayload = {
            exchange: exchange,
            API_KEY: apiKeyValue,
            API_SECRET: apiSecretValue,
            API_PASSPHRASE: apiPassphraseValue,
        }

        const csrfTokenElement = document.querySelector("[name=csrfmiddlewaretoken]") as HTMLInputElement

        apiMessageElement.hidden = true
        apiMessageElement.textContent = `Salvando conexão da API para ${exchangeLabelText}...`
        apiMessageElement.className = "temporary_message warning"
        apiMessageElement.hidden = false

        const response = await fetch("/api/v1/strategy/api", {method: "POST", credentials: "include", headers: {"content-type": "application/json", "x-csrftoken": csrfTokenElement.value}, body: JSON.stringify(apiPayload)})

        if (!response.ok) {
            apiMessageElement.textContent = `Erro ao salvar API para ${exchangeLabelText}. Tente novamente.`
            apiMessageElement.className = "temporary_message error"
            apiMessageElement.hidden = false
            return
        }

        const responseData = await response.json()

        if (responseData.message) {
            apiMessageElement.textContent = `API salva com sucesso para ${exchangeLabelText}.`
            apiMessageElement.className = "temporary_message success"
            setTimeout(() => {apiMessageElement.hidden = true; apiMessageElement.textContent = ""}, 2000)
        }
    }

    private async toggleAutomation(): Promise<void> {
        const automationToggleButton = document.getElementById("enable_automation") as HTMLButtonElement

        const automationEndpoint = automationToggleButton.dataset.enabled == "true"
            ? "/api/v1/strategy/disable"
            : "/api/v1/strategy/enable"

        const exchange = this.getActiveExchange()
        const togglePayload = {exchange: exchange}
        const csrfTokenElement = document.querySelector("[name=csrfmiddlewaretoken]") as HTMLInputElement

        const response = await fetch(automationEndpoint, {method: "POST", credentials: "include", headers: {"content-type": "application/json", "x-csrftoken": csrfTokenElement.value}, body: JSON.stringify(togglePayload)})

        if (!response.ok) {
            automationToggleButton.textContent = automationToggleButton.dataset.enabled == "true" ? "Desativar Automação" : "Ativar Automação"
            return
        }

        window.location.href = "/strategy/"
    }
}

new AutomationStrategyController()
