declare const QRCode: {toCanvas( canvas: HTMLCanvasElement, text: string, options?: object): void};

class ValidateCupom {

    private priceFull: string;
    private priceDiscounted: string;

    constructor() {
        const payment_form = document.querySelector(".payment-form") as HTMLFormElement | null;
        this.priceFull = payment_form?.dataset.priceFull ?? "";
        this.priceDiscounted = payment_form?.dataset.priceDiscounted ?? "";
        this.setup_coupon_button_listener();
    }


    public async validate_coupon(): Promise<void> {

        this.reset_coupon_hint();
        this.hide_discount_section();
        this.reset_total_to_full_price();

        const response = await this.send_coupon_validation_request();

        if (!response.ok) {
            this.handle_coupon_validation_error();
            return;
        }

        const validation_data = await response.json();

        this.apply_coupon_validation_success(validation_data);
        this.update_discount_coupon_name(validation_data);
        this.update_discount_value(validation_data);
        this.show_discount_section();
        this.update_total_to_discounted_price();
    }


    private setup_coupon_button_listener(): void {
        document.getElementById("coupon_button")?.addEventListener("click", async () => { await this.validate_coupon(); });
    }


    private async send_coupon_validation_request(): Promise<Response> {
        const coupon_code = (document.getElementById("coupon_input") as HTMLInputElement)!.value.trim().toUpperCase();
        const csrf_token = document.querySelector<HTMLInputElement>("[name=csrfmiddlewaretoken]")!.value;
        const headers = { 'Content-Type': 'application/json', 'x-csrftoken': csrf_token };
        return await fetch('/api/v1/coupon/validate', { method: 'POST', credentials: "include", headers, body: JSON.stringify({ coupon_code }) });
    }


    private handle_coupon_validation_error(): void {
        document.getElementById("coupon_hint_text")!.textContent = "Cupom Inválido — Desconto Não Aplicado";
        document.getElementById("coupon_hint")!.className = "coupon__hint coupon__hint--visible coupon__hint--error";
    }


    private apply_coupon_validation_success(validation_data: { coupon_code: string }): void {
        document.getElementById("coupon_hint_text")!.innerHTML = `<strong>${validation_data.coupon_code}</strong> aplicado — 10% OFF`;
        document.getElementById("coupon_hint")!.className = "coupon__hint coupon__hint--visible coupon__hint--success";
    }


    private update_discount_coupon_name(validation_data: { coupon_code: string }): void {
        const discount_row = document.getElementById("order-summary-discount-row") as HTMLElement | null;
        if (!discount_row) return;
        document.getElementById("order-summary-coupon-name")!.textContent = validation_data.coupon_code;
    }


    private update_discount_value(validation_data: { coupon_code: string }): void {
        const discount_row = document.getElementById("order-summary-discount-row") as HTMLElement | null;
        if (!discount_row) return;
        document.getElementById("order-summary-discount-row")!.querySelector(".order-summary__value--discount")!.textContent = '10% OFF';
    }


    private show_discount_section(): void {
        document.getElementById("order-summary-discount-row")?.classList.remove("is-hidden");
    }


    private update_total_to_discounted_price(): void {
        document.getElementById("order-summary-total-value")!.textContent = this.priceDiscounted;
    }


    private reset_coupon_hint(): void {
        document.getElementById("coupon_hint")!.classList.remove("coupon__hint--visible", "coupon__hint--hidden");
        document.getElementById("coupon_hint")!.classList.add("coupon__hint--hidden");
        document.getElementById("coupon_hint")!.removeAttribute("hidden");
    }


    private hide_discount_section(): void {
        document.getElementById("order-summary-discount-row")?.classList.add("is-hidden");
    }


    private reset_total_to_full_price(): void {
        document.getElementById("order-summary-total-value")!.textContent = this.priceFull;
    }
}


class PaymentPolling {

