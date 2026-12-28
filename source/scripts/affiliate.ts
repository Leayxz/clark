class AffiliateRegister {

    private errorTimer: number | null = null;
    private releaseTrap: (() => void) | null = null;
    private static readonly liquidAddressLength: number = 100;
    private static readonly couponMinLength: number = 5;
    private static readonly couponMaxLength: number = 15;
    private static readonly promotionDescriptionMinLength: number = 100;
    private static readonly promotionDescriptionMaxLength: number = 300;

    constructor() { this.setupEventListeners(); }

    public async handleFormSubmit(event: SubmitEvent): Promise<void> { event.preventDefault();

        const liquidAddress = this.getLiquidAddressValue();
        const couponCode = this.getCouponValue();
        const promotionDescription = this.getPromotionDescriptionValue();
        const termsAccepted = this.getTermsChecked();
        const fieldError = this.validateRegistrationFields(liquidAddress, couponCode, promotionDescription, termsAccepted);

        if (fieldError) {
            this.showFormError(fieldError.message);
            this.focusField(fieldError.field);
            return;
        }

        this.setSubmitButtonLoadingState(true);
        this.hideBackendError();

        const response = await this.registerAffiliate(liquidAddress, couponCode, promotionDescription);

        if (!response.ok) {
            const responseData = await response.json();
            this.showBackendError(responseData.error);
            this.setSubmitButtonLoadingState(false);
            return;
        }

        this.openSuccessModal();
        this.resetFormAndCharacterCounter();
        this.setSubmitButtonLoadingState(false);
    }


    private setupEventListeners(): void {
        (document.querySelector('.affiliate-modal__close-button') as HTMLButtonElement).addEventListener('click', () => this.closeModal());

        const modalOverlay = document.querySelector('.affiliate-modal__overlay') as HTMLDivElement;
        modalOverlay.addEventListener('click', (event: MouseEvent) => {
            if (event.target === modalOverlay) this.closeModal();
        });

        document.addEventListener('keydown', (event: KeyboardEvent) => {
            if (event.key === 'Escape' && !this.getModalOverlay().hidden) this.closeModal();
        });

        (document.querySelector('.affiliate-form__input--promotion') as HTMLTextAreaElement | null)?.addEventListener('input', () => this.updateCharacterCounter());
        (document.querySelector('.affiliate-form') as HTMLFormElement).addEventListener('submit', (event: SubmitEvent) => { this.handleFormSubmit(event); });
    }


    private showFormError(message: string): void {
        if (this.errorTimer) { clearTimeout(this.errorTimer); }
        const formErrorText = document.querySelector('.affiliate-form__error-text') as HTMLSpanElement;
        const formErrorDiv = document.querySelector('.affiliate-form__error') as HTMLDivElement;
        if (!formErrorText || !formErrorDiv) return;
        formErrorText.textContent = message;
        formErrorDiv.hidden = false;
        this.errorTimer = window.setTimeout(() => { this.hideFormErrorBanner(); }, 5000);
    }


    private hideFormErrorBanner(): void {
        const formErrorDiv = document.querySelector('.affiliate-form__error') as HTMLDivElement;
        if (!formErrorDiv) return;
        formErrorDiv.hidden = true;
    }


    private showBackendError(message: string): void {
        const backendErrorDiv = document.querySelector('.affiliate-form__backend-error') as HTMLDivElement;
        const backendErrorText = document.querySelector('.affiliate-form__backend-error-text') as HTMLSpanElement;
        if (!backendErrorDiv || !backendErrorText) return;
        this.displayBackendError(backendErrorDiv, backendErrorText, message);
    }


    private displayBackendError(errorDiv: HTMLDivElement, errorText: HTMLSpanElement, message: string): void {
        errorText.textContent = message;
        errorDiv.hidden = false;
        errorDiv.classList.add('visible');
    }


    private hideBackendError(): void {
        const backendErrorDiv = document.querySelector('.affiliate-form__backend-error') as HTMLDivElement;
        if (!backendErrorDiv) return;
        backendErrorDiv.hidden = true;
        backendErrorDiv.classList.remove('visible');
    }


    private openSuccessModal(): void {
        const modalOverlay = this.getModalOverlay();
        modalOverlay.hidden = false;
        document.body.classList.add('body--no-scroll');
        const modalCloseBtn = document.querySelector('.affiliate-modal__close-button') as HTMLButtonElement;
        modalCloseBtn.focus();
        this.activateFocusTrap(modalOverlay);
    }


    private activateFocusTrap(modalOverlay: HTMLDivElement): void {
        const modalElement = modalOverlay.querySelector('.affiliate-modal') as HTMLElement | null;
        if (modalElement) { this.releaseTrap = this.setupFocusTrap(modalElement); }
    }


    private closeModal(): void {
        const modalOverlay = this.getModalOverlay();
        modalOverlay.hidden = true;
        document.body.classList.remove('body--no-scroll');
        this.releaseTrap?.();
        this.releaseTrap = null;
    }


    private getModalOverlay(): HTMLDivElement {
        return document.querySelector('.affiliate-modal__overlay') as HTMLDivElement;
    }


    private setupFocusTrap(modalElement: HTMLElement): () => void {
        const focusable = modalElement.querySelectorAll('button, [href], input, select, textarea, [tabindex]:not([tabindex="-1"])') as NodeListOf<HTMLElement>;
        const first = focusable[0];
        const last = focusable[focusable.length - 1];
        const handleKeydown = (event: KeyboardEvent): void => this.handleFocusTrapKeydown(event, first, last);
        modalElement.addEventListener('keydown', handleKeydown);
        return (): void => modalElement.removeEventListener('keydown', handleKeydown);
    }


    private handleFocusTrapKeydown(event: KeyboardEvent, first: HTMLElement, last: HTMLElement): void {
        if (event.key !== 'Tab') return;
        const shouldWrap = event.shiftKey ? document.activeElement === first : document.activeElement === last;
        if (!shouldWrap) return;
        event.preventDefault();
        (event.shiftKey ? last : first).focus();
    }


    private registerAffiliate(liquidAddress: string, couponCode: string, promotionDescription: string): Promise<Response> {

        const csrfToken = document.querySelector<HTMLInputElement>('[name=csrfmiddlewaretoken]')!.value;
        const payload = {liquid_address: liquidAddress, coupon: couponCode.toUpperCase().replace(/\\s/g, ''), promotion_description: promotionDescription};

        return fetch('/api/v1/affiliates/register', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json', 'X-CSRFToken': csrfToken },
            body: JSON.stringify(payload),
        });
    }


    private getLiquidAddressValue(): string {
        return (document.querySelector('.affiliate-form__input--liquid') as HTMLInputElement)!.value.trim();
    }


    private getCouponValue(): string {
        return (document.querySelector('.affiliate-form__input--coupon') as HTMLInputElement)!.value.trim();
    }


    private getPromotionDescriptionValue(): string {
        return (document.querySelector('.affiliate-form__input--promotion') as HTMLTextAreaElement)!.value.trim();
    }


    private getTermsChecked(): boolean {
        return (document.querySelector('.affiliate-form__checkbox--terms') as HTMLInputElement)!.checked;
    }


    private validateRegistrationFields(liquidAddress: string, couponCode: string, promotionDescription: string, termsAccepted: boolean): { field: string; message: string } | null {

        if (!liquidAddress) {
            return { field: 'liquid_address', message: 'Endereço Liquid Network é obrigatório.' };
        }

        if (!liquidAddress.toLowerCase().startsWith('lq1')) {
            return { field: 'liquid_address', message: 'O endereço deve começar com lq1.' };
        }

        if (liquidAddress.length !== AffiliateRegister.liquidAddressLength) {
            return { field: 'liquid_address', message: 'O endereço Liquid deve ter exatamente 100 caracteres.' };
        }

        if (!couponCode) {
            return { field: 'coupon', message: 'Um cupom é obrigatório.' };
        }

        if (couponCode.length < AffiliateRegister.couponMinLength || couponCode.length > AffiliateRegister.couponMaxLength) {
            return { field: 'coupon', message: 'O cupom deve ter entre 5 e 15 caracteres.' };
        }

        if (!promotionDescription) {
            return { field: 'promotion_description', message: 'Obrigatório: Onde e como será feita a divulgação?' };
        }

        if (promotionDescription.length < AffiliateRegister.promotionDescriptionMinLength || promotionDescription.length > AffiliateRegister.promotionDescriptionMaxLength) {
            return { field: 'promotion_description', message: 'A descrição deve ter entre 100 e 300 caracteres.' };
        }

        if (!termsAccepted) {
            return { field: 'terms', message: 'Você precisa aceitar os termos.' };
        }

        return null;
    }


    private focusField(field: string): void {
        if (field === 'liquid_address') { (document.querySelector('.affiliate-form__input--liquid') as HTMLElement)!.focus(); return; }
        if (field === 'coupon') { (document.querySelector('.affiliate-form__input--coupon') as HTMLElement)!.focus(); return; }
        if (field === 'promotion_description') { (document.querySelector('.affiliate-form__input--promotion') as HTMLElement)!.focus(); return; }
        if (field === 'terms') { (document.querySelector('.affiliate-form__checkbox--terms') as HTMLElement)!.focus(); }
    }


    private setSubmitButtonLoadingState(isLoading: boolean): void {

        const submitButton = document.querySelector('.affiliate-form__submit-button') as HTMLButtonElement;

        if (submitButton) {
            submitButton.classList.toggle('button--loading', isLoading);
            submitButton.disabled = isLoading;
        }

        const buttonSpinner = submitButton.querySelector('.button__spinner') as HTMLElement | null;
        if (buttonSpinner) {
            buttonSpinner.classList.toggle('button__spinner--visible', isLoading);
        }
    }


    private resetFormAndCharacterCounter(): void {
        (document.querySelector('.affiliate-form') as HTMLFormElement).reset();
        this.updateCharacterCounter();
    }


    private updateCharacterCounter(): void {
        const descriptionInput = document.querySelector('.affiliate-form__input--promotion') as HTMLTextAreaElement | null;
        if (!descriptionInput) return;
        const charCounter = document.querySelector('.affiliate-form__char-counter-count') as HTMLElement;
        if (!charCounter) return;
        const length = descriptionInput.value.length;
        charCounter.textContent = String(length);
        this.applyCharacterCounterValidationClasses(length);
    }


    private applyCharacterCounterValidationClasses(length: number): void {
        const charCounter = document.querySelector('.affiliate-form__char-counter-count') as HTMLElement;
        if (!charCounter) return;
        const charCounterWrapper = charCounter.closest('.affiliate-form__char-counter') as HTMLElement | null;
        if (!charCounterWrapper) return;
        const isValid = this.isPromotionDescriptionLengthValid(length);
        charCounterWrapper.classList.toggle('form-field__char-counter--valid', isValid);
        charCounterWrapper.classList.toggle('form-field__char-counter--invalid', !isValid);
    }


    private isPromotionDescriptionLengthValid(length: number): boolean {
        return length >= AffiliateRegister.promotionDescriptionMinLength;
    }
}


class AffiliateDashboard {

    constructor() { this.setupEventListeners(); }

    public async handleOpenPanelClick(event: MouseEvent): Promise<void> { event.preventDefault();
        const response = await this.validateExistingAffiliation();
        if (response.ok) { this.navigateToAffiliateDashboardPage(); return; }
        this.showNotRegisteredError('Você ainda não está registrado como afiliado. Complete seu cadastro abaixo.');
    }


    private setupEventListeners(): void {
        const openPanelButton = document.querySelector('.affiliate-hero__open-button') as HTMLAnchorElement | null;
        openPanelButton?.addEventListener('click', (event: MouseEvent) => { this.handleOpenPanelClick(event); });
    }


    private validateExistingAffiliation(): Promise<Response> {
        const csrfToken = document.querySelector<HTMLInputElement>('[name=csrfmiddlewaretoken]')!.value;
        return fetch('/api/v1/affiliates/validate', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json', 'X-CSRFToken': csrfToken },
            credentials: 'same-origin',
        });
    }


    private navigateToAffiliateDashboardPage(): void {
        window.location.href = '/affiliate/dashboard/';
    }


    private showNotRegisteredError(message: string): void {
        const affiliateError = document.querySelector('.affiliate-hero__error') as HTMLDivElement | null;
        if (!affiliateError) return;
        this.setNotRegisteredErrorText(affiliateError, message);
        affiliateError.hidden = false;
        affiliateError.classList.add('visible');
        this.scheduleNotRegisteredErrorHide(affiliateError);
    }


    private setNotRegisteredErrorText(affiliateError: HTMLDivElement, message: string): void {
        const errorText = affiliateError.querySelector('.feedback-message__text') as HTMLSpanElement;
        if (!errorText) return;
        errorText.textContent = message;
    }


    private scheduleNotRegisteredErrorHide(affiliateError: HTMLDivElement): void {
        window.setTimeout(() => { this.hideNotRegisteredError(affiliateError); }, 5000);
    }


    private hideNotRegisteredError(affiliateError: HTMLDivElement): void {
        affiliateError.hidden = true;
        affiliateError.classList.remove('visible');
    }
}


document.addEventListener('DOMContentLoaded', (): void => {
    new AffiliateRegister();
    new AffiliateDashboard();
});
