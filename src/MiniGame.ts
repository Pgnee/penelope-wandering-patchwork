export interface MiniGame {
    name: string;
    description: string;
    play(): void; // Play the mini-game
    rewardCurrency: number; // Currency earned from playing the mini-game
}

export class BaseMiniGame implements MiniGame {
    name: string;
    description: string;
    rewardCurrency: number;

    constructor(name: string, description: string, rewardCurrency: number) {
        this.name = name;
        this.description = description;
        this.rewardCurrency = rewardCurrency;
    }

    play(): void {
        console.log(`Playing ${this.name}: ${this.description}`);
        // Automatically earn currency for playing the mini-game
        BaseCurrencySystem.prototype.earnCurrency.call(this, this.rewardCurrency);
    }
}