# Дерево технологий

[Оглавление](README.md)

67 технологий базовой версии. Все перечисленные предпосылки соединены условием **И**. «Открывает» ниже означает доступность производства по технологии; дополнительные условия вроде побережья, Manhattan/Apollo и фактические эффекты описаны в каталогах.

Индивидуальной цены у технологии нет: используется [общая формула науки](05-science-and-governments.md). Имена сохранены как в коде, включая MapMaking, RailRoad и SuperConductor, чтобы избежать неоднозначности.

## Без предпосылок

- **Alphabet.** Требуется: нет. Ведёт к: Code of Laws, MapMaking, Mathematics, Writing (при наличии остальных предпосылок). [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Advances/Alphabet.cs#L16-L22)

- **Bronze Working.** Требуется: нет. Открывает юниты: Phalanx; чудеса: Colossus. Ведёт к: Currency, Iron Working (при наличии остальных предпосылок). [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Advances/BronzeWorking.cs#L16-L22)

- **Ceremonial Burial.** Требуется: нет. Открывает постройки: Temple. Ведёт к: Monarchy, Mysticism (при наличии остальных предпосылок). [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Advances/CeremonialBurial.cs#L16-L22)

- **Horseback Riding.** Требуется: нет. Открывает юниты: Cavalry. Ведёт к: Chivalry (при наличии остальных предпосылок). [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Advances/HorsebackRiding.cs#L16-L22)

- **Masonry.** Требуется: нет. Открывает постройки: City Walls, Palace; чудеса: Great Wall, Pyramids. Ведёт к: Construction, Feudalism, Mathematics (при наличии остальных предпосылок). [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Advances/Masonry.cs#L16-L22)

- **Pottery.** Требуется: нет. Открывает постройки: Granary; чудеса: Hanging Gardens. [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Advances/Pottery.cs#L16-L22)

- **The Wheel.** Требуется: нет. Открывает юниты: Chariot. Ведёт к: Engineering (при наличии остальных предпосылок). [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Advances/TheWheel.cs#L16-L22)

## С предпосылками

- **Advanced Flight.** Требуется: Flight + Electricity. Открывает юниты: Bomber, Carrier. Ведёт к: Rocketry (при наличии остальных предпосылок). [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Advances/AdvancedFlight.cs#L16-L22)

- **Astronomy.** Требуется: Mysticism + Mathematics. Открывает чудеса: Copernicus' Observatory. Ведёт к: Navigation, Theory of Gravity (при наличии остальных предпосылок). [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Advances/Astronomy.cs#L16-L22)

- **Atomic Theory.** Требуется: Theory of Gravity + Physics. Ведёт к: Nuclear Fission (при наличии остальных предпосылок). [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Advances/AtomicTheory.cs#L16-L22)

- **Automobile.** Требуется: Combustion + Steel. Открывает юниты: Armor. Ведёт к: Mass Production (при наличии остальных предпосылок). Устаревают собственные типы юнитов для нового производства: Knights. Глобально устаревают чудеса: Copernicus' Observatory. [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Advances/Automobile.cs#L16-L22)

- **Banking.** Требуется: Trade + The Republic. Открывает постройки: Bank. Ведёт к: Industrialization, The Corporation (при наличии остальных предпосылок). [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Advances/Banking.cs#L16-L22)

- **Bridge Building.** Требуется: Iron Working + Construction. Ведёт к: RailRoad (при наличии остальных предпосылок). Позволяет начинать постройку дороги на реке. [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Advances/BridgeBuilding.cs#L16-L22)

- **Chemistry.** Требуется: University + Medicine. Ведёт к: Explosives, Refining (при наличии остальных предпосылок). [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Advances/Chemistry.cs#L16-L22)

- **Chivalry.** Требуется: Feudalism + Horseback Riding. Открывает юниты: Knights. Устаревают собственные типы юнитов для нового производства: Chariot. [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Advances/Chivalry.cs#L16-L22)

- **Code of Laws.** Требуется: Alphabet. Открывает постройки: Courthouse. Ведёт к: Literacy, Monarchy, The Republic, Trade (при наличии остальных предпосылок). [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Advances/CodeOfLaws.cs#L16-L22)

- **Combustion.** Требуется: Refining + Explosives. Открывает юниты: Cruiser. Ведёт к: Automobile, Flight (при наличии остальных предпосылок). Устаревают собственные типы юнитов для нового производства: Ironclad. Появление морских варваров прекращается, когда технологию знает хотя бы один игрок. [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Advances/Combustion.cs#L16-L22)

- **Communism.** Требуется: Philosophy + Industrialization. Открывает чудеса: United Nations; правление: Communism. Ведёт к: Labor Union (при наличии остальных предпосылок). Глобально устаревают чудеса: Michelangelo's Chapel, Pyramids. [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Advances/Communism.cs#L16-L22)

- **Computers.** Требуется: Mathematics + Electronics. Открывает чудеса: SETI Program. Ведёт к: Robotics, Space Flight (при наличии остальных предпосылок). [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Advances/Computers.cs#L16-L22)

- **Conscription.** Требуется: The Republic + Explosives. Открывает юниты: Riflemen. Устаревают собственные типы юнитов для нового производства: Cavalry, Legion, Musketeers. [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Advances/Conscription.cs#L16-L22)

- **Construction.** Требуется: Masonry + Currency. Открывает постройки: Aqueduct, Colosseum. Ведёт к: Bridge Building, Engineering (при наличии остальных предпосылок). Позволяет строить Fortress; также участвует в условиях событий чумы и пожара. [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Advances/Construction.cs#L16-L22)

- **Currency.** Требуется: Bronze Working. Открывает постройки: MarketPlace. Ведёт к: Construction, Trade (при наличии остальных предпосылок). [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Advances/Currency.cs#L16-L22)

- **Democracy.** Требуется: Philosophy + Literacy. Открывает правление: Democracy. Ведёт к: Recycling (при наличии остальных предпосылок). [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Advances/Democracy.cs#L16-L22)

- **Electricity.** Требуется: Magnetism + Metallurgy. Ведёт к: Advanced Flight, Electronics (при наличии остальных предпосылок). Глобально устаревают чудеса: Colossus. [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Advances/Electricity.cs#L16-L22)

- **Electronics.** Требуется: Electricity. Открывает постройки: Hydro Plant; чудеса: Hoover Dam. Ведёт к: Computers, Nuclear Power, Rocketry (при наличии остальных предпосылок). Глобально устаревают чудеса: Shakespeare's Theatre. [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Advances/Electronics.cs#L16-L22)

- **Engineering.** Требуется: The Wheel + Construction. Ведёт к: Invention (при наличии остальных предпосылок). [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Advances/Engineering.cs#L16-L22)

- **Explosives.** Требуется: Gunpowder + Chemistry. Ведёт к: Combustion, Conscription (при наличии остальных предпосылок). [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Advances/Explosives.cs#L16-L22)

- **Feudalism.** Требуется: Masonry + Monarchy. Ведёт к: Chivalry (при наличии остальных предпосылок). [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Advances/Feudalism.cs#L16-L22)

- **Flight.** Требуется: Combustion + Physics. Открывает юниты: Fighter. Ведёт к: Advanced Flight (при наличии остальных предпосылок). Уменьшает разовую награду каравана, когда технология есть у обоих участников. [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Advances/Flight.cs#L16-L22)

- **Fusion Power.** Требуется: Nuclear Power + SuperConductor. [Пробел] Упомянута как защита от аварии Nuclear Plant, но сама авария оставлена TODO. [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Advances/FusionPower.cs#L16-L22)

- **Genetic Engineering.** Требуется: Medicine + The Corporation. Открывает чудеса: Cure for Cancer. [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Advances/GeneticEngineering.cs#L16-L22)

- **Gunpowder.** Требуется: Invention + Iron Working. Открывает юниты: Musketeers. Ведёт к: Explosives, Metallurgy (при наличии остальных предпосылок). Устаревают собственные типы юнитов для нового производства: Militia, Phalanx. Глобально устаревают чудеса: Great Wall. Меняет десант вновь появляющихся морских варваров с Legion на Knights, если открыт любым игроком. [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Advances/Gunpowder.cs#L16-L22)

- **Industrialization.** Требуется: RailRoad + Banking. Открывает юниты: Transport; постройки: Factory; чудеса: Women's Suffrage. Ведёт к: Communism, Steel, The Corporation (при наличии остальных предпосылок). [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Advances/Industrialization.cs#L16-L22)

- **Invention.** Требуется: Engineering + Literacy. Ведёт к: Gunpowder, Steam Engine (при наличии остальных предпосылок). Глобально устаревают чудеса: Hanging Gardens. [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Advances/Invention.cs#L16-L22)

- **Iron Working.** Требуется: Bronze Working. Открывает юниты: Legion. Ведёт к: Bridge Building, Gunpowder (при наличии остальных предпосылок). [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Advances/IronWorking.cs#L16-L22)

- **Labor Union.** Требуется: Mass Production + Communism. Открывает юниты: Mech. Inf.. [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Advances/LaborUnion.cs#L16-L22)

- **Literacy.** Требуется: Writing + Code of Laws. Открывает чудеса: Great Library. Ведёт к: Democracy, Invention, Philosophy, The Republic (при наличии остальных предпосылок). [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Advances/Literacy.cs#L16-L22)

- **Magnetism.** Требуется: Navigation + Physics. Открывает юниты: Frigate. Ведёт к: Electricity (при наличии остальных предпосылок). Устаревают собственные типы юнитов для нового производства: Sail. Глобально устаревают чудеса: Lighthouse. [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Advances/Magnetism.cs#L16-L22)

- **MapMaking.** Требуется: Alphabet. Открывает юниты: Trireme; чудеса: Lighthouse. Ведёт к: Navigation (при наличии остальных предпосылок). [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Advances/MapMaking.cs#L16-L22)

- **Mass Production.** Требуется: Automobile + The Corporation. Открывает юниты: Submarine; постройки: Mass Transit. Ведёт к: Labor Union, Nuclear Fission, Recycling, SuperConductor (при наличии остальных предпосылок). [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Advances/MassProduction.cs#L16-L22)

- **Mathematics.** Требуется: Alphabet + Masonry. Открывает юниты: Catapult. Ведёт к: Astronomy, Computers, Physics, University (при наличии остальных предпосылок). [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Advances/Mathematics.cs#L16-L22)

- **Medicine.** Требуется: Philosophy + Trade. Открывает чудеса: Shakespeare's Theatre. Ведёт к: Chemistry, Genetic Engineering (при наличии остальных предпосылок). Исключает предусмотренное кодом событие чумы. [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Advances/Medicine.cs#L16-L22)

- **Metallurgy.** Требуется: Gunpowder + University. Открывает юниты: Cannon. Ведёт к: Electricity, Steel (при наличии остальных предпосылок). Устаревают собственные типы юнитов для нового производства: Catapult. [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Advances/Metallurgy.cs#L16-L22)

- **Monarchy.** Требуется: Ceremonial Burial + Code of Laws. Открывает правление: Monarchy. Ведёт к: Feudalism (при наличии остальных предпосылок). [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Advances/Monarchy.cs#L16-L22)

- **Mysticism.** Требуется: Ceremonial Burial. Открывает чудеса: Oracle. Ведёт к: Astronomy, Philosophy (при наличии остальных предпосылок). Удваивает эффект Temple. [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Advances/Mysticism.cs#L16-L22)

- **Navigation.** Требуется: MapMaking + Astronomy. Открывает юниты: Sail; чудеса: Magellan's Expedition. Ведёт к: Magnetism, Physics (при наличии остальных предпосылок). Устаревают собственные типы юнитов для нового производства: Trireme. [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Advances/Navigation.cs#L16-L22)

- **Nuclear Fission.** Требуется: Mass Production + Atomic Theory. Открывает чудеса: Manhattan Project. Ведёт к: Nuclear Power (при наличии остальных предпосылок). Глобально устаревают чудеса: Isaac Newton's College. [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Advances/NuclearFission.cs#L16-L22)

- **Nuclear Power.** Требуется: Nuclear Fission + Electronics. Открывает постройки: Nuclear Plant. Ведёт к: Fusion Power (при наличии остальных предпосылок). [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Advances/NuclearPower.cs#L16-L22)

- **Philosophy.** Требуется: Mysticism + Literacy. Ведёт к: Communism, Democracy, Medicine, Religion, University (при наличии остальных предпосылок). [Пробел] Бонусная технология первому открывателю в просмотренном пути AddAdvance/ProcessScience не найдена. [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Advances/Philosophy.cs#L16-L22)

- **Physics.** Требуется: Mathematics + Navigation. Ведёт к: Atomic Theory, Flight, Magnetism, Steam Engine (при наличии остальных предпосылок). [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Advances/Physics.cs#L16-L22)

- **Plastics.** Требуется: Refining + Space Flight. Открывает постройки: SS Component. Ведёт к: Robotics, SuperConductor (при наличии остальных предпосылок). [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Advances/Plastics.cs#L16-L22)

- **RailRoad.** Требуется: Steam Engine + Bridge Building. Открывает чудеса: Darwin's Voyage. Ведёт к: Industrialization (при наличии остальных предпосылок). Позволяет улучшать дорогу до железной; уменьшает разовую награду каравана, когда технология есть у обоих участников. [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Advances/RailRoad.cs#L16-L22)

- **Recycling.** Требуется: Mass Production + Democracy. Открывает постройки: Recycling Cntr.. [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Advances/Recycling.cs#L16-L22)

- **Refining.** Требуется: Chemistry + The Corporation. Открывает постройки: Power Plant. Ведёт к: Combustion, Plastics (при наличии остальных предпосылок). [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Advances/Refining.cs#L16-L22)

- **Religion.** Требуется: Philosophy + Writing. Открывает постройки: Cathedral; чудеса: J.S.Bach's Cathedral, Michelangelo's Chapel. Глобально устаревают чудеса: Oracle. [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Advances/Religion.cs#L16-L22)

- **Robotics.** Требуется: Plastics + Computers. Открывает юниты: Artillery; постройки: Mfg. Plant, SS Module. Устаревают собственные типы юнитов для нового производства: Cannon. [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Advances/Robotics.cs#L16-L22)

- **Rocketry.** Требуется: Advanced Flight + Electronics. Открывает юниты: Nuclear. Ведёт к: Space Flight (при наличии остальных предпосылок). [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Advances/Rocketry.cs#L16-L22)

- **Space Flight.** Требуется: Computers + Rocketry. Открывает постройки: SS Structural; чудеса: Apollo Program. Ведёт к: Plastics (при наличии остальных предпосылок). [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Advances/SpaceFlight.cs#L16-L22)

- **Steam Engine.** Требуется: Physics + Invention. Открывает юниты: Ironclad. Ведёт к: RailRoad (при наличии остальных предпосылок). [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Advances/SteamEngine.cs#L16-L22)

- **Steel.** Требуется: Metallurgy + Industrialization. Открывает юниты: Battleship. Ведёт к: Automobile (при наличии остальных предпосылок). [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Advances/Steel.cs#L16-L22)

- **SuperConductor.** Требуется: Plastics + Mass Production. Открывает постройки: SDI Defense. Ведёт к: Fusion Power (при наличии остальных предпосылок). [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Advances/SuperConductor.cs#L16-L22)

- **The Corporation.** Требуется: Banking + Industrialization. Ведёт к: Genetic Engineering, Mass Production, Refining (при наличии остальных предпосылок). [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Advances/TheCorporation.cs#L16-L22)

- **The Republic.** Требуется: Code of Laws + Literacy. Открывает правление: Republic. Ведёт к: Banking, Conscription (при наличии остальных предпосылок). [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Advances/TheRepublic.cs#L16-L22)

- **Theory of Gravity.** Требуется: Astronomy + University. Открывает чудеса: Isaac Newton's College. Ведёт к: Atomic Theory (при наличии остальных предпосылок). [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Advances/TheoryOfGravity.cs#L16-L22)

- **Trade.** Требуется: Currency + Code of Laws. Открывает юниты: Caravan. Ведёт к: Banking, Medicine (при наличии остальных предпосылок). [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Advances/Trade.cs#L16-L22)

- **University.** Требуется: Mathematics + Philosophy. Открывает постройки: University. Ведёт к: Chemistry, Metallurgy, Theory of Gravity (при наличии остальных предпосылок). Глобально устаревают чудеса: Great Library. [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Advances/University.cs#L16-L22)

- **Writing.** Требуется: Alphabet. Открывает юниты: Diplomat; постройки: Library. Ведёт к: Literacy, Religion (при наличии остальных предпосылок). [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Advances/Writing.cs#L16-L22)

## Проверка дерева

В списке 67 уникальных технологий; все ссылки на предпосылки разрешаются в этом же наборе; циклов зависимостей нет. Переходы к юнитам, постройкам и чудесам получены из их полей RequiredTech/ObsoleteTech, а не из названий или текста энциклопедии.

Источники специальных эффектов: [Settlers](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Units/Settlers.cs#L52-L149), [храмы](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/City.cs#L551-L556), [караваны](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Units/Caravan.cs#L21-L45), [бедствия](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/City.cs#L878-L995), [морские варвары](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Civilizations/Barbarian.cs#L22-L35), [TODO аварии](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/City.cs#L682-L706), [получение открытия](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Player.cs#L222-L229).