    private timerIntervalId: ReturnType<typeof setInterval> | null = null;
    private pollIntervalId: ReturnType<typeof setInterval> | null = null;
    private pollStartTime: number = 0;
    private maxWait: number = 0;

    constructor() {}

    public start_polling(on_paid: () => void, on_expired: () => void): void {
        this.maxWait = 2 * 60 * 1000;
        this.pollStartTime = Date.now();
        const timer_element = document.getElementById("payment-modal-timer");
        this.render_timer(timer_element);
        this.timerIntervalId = setInterval(() => { this.render_timer(document.getElementById("payment-modal-timer")); }, 1000);
        void this.check_status(on_paid, on_expired);
        this.pollIntervalId = setInterval(async () => { try { await this.check_status(on_paid, on_expired); } catch {} }, 5000);
    }


    private render_timer(timer_element: HTMLElement | null): void {
        if (!timer_element) return;
        const remaining = this.calculate_remaining_time();
        if (remaining <= 0) { timer_element.textContent = "00:00"; return; }
        timer_element.textContent = this.format_remaining_time(remaining);
    }


    private calculate_remaining_time(): number {
        return this.maxWait - (Date.now() - this.pollStartTime);
    }


    private format_remaining_time(remaining: number): string {
        const total_seconds = Math.ceil(remaining / 1000);
        return `${Math.floor(total_seconds / 60).toString().padStart(2, "0")}:${(total_seconds % 60).toString().padStart(2, "0")}`;
    }


    private async check_status(on_paid: () => void, on_expired: () => void): Promise<void> {
        const response = await fetch("/api/v1/payment/status/", { method: "GET", credentials: "include", headers: { "x-csrftoken": document.querySelector<HTMLInputElement>("[name=csrfmiddlewaretoken]")!.value } });
        if (!response.ok) return;
        const payment_status_data = await response.json();
        if (payment_status_data.status === "PAID") { on_paid(); return; }
        if (Date.now() - this.pollStartTime >= this.maxWait) on_expired();
    }
}


class PaymentModal {

    public polling!: PaymentPolling;

    constructor() {
        this.polling = new PaymentPolling();
        this.setup_copy_button_listener();
        this.setup_confirm_button_listener();
        this.setup_cpf_input_mask();
        this.setup_close_button_listener();
    }


    public async generate_qrcode_pix(): Promise<void> {

        if (!this.validate_cpf_length()) { this.show_cpf_error_message(); return; }
        if (!this.validate_coupon_length()) { this.show_coupon_error_message(); return; }

        const response = await this.request_payment_creation();

        if (!response.ok) {
            const error_text = await this.extract_payment_error_text(response);
            this.handle_payment_creation_error(response.status, error_text);
            return;
        }

        const payment_data = await response.json();

        this.reset_confirm_button_modal();
        this.open_modal_ui();
        this.reset_modal_feedback();

        if (payment_data.coupon) {
            this.show_coupon_modal_row(payment_data);
            this.set_coupon_modal_name(payment_data);
            this.set_coupon_modal_discount(payment_data);
        }

        else {
            this.hide_coupon_modal_ui();
            this.set_full_price_visual();
            this.set_full_price_icon();
            this.set_full_price_text();
        }

        this.clear_qr_code_container();
        this.create_qr_code_canvas();
        this.draw_qr_code(payment_data.qr_code);
        this.set_qr_code_value(payment_data.qr_code);
        this.set_modal_waiting_state();

        this.polling.start_polling(
            () => { this.handle_payment_paid(); },
            () => { this.handle_payment_expired(); }
        );
    }


    private validate_cpf_length(): boolean {
        const cpf_input = (document.getElementById("cpf_input") as HTMLInputElement)!.value.trim();
        return cpf_input.length >= 11;
    }


    private validate_coupon_length(): boolean {
        const coupon_code = (document.getElementById("coupon_input") as HTMLInputElement)!.value.trim();
        return coupon_code.length === 0 || (coupon_code.length >= 6 && coupon_code.length <= 10);
    }


    private show_cpf_error_message(): void {
        const cpf_error_element = document.getElementById("cpf_error") as HTMLElement | null;
        const cpf_error_text_element = document.getElementById("cpf_error_text") as HTMLElement | null;
        if (!cpf_error_element || !cpf_error_text_element) return;
        document.getElementById("cpf_error_text")!.textContent = "CPF/CNPJ é obrigatório. Digite pelo menos 11 números.";
        document.getElementById("cpf_error")!.classList.add("cpf-field__error--visible");
    }


    private show_coupon_error_message(): void {
        const coupon_hint_element = document.getElementById("coupon_hint") as HTMLElement | null;
        const coupon_hint_text_element = document.getElementById("coupon_hint_text") as HTMLElement | null;
        if (!coupon_hint_element || !coupon_hint_text_element) return;
        document.getElementById("coupon_hint_text")!.textContent = "Cupom inválido — confira o código ou deixe em branco.";
        this.set_coupon_error_classes(coupon_hint_element);
    }


    private set_coupon_error_classes(coupon_hint_element: HTMLElement): void {
        coupon_hint_element.className = "coupon__hint coupon__hint--visible coupon__hint--error";
        coupon_hint_element.removeAttribute("hidden");
    }


    public handle_payment_paid(): void {
        this.apply_payment_feedback_classes();
        this.set_modal_feedback_icon();
        this.set_modal_feedback_text();
        this.switch_modal_to_paid();
        setTimeout(() => { window.location.href = "/automation/"; }, 5000);
    }


    public handle_payment_expired(): void {
        this.show_payment_expired();
        setTimeout(() => { this.close_modal_redirect_payment(); }, 1000);
    }


    private setup_copy_button_listener(): void {
        (document.getElementById("payment-modal-copy-button") as HTMLButtonElement | null)?.addEventListener("click", async () => {
            await this.copy_qr_code_clipboard();
        });
    }

    private setup_close_button_listener(): void {
        (document.getElementById("payment-modal-close-button") as HTMLButtonElement | null)?.addEventListener("click", () => {
            (document.getElementById("payment-modal"))?.classList.remove("active");
            (document.getElementById("payment-modal"))?.setAttribute("aria-hidden", "true");
        });
    }

    private setup_confirm_button_listener(): void {
        (document.getElementById("confirmar_assinatura") as HTMLButtonElement | null)?.addEventListener("click", async (event) => {
            event.preventDefault();
            await this.generate_qrcode_pix();
        });
    }

    private setup_cpf_input_mask(): void {
        const cpf_input_element = document.getElementById("cpf_input") as HTMLInputElement | null;
        cpf_input_element?.addEventListener("input", (event) => {
            const input_element = event.target as HTMLInputElement;
            input_element.value = input_element.value.replace(/[^0-9]/g, "");
        });
    }


    private handle_payment_creation_error(status: number, error_text: string): void {
        if (status === 400) this.show_cpf_invalid_error(error_text);
        else if (status === 409) this.show_payment_already_active();
        else this.show_generic_payment_error(error_text);
        this.reset_confirm_button_modal();
    }


    private async request_payment_creation(): Promise<Response> {
        const csrf_token = document.querySelector<HTMLInputElement>("[name=csrfmiddlewaretoken]")!.value;
        const URL = "/api/v1/payment/create/pix";
        const headers = { "content-type": "application/json", "x-csrftoken": csrf_token };
        const coupon_code = (document.getElementById("coupon_input") as HTMLInputElement)!.value.trim().toUpperCase();
        const cpf_input = (document.getElementById("cpf_input") as HTMLInputElement)!.value.trim();
        const body = JSON.stringify({ coupon_code, payer_tax_number: cpf_input });
        return await fetch(URL, { method: "POST", credentials: "include", headers, body });
    }


    private async extract_payment_error_text(response: Response): Promise<string> {
        const payment_error_data = await response.json();
        if (payment_error_data.error) return payment_error_data.error;
        if (payment_error_data.message) return payment_error_data.message;
        return "";
    }


    private show_cpf_invalid_error(error_text: string): void {
        const cpf_error_element = document.getElementById("cpf_error") as HTMLElement | null;
        const cpf_error_text_element = document.getElementById("cpf_error_text") as HTMLElement | null;
        if (!cpf_error_element || !cpf_error_text_element) return;
        document.getElementById("cpf_error_text")!.textContent = error_text;
        document.getElementById("cpf_error")!.classList.add("cpf-field__error--visible");
    }


    private show_payment_already_active(): void {
        document.getElementById("payment-already-active")?.removeAttribute("hidden");
        const confirm_button_element = document.getElementById("confirmar_assinatura") as HTMLButtonElement | null;
        if (confirm_button_element) {
            confirm_button_element.disabled = true;
            confirm_button_element.textContent = "Confirmar assinatura";
        }
    }


    private show_generic_payment_error(error_text: string): void {
        document.getElementById("payment_error_text")!.textContent = error_text;
        document.getElementById("payment_error")?.classList.add("is-visible");
    }


    private reset_confirm_button_modal(): void {
        const confirm_button_element = document.getElementById("confirmar_assinatura") as HTMLButtonElement | null;
        if (confirm_button_element) {
            confirm_button_element.disabled = false;
            confirm_button_element.textContent = "Confirmar assinatura";
        }
    }


    private open_modal_ui(): void {
        document.getElementById("payment-modal")?.classList.add("active");
        document.getElementById("payment-modal")?.setAttribute("aria-hidden", "false");
        document.getElementById("payment-modal")?.setAttribute("data-state", "creating");
    }


    private set_modal_waiting_state(): void {
        document.getElementById("payment-modal")?.setAttribute("data-state", "waiting");
    }


    private reset_modal_feedback(): void {
        const modal_feedback_element = document.getElementById("payment-modal-feedback") as HTMLElement | null;
        if (!modal_feedback_element) return;
        document.getElementById("payment-modal-feedback")!.classList.remove("payment-modal__feedback--visible", "payment-modal__feedback--success", "payment-modal__feedback--warning");
        document.getElementById("payment-modal-feedback")!.setAttribute("hidden", "");
    }


    private show_coupon_modal_row(payment_data: { coupon: string }): void {
        document.getElementById("payment-modal-coupon-line")?.removeAttribute("hidden");
        document.getElementById("payment-modal-discount-row")?.removeAttribute("hidden");
    }


    private set_coupon_modal_name(payment_data: { coupon: string }): void {
        const coupon_modal_line_element = document.getElementById("payment-modal-coupon-line") as HTMLElement | null;
        if (coupon_modal_line_element?.querySelector(".payment-modal__row-label")) coupon_modal_line_element!.querySelector(".payment-modal__row-label")!.textContent = `Cupom ${payment_data.coupon}`;
    }


    private set_coupon_modal_discount(payment_data: { coupon: string }): void {
        const coupon_modal_line_element = document.getElementById("payment-modal-coupon-line") as HTMLElement | null;
        if (coupon_modal_line_element?.querySelector(".payment-modal__row-val--up")) coupon_modal_line_element!.querySelector(".payment-modal__row-val--up")!.textContent = `10% OFF`;
    }


    private hide_coupon_modal_ui(): void {
        document.getElementById("payment-modal-coupon-line")?.setAttribute("hidden", "");
    }


    private set_full_price_visual(): void {
        const modal_feedback_element = document.getElementById("payment-modal-feedback") as HTMLElement | null;
        const modal_feedback_icon_element = document.getElementById("payment-modal-feedback-icon") as SVGSVGElement | null;
        if (!modal_feedback_element || !modal_feedback_icon_element) return;
        document.getElementById("payment-modal-feedback")!.classList.add("payment-modal__feedback--visible", "payment-modal__feedback--warning");
        document.getElementById("payment-modal-feedback")!.removeAttribute("hidden");
    }


