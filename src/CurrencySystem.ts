export interface CurrencySystem {
    currency: number;
    earnCurrency(amount: number): void;
    spendCurrency(amount: number, forWhat: string): boolean;
}

export class BaseCurrencySystem implements CurrencySystem {
    currency: number = 0;

    earnCurrency(amount: number): void {
        if (amount > 0) {
            this.currency += amount;
            console.log(`Earned ${amount} currency. Total: ${this.currency}.`);
        } else {
            console.warn("Cannot earn a non-positive amount of currency.");
        }
    }

    spendCurrency(amount: number, forWhat: string): boolean {
        if (amount > 0 && this.currency >= amount) {
            this.currency -= amount;
            console.log(`Spent ${amount} currency on ${forWhat}. Remaining: ${this.currency}.`);
            return true;
        } else {
            console.warn("Insufficient funds or invalid spend amount.");
            return false;
        }
    }
}