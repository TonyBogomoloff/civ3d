# Каталог юнитов

[Оглавление](README.md)

28 конкретных типов: 16 сухопутных, 9 морских, 3 воздушных. Базовые параметры без модификаций, ветерана, правления, местности и чудес. Цена указана в щитах; обзор — радиус в клетках.

«Устаревает» означает запрет нового производства после получения технологии владельцем, а не автоматическое удаление или улучшение существующих юнитов. Морские типы дополнительно требуют города у океана.

## Сухопутные

- **Armor — танки:** цена 80; атака 10; защита 5; движение 3; обзор 1. Требуется: Automobile. Устаревает: не задано. [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Units/Armor.cs)

- **Artillery — артиллерия:** цена 60; атака 12; защита 2; движение 2; обзор 1. Требуется: Robotics. Устаревает: не задано. Атака 12 обходит стены по числовой проверке. [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Units/Artillery.cs)

- **Cannon — пушка:** цена 40; атака 8; защита 1; движение 1; обзор 1. Требуется: Metallurgy. Устаревает: Robotics. [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Units/Cannon.cs)

- **Caravan — караван:** цена 50; атака 0; защита 1; движение 1; обзор 1. Требуется: Trade. Устаревает: не задано. Разовая торговая доставка или +50 щитов к чуду; нет щитового содержания и ограничения зоны контроля. [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Units/Caravan.cs)

- **Catapult — катапульта:** цена 40; атака 6; защита 1; движение 1; обзор 1. Требуется: Mathematics. Устаревает: Metallurgy. [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Units/Catapult.cs)

- **Cavalry — конница:** цена 20; атака 2; защита 1; движение 2; обзор 1. Требуется: Horseback Riding. Устаревает: Conscription. [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Units/Cavalry.cs)

- **Chariot — колесница:** цена 40; атака 4; защита 1; движение 2; обзор 1. Требуется: The Wheel. Устаревает: Chivalry. [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Units/Chariot.cs)

- **Diplomat — дипломат:** цена 30; атака 0; защита 0; движение 2; обзор 1. Требуется: Writing. Устаревает: не задано. Особые дипломатические действия; нет щитового содержания и ограничения зоны контроля. [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Units/Diplomat.cs)

- **Knights — рыцари:** цена 40; атака 4; защита 2; движение 2; обзор 1. Требуется: Chivalry. Устаревает: Automobile. [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Units/Knights.cs)

- **Legion — легион:** цена 20; атака 3; защита 1; движение 1; обзор 1. Требуется: Iron Working. Устаревает: Conscription. [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Units/Legion.cs)

- **Mech. Inf. — механизированная пехота:** цена 50; атака 6; защита 6; движение 3; обзор 1. Требуется: Labor Union. Устаревает: не задано. [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Units/MechInf.cs)

- **Militia — ополчение:** цена 10; атака 1; защита 1; движение 1; обзор 1. Требуется: не требуется. Устаревает: Gunpowder. [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Units/Militia.cs)

- **Musketeers — мушкетёры:** цена 30; атака 2; защита 3; движение 1; обзор 1. Требуется: Gunpowder. Устаревает: Conscription. [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Units/Musketeers.cs)

- **Phalanx — фаланга:** цена 20; атака 1; защита 2; движение 1; обзор 1. Требуется: Bronze Working. Устаревает: Gunpowder. [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Units/Phalanx.cs)

- **Riflemen — стрелки:** цена 30; атака 3; защита 5; движение 1; обзор 1. Требуется: Conscription. Устаревает: не задано. [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Units/Riflemen.cs)

- **Settlers — переселенцы:** цена 40; атака 0; защита 1; движение 1; обзор 1. Требуется: не требуется. Устаревает: не задано. Основывает города, присоединяет жителя, улучшает клетки; дополнительно потребляет пищу домашнего города. [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Units/Settlers.cs)

## Морские

- **Battleship — линкор:** цена 160; атака 18; защита 12; движение 4; обзор 2. Требуется: Steel. Устаревает: не задано. [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Units/Battleship.cs)

- **Carrier — авианосец:** цена 160; атака 1; защита 12; движение 5; обзор 2. Требуется: Advanced Flight. Устаревает: не задано. Перемещает до 8 воздушных юнитов и используется для заправки. [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Units/Carrier.cs)

- **Cruiser — крейсер:** цена 80; атака 6; защита 6; движение 6; обзор 2. Требуется: Combustion. Устаревает: не задано. [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Units/Cruiser.cs)

- **Frigate — фрегат:** цена 40; атака 2; защита 2; движение 3; обзор 1. Требуется: Magnetism. Устаревает: не задано. Перевозит 4 сухопутных юнита. [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Units/Frigate.cs)

- **Ironclad — броненосец:** цена 60; атака 4; защита 4; движение 4; обзор 1. Требуется: Steam Engine. Устаревает: Combustion. [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Units/Ironclad.cs)

- **Sail — парусник:** цена 40; атака 1; защита 1; движение 3; обзор 1. Требуется: Navigation. Устаревает: Magnetism. Перевозит 3 сухопутных юнита. [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Units/Sail.cs)

- **Submarine — подводная лодка:** цена 50; атака 8; защита 2; движение 3; обзор 2. Требуется: Mass Production. Устаревает: не задано. Отдельная невидимость или подводный режим в классе типа не реализованы. [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Units/Submarine.cs)

- **Transport — транспорт:** цена 50; атака 0; защита 3; движение 4; обзор 1. Требуется: Industrialization. Устаревает: не задано. Перевозит 8 сухопутных юнитов. [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Units/Transport.cs)

- **Trireme — трирема:** цена 40; атака 1; защита 0; движение 3; обзор 1. Требуется: MapMaking. Устаревает: Navigation. Перевозит 2 сухопутных юнита; риск гибели в открытом море. [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Units/Trireme.cs)

## Воздушные

- **Bomber — бомбардировщик:** цена 120; атака 12; защита 1; движение 8; обзор 2. Требуется: Advanced Flight. Устаревает: не задано. Топливо 16; атака 12 обходит стены; успешная атака заканчивает движение. [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Units/Bomber.cs)

- **Fighter — истребитель:** цена 60; атака 4; защита 2; движение 10; обзор 2. Требуется: Flight. Устаревает: не задано. Топливо 10. [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Units/Fighter.cs)

- **Nuclear — ядерная единица:** цена 160; атака 99; защита 0; движение 16; обзор 2. Требуется: Rocketry. Устаревает: не задано. Топливо 16; дополнительно нужен глобальный Manhattan Project. Ядерная ветка неполная. [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Units/Nuclear.cs)

## Общие ограничения каталога

- Характеристики не описывают вероятность победы сами по себе: см. [расчёт боя](04-movement-and-combat.md).
- Ветеран даёт +50% вычисленной силы атаки и защиты с целочисленным усечением.
- У кораблей с обзором 2 дальняя разведка суши ограничивается радиусом 1.
- Полноценные правила перехвата авиации, невидимости подлодок, здоровья и ремонта из этих определений не следуют.
- Внутренние цены CivOne хранятся десятками щитов; все 28 цен выше уже умножены на 10.