    private set_full_price_icon(): void {
        document.getElementById("payment-modal-feedback-icon")!.innerHTML = '<circle cx="12" cy="12" r="10"/><line x1="12" y1="8" x2="12" y2="12"/><line x1="12" y1="16" x2="12.01" y2="16"/>';
    }


    private set_full_price_text(): void {
        document.getElementById("payment-modal-feedback-text")!.textContent = "Valor cheio";
    }


    private clear_qr_code_container(): void {
        const qr_code_container = document.getElementById("qrcode_image");
        if (!qr_code_container) return;
        document.getElementById("qrcode_image")!.innerHTML = "";
    }


    private create_qr_code_canvas(): void {
        const qr_code_container = document.getElementById("qrcode_image");
        if (!qr_code_container) return;
        const qr_code_canvas = document.createElement("canvas");
        document.getElementById("qrcode_image")!.appendChild(qr_code_canvas);
    }


    private draw_qr_code(qr_code: string): void {
        const qr_code_canvas_element = document.getElementById("qrcode_image")?.querySelector("canvas") as HTMLCanvasElement | null;
        if (!qr_code_canvas_element) return;
        QRCode.toCanvas(qr_code_canvas_element, qr_code, { width: 256 });
    }


    private set_qr_code_value(qr_code: string): void {
        document.getElementById("payment-modal-code-value")!.textContent = qr_code;
    }


    private apply_payment_feedback_classes(): void {
        const modal_feedback_element = document.getElementById("payment-modal-feedback");
        if (!modal_feedback_element) return;
        document.getElementById("payment-modal-feedback")!.classList.remove("payment-modal__feedback--hidden", "payment-modal__feedback--warning");
        document.getElementById("payment-modal-feedback")!.classList.add("payment-modal__feedback--visible", "payment-modal__feedback--success");
        document.getElementById("payment-modal-feedback")!.removeAttribute("hidden");
    }


    private set_modal_feedback_icon(): void {
        document.getElementById("payment-modal-feedback-icon")!.innerHTML = '<circle cx="12" cy="12" r="10"/><line x1="9" y1="12" x2="12" y2="15"/><line x1="12" y1="15" x2="15" y2="9"/>';
    }


    private set_modal_feedback_text(): void {
        document.getElementById("payment-modal-feedback-text")!.textContent = "Pagamento confirmado";
    }


    private switch_modal_to_paid(): void {
        document.querySelector(".payment-modal__state--waiting")?.setAttribute("hidden", "");
        document.querySelector(".payment-modal__state--paid")?.removeAttribute("hidden");
        document.getElementById("payment-modal")?.setAttribute("data-state", "paid");
    }


    private show_payment_expired(): void {
        document.querySelector(".payment-modal__state--waiting")?.setAttribute("hidden", "");
        document.querySelector(".payment-modal__state--expired")?.removeAttribute("hidden");
        document.getElementById("payment-modal")?.setAttribute("data-state", "expired");
    }


    private close_modal_redirect_payment(): void {
        document.getElementById("payment-modal")?.classList.remove("active");
        document.getElementById("payment-modal")?.setAttribute("aria-hidden", "true");
        window.location.href = "/payment/";
    }


    private async copy_qr_code_clipboard(): Promise<void> {
        const qr_code_value_element = document.getElementById("payment-modal-code-value");
        if (!qr_code_value_element) return;
        await navigator.clipboard.writeText(document.getElementById("payment-modal-code-value")!.textContent);
        document.getElementById("payment-modal-copy-text")!.textContent = "Copiado!";
    }
}


document.addEventListener("DOMContentLoaded", async () => {
    new ValidateCupom();
    new PaymentModal();
});
