export interface StuffedAnimal {
    name: string;
    type: string; // e.g., Teddy Bear, Doll, etc.
    mood: number; // Mood level affecting interactions
    attributes: { [key: string]: any }; // Additional attributes like color, size, etc.
    interact(): void; // Interaction method with the stuffed animal
}

export class BaseStuffedAnimal implements StuffedAnimal {
    name: string;
    type: string;
    mood: number;
    attributes: { [key: string]: any };

    constructor(name: string, type: string, mood: number = 50, attributes: { [key: string]: any } = {}) {
        this.name = name;
        this.type = type;
        this.mood = mood;
        this.attributes = attributes;
    }

    interact(): void {
        console.log(`Interacting with ${this.name} the ${this.type}.`);
    }
}