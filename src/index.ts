import { BaseStuffedAnimal } from './StuffedAnimal';
import { BaseBuilding } from './Building';
import { BaseCurrencySystem } from './CurrencySystem';
import { BaseMissionSystem, Mission } from './MissionSystem';
import { BaseMiniGame } from './MiniGame';

// Example usage of the game components
const currencySystem = new BaseCurrencySystem();
currencySystem.earnCurrency(100);
currencySystem.spendCurrency(50, 'building upgrade');

const stuffedAnimal = new BaseStuffedAnimal('Fluffy', 'Teddy Bear', 80, { color: 'brown', size: 'medium' });
stuffedAnimal.interact();

const building = new BaseBuilding('Cottage', 'House', 2, ['rug', 'lamp']);
building.buildMiniGame();

const miniGame = new BaseMiniGame('Treasure Hunt', 'Find hidden treasures in the building.', 30);
miniGame.play();

const missionSystem = new BaseMissionSystem();
const mission: Mission = {
    id: '1',
    description: 'Build a level 3 house for Fluffy.',
    reward: 200,
    requirements: { buildingLevel: 3, stuffedAnimalName: 'Fluffy' },
    isCompleted: false
};
missionSystem.addMission(mission);
missionSystem.completeMission('1');