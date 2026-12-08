class AffiliateRegistrationController {

    private readonly form: HTMLFormElement;
    private readonly formErrorDiv: HTMLDivElement;
    private readonly formErrorText: HTMLSpanElement;
    private readonly modalOverlay: HTMLDivElement;
    private readonly modalCloseBtn: HTMLButtonElement;
    private readonly openPanelBtn: HTMLAnchorElement | null;
    private readonly affiliateError: HTMLDivElement | null;
    private readonly descriptionInput: HTMLTextAreaElement | null;
    private readonly charCounter: HTMLElement | null;
    private readonly charCounterWrapper: HTMLElement | null;
    private readonly submitBtn: HTMLButtonElement | null;
    private readonly btnSpinner: HTMLElement | null;
    private errorTimer: number | null;
    private releaseTrap: (() => void) | null;
    private static readonly maxDescriptionChars: number = 300;

    constructor() {
        this.form = document.getElementById('affiliate-form') as HTMLFormElement;
        this.formErrorDiv = document.getElementById('form-error') as HTMLDivElement;
        this.formErrorText = document.getElementById('form-error-text') as HTMLSpanElement;
        this.modalOverlay = document.getElementById('modal-overlay') as HTMLDivElement;
        this.modalCloseBtn = document.getElementById('modal-close-button') as HTMLButtonElement;
        this.openPanelBtn = document.getElementById('open-panel-btn') as HTMLAnchorElement | null;
        this.affiliateError = document.getElementById('affiliate-error') as HTMLDivElement | null;
        this.descriptionInput = document.getElementById('description') as HTMLTextAreaElement | null;
        this.charCounter = document.getElementById('char-counter-count') as HTMLElement | null;
        this.charCounterWrapper = this.charCounter?.closest('.form-field__char-counter') as HTMLElement | null;
        this.submitBtn = document.getElementById('submit-button') as HTMLButtonElement | null;
        this.btnSpinner = this.submitBtn?.querySelector('.button__spinner') as HTMLElement | null;
        this.errorTimer = null;
        this.releaseTrap = null;
        this.initialize();
    }

    public initialize(): void { this.bindEventListeners(); this.setLoadingState(false); this.updateCharacterCounter(); }

    public async handleFormSubmit(event: SubmitEvent): Promise<void> { event.preventDefault();

        const liquidAddress = this.getLiquidAddressValue();
        const couponCode = this.getCouponValue();
        const promotionDescription = this.getDescriptionValue();
        const termsAccepted = this.getTermsChecked();

        if (!this.areRequiredFieldsFilled(liquidAddress, couponCode, promotionDescription)) {
            this.showFormError('All fields are required.');
            return;
        }

        if (!this.isLiquidAddressValid(liquidAddress)) {
            this.showFormError('The address must start with lq1 (Liquid Network).');
            this.focusLiquidAddressInput();
            return;
        }

        if (!this.isCouponValid(couponCode)) {
            this.showFormError('The coupon must have at least 3 characters.');
            this.focusCouponInput();
            return;
        }

        if (!this.isDescriptionValid(promotionDescription)) {
            this.showFormError('The description must have at least 10 characters.');
            this.focusDescriptionInput();
            return;
        }

        if (!termsAccepted) {
            this.showFormError('You must accept the terms.');
            this.focusTermsInput();
            return;
        }

        const csrfToken = this.getCsrfToken();
        const payload = this.buildRegistrationPayload(liquidAddress, couponCode, promotionDescription);
        this.setLoadingState(true);
        this.hideBackendError();

        try {

            const response = await this.registerAffiliate(csrfToken, payload);

            if (!response.ok) {
                const responseData = await response.json();
                this.showBackendError(responseData.error || 'Error registering affiliate application.');
                return;
            }

            this.openModalWindow();
            this.resetFormAndCounters();
        }

        catch {
            this.showBackendError('Connection error. Try again.');
        }

        finally {
            this.setLoadingState(false);
        }
    }

    public async handleOpenPanelClick(event: MouseEvent): Promise<void> { event.preventDefault();

        const csrfToken = this.getCsrfToken();
        const response = await this.validateExistingAffiliation(csrfToken);

        if (response.ok) {
            this.navigateToAffiliateDashboard();
            return;
        }

        this.showAffiliateError('You are not registered as an affiliate yet. Complete your registration below.');
    }

    private bindEventListeners(): void {
        this.modalCloseBtn.addEventListener('click', () => this.closeModalWindow());

        this.modalOverlay.addEventListener('click', (event: MouseEvent) => {
            if (event.target === this.modalOverlay) this.closeModalWindow();
        });

        document.addEventListener('keydown', (event: KeyboardEvent) => {
            if (event.key === 'Escape' && !this.modalOverlay.hidden) this.closeModalWindow();
        });

        this.openPanelBtn?.addEventListener('click', (event: MouseEvent) => { this.handleOpenPanelClick(event); });
        this.descriptionInput?.addEventListener('input', () => this.updateCharacterCounter());
        this.form?.addEventListener('submit', (event: SubmitEvent) => { this.handleFormSubmit(event); });
    }

    private showFormError(message: string): void {
        if (this.errorTimer) { clearTimeout(this.errorTimer); }
        this.formErrorText.textContent = message;
        this.formErrorDiv.hidden = false;
        this.errorTimer = window.setTimeout(() => { this.formErrorDiv.hidden = true; }, 5000);
    }

    private showBackendError(message: string): void {
        const errorDiv = document.getElementById('backend-error') as HTMLDivElement | null;
        const errorText = document.getElementById('backend-error-text') as HTMLSpanElement | null;
        if (!errorDiv || !errorText) return;
        this.displayBackendError(errorDiv, errorText, message);
    }

    private displayBackendError(errorDiv: HTMLDivElement, errorText: HTMLSpanElement, message: string): void {
        errorText.textContent = message;
        errorDiv.hidden = false;
        errorDiv.classList.add('visible');
    }

    private hideBackendError(): void {
        const errorDiv = document.getElementById('backend-error') as HTMLDivElement | null;
        if (!errorDiv) return;
        errorDiv.hidden = true;
        errorDiv.classList.remove('visible');
    }

    private showAffiliateError(message: string): void {
        if (!this.affiliateError) return;
        this.setAffiliateErrorText(message);
        this.affiliateError.hidden = false;
        this.affiliateError.classList.add('visible');
        this.scheduleAffiliateErrorHide();
    }

    private setAffiliateErrorText(message: string): void {
        const errorText = this.affiliateError!.querySelector('.feedback-message__text') as HTMLSpanElement | null;
        if (errorText) errorText.textContent = message;
    }

    private scheduleAffiliateErrorHide(): void {
        window.setTimeout(() => { this.hideAffiliateError(); }, 5000);
    }

    private hideAffiliateError(): void {
        if (!this.affiliateError) return;
        this.affiliateError.hidden = true;
        this.affiliateError.classList.remove('visible');
    }

    private openModalWindow(): void {
        this.modalOverlay.hidden = false;
        document.body.style.overflow = 'hidden';
        this.modalCloseBtn.focus();
        this.activateFocusTrap();
    }

    private activateFocusTrap(): void {
        const modalElement = this.modalOverlay.querySelector('.modal') as HTMLElement | null;
        if (modalElement) {
            this.releaseTrap = this.setupFocusTrap(modalElement);
        }
    }

    private closeModalWindow(): void {
        this.modalOverlay.hidden = true;
        document.body.style.overflow = '';
        this.releaseTrap?.();
        this.releaseTrap = null;
    }

    private setupFocusTrap(modalElement: HTMLElement): () => void {
        const focusable = this.getFocusableElements(modalElement);
        const first = focusable[0];
        const last = focusable[focusable.length - 1];
        const handleKeydown = (event: KeyboardEvent): void => this.handleFocusTrapKeydown(event, first, last);
        modalElement.addEventListener('keydown', handleKeydown);
        return (): void => modalElement.removeEventListener('keydown', handleKeydown);
    }

    private getFocusableElements(modalElement: HTMLElement): NodeListOf<HTMLElement> {
        return modalElement.querySelectorAll(
            'button, [href], input, select, textarea, [tabindex]:not([tabindex="-1"])'
        ) as NodeListOf<HTMLElement>;
    }

    private handleFocusTrapKeydown(event: KeyboardEvent, first: HTMLElement, last: HTMLElement): void {
        if (event.key !== 'Tab') return;
        const shouldWrap = event.shiftKey ? document.activeElement === first : document.activeElement === last;
        if (!shouldWrap) return;
        event.preventDefault();
        (event.shiftKey ? last : first).focus();
    }

    private getCsrfToken(): string {
        const csrfElement = document.querySelector('[name=csrfmiddlewaretoken]') as HTMLInputElement | null;
        return csrfElement?.value || '';
    }

    private async validateExistingAffiliation(csrfToken: string): Promise<Response> {
        return await fetch('/api/v1/affiliates/validate', { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-CSRFToken': csrfToken, }, credentials: 'same-origin', });
    }

    private navigateToAffiliateDashboard(): void {
        window.location.href = '/affiliate/dashboard/';
    }

    private getLiquidAddressValue(): string {
        const input = document.getElementById('liquid-address') as HTMLInputElement | null;
        return input?.value.trim() || '';
    }

    private getCouponValue(): string {
        const input = document.getElementById('coupon') as HTMLInputElement | null;
        return input?.value.trim() || '';
    }

    private getDescriptionValue(): string {
        const input = document.getElementById('description') as HTMLTextAreaElement | null;
        return input?.value.trim() || '';
    }

    private getTermsChecked(): boolean {
        const input = document.getElementById('terms') as HTMLInputElement | null;
        return input?.checked || false;
    }

    private areRequiredFieldsFilled(liquid: string, coupon: string, description: string): boolean {
        return liquid !== '' && coupon !== '' && description !== '';
    }

    private isLiquidAddressValid(address: string): boolean {
        return address.toLowerCase().startsWith('lq1') && address.replace('liquid:', '').length >= 20;
    }

    private isCouponValid(coupon: string): boolean {
        return coupon.length >= 3;
    }

    private isDescriptionValid(description: string): boolean {
        return description.length >= 10;
    }

    private focusLiquidAddressInput(): void {
        const input = document.getElementById('liquid-address') as HTMLInputElement | null;
        input?.focus();
    }

    private focusCouponInput(): void {
        const input = document.getElementById('coupon') as HTMLInputElement | null;
        input?.focus();
    }

    private focusDescriptionInput(): void {
        const input = document.getElementById('description') as HTMLTextAreaElement | null;
        input?.focus();
    }

    private focusTermsInput(): void {
        const input = document.getElementById('terms') as HTMLInputElement | null;
        input?.focus();
    }

    private buildRegistrationPayload(liquid: string, coupon: string, description: string): Record<string, string> {
        return {
            liquid_address: liquid,
            coupon: coupon.toUpperCase().replace(/\s/g, ''),
            promotion_description: description,
        };
    }

    private async registerAffiliate(csrfToken: string, payload: Record<string, string>): Promise<Response> {
        return await fetch('/api/v1/affiliates/register', { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-CSRFToken': csrfToken, }, body: JSON.stringify(payload), });
    }

    private setLoadingState(isLoading: boolean): void {
        if (!this.submitBtn) return;
        this.submitBtn.classList.toggle('button--loading', isLoading);
        this.submitBtn.disabled = isLoading;
        
        if (this.btnSpinner) {
            this.btnSpinner.style.display = isLoading ? 'block' : 'none';
        }
    }

    private resetFormAndCounters(): void {
        this.form?.reset();
        this.updateCharacterCounter();
    }

    private updateCharacterCounter(): void {
        if (!this.descriptionInput || !this.charCounter) return;
        const length = this.descriptionInput.value.length;
        this.charCounter.textContent = String(length);
        this.applyCounterValidationClasses(length);
    }

    private applyCounterValidationClasses(length: number): void {
        if (!this.charCounterWrapper) return;
        const isValid = this.isDescriptionLengthValid(length);
        this.charCounterWrapper.classList.toggle('form-field__char-counter--valid', isValid);
        this.charCounterWrapper.classList.toggle('form-field__char-counter--invalid', !isValid);
    }

    private isDescriptionLengthValid(length: number): boolean {
        return length >= 10;
    }
}

document.addEventListener('DOMContentLoaded', (): void => {
    new AffiliateRegistrationController();
});
