export interface Building {
    name: string;
    type: string; // e.g., House, Tent, etc.
    level: number; // Level of the building (e.g., 1 for small, 3 for large)
    decorations: string[]; // List of decorations in the building
    buildMiniGame(): void; // Mini-game to build or improve the building
}

export class BaseBuilding implements Building {
    name: string;
    type: string;
    level: number;
    decorations: string[];

    constructor(name: string, type: string, level: number = 1, decorations: string[] = []) {
        this.name = name;
        this.type = type;
        this.level = level;
        this.decorations = decorations;
    }

    buildMiniGame(): void {
        console.log(`Playing mini-game to improve ${this.name}.`);
    }
}