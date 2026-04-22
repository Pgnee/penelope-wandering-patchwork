export interface Mission {
    id: string;
    description: string;
    reward: number; // Currency reward for completing the mission
    requirements: { [key: string]: any }; // Requirements to complete the mission
    isCompleted: boolean;
}

export interface MissionSystem {
    missions: { [key: string]: Mission };
    currentMissions: string[];
    completeMission(missionId: string): void;
}

export class BaseMissionSystem implements MissionSystem {
    missions: { [key: string]: Mission } = {};
    currentMissions: string[] = [];

    constructor() {}

    addMission(mission: Mission) {
        this.missions[mission.id] = mission;
        this.currentMissions.push(mission.id);
    }

    completeMission(missionId: string): void {
        if (this.missions.hasOwnProperty(missionId)) {
            const mission = this.missions[missionId];
            if (!mission.isCompleted) {
                mission.isCompleted = true;
                console.log(`Mission ${mission.description} completed! Earned ${mission.reward} currency.`);
                // Automatically earn currency for completing the mission
                BaseCurrencySystem.prototype.earnCurrency.call(this, mission.reward);
                // Remove mission from current missions list after completion
                this.currentMissions = this.currentMissions.filter(id => id !== missionId);
            } else {
                console.log(`Mission ${mission.description} is already completed.`);
            }
        } else {
            console.warn(`No mission found with ID: ${missionId}.`);
        }
    }
}