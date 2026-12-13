# Постройки и чудеса

[Оглавление](README.md)

Все цены — щиты производства. Содержание — золото за городской ход. Перечислены 24 постройки, включая 3 детали космического корабля, и 21 чудо.

Определение объекта подтверждает его цену и предпосылку. Эффект проверяется отдельно в обработчиках города, юнитов и игрока. Отсутствие найденного эффекта отмечено явно.

## Постройки

- **Aqueduct — акведук:** 120 щитов; содержание 2; технология Construction. Позволяет обычный рост с размера 10 до 11; защищает от предусмотренных кодом чумы и пожара. [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Buildings/Aqueduct.cs)

- **Bank — банк:** 120 щитов; содержание 3; технология Banking. После MarketPlace добавляет ещё floor(50%) текущих налогов и роскоши. Наличие MarketPlace не является условием доступности самого Bank. [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Buildings/Bank.cs)

- **Barracks — казармы:** 40 щитов; содержание 0; технология не требуется. Созданные городом юниты становятся ветеранами; защищает от события пиратского разграбления. Восстановление здоровья не реализовано как отдельная механика. [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Buildings/Barracks.cs)

- **Cathedral — собор:** 160 щитов; содержание 3; технология Religion. Вычитает 4 из бюджета недовольных. [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Buildings/Cathedral.cs)

- **City Walls — городские стены:** 120 щитов; содержание 2; технология Masonry. Меняет формулу защиты, если атака противника не равна 12; предотвращает потерю размера в обычном бою/захвате и бедствие наводнения. [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Buildings/CityWalls.cs)

- **Colosseum — колизей:** 100 щитов; содержание 4; технология Construction. Вычитает 3 из бюджета недовольных. [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Buildings/Colosseum.cs)

- **Courthouse — суд:** 80 щитов; содержание 1; технология Code of Laws. После расчёта делит коррупцию на 2 с целочисленным усечением; недоступен для строительства в городе с Palace. [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Buildings/Courthouse.cs)

- **Factory — фабрика:** 200 щитов; содержание 4; технология Industrialization. Прибавляет floor(50%) щитов; при Nuclear Plant прибавка составляет 100%. Затем отдельно применяется Mfg. Plant. [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Buildings/Factory.cs)

- **Granary — амбар:** 60 щитов; содержание 1; технология Pottery. После обработки роста обеспечивает минимум половину нового пищевого порога; защищает от случайного бедствия голода. [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Buildings/Granary.cs)

- **Hydro Plant — гидроэлектростанция:** 240 щитов; содержание 4; технология Electronics. [Пробел] Параметры и стоимость есть; производственный эффект в расчёте щитов не найден. [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Buildings/HydroPlant.cs)

- **Library — библиотека:** 80 щитов; содержание 1; технология Writing. Добавляет floor(50%) базовой науки до остальных научных множителей. [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Buildings/Library.cs)

- **MarketPlace — рынок:** 80 щитов; содержание 1; технология Currency. Добавляет floor(50%) базовых налогов и отдельно роскоши. [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Buildings/Marketplace.cs)

- **Mass Transit — общественный транспорт:** 160 щитов; содержание 4; технология Mass Production. [Пробел] Параметры есть; действующая механика загрязнения и соответствующий эффект не найдены. [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Buildings/MassTransit.cs)

- **Mfg. Plant — производственный комплекс:** 320 щитов; содержание 6; технология Robotics. Удваивает текущую сумму щитов после Factory/Nuclear Plant; проверка наличия Factory как предпосылки строительства отсутствует. [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Buildings/MfgPlant.cs)

- **Nuclear Plant — атомная электростанция:** 160 щитов; содержание 2; технология Nuclear Power. Увеличивает бонус Factory с 50% до 100%; без Factory сама не прибавляет щиты. Авария оставлена TODO. [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Buildings/NuclearPlant.cs)

- **Palace — дворец:** 200 щитов; содержание 0; технология Masonry. Обозначает столицу; обычно убирает коррупцию в своём городе, при Communism делит её пополам. Защищает от подкупа города и ослабляет атакующих варваров. Перестройка переносит столицу. Фактическое содержание 0, хотя в базовый конструктор передано 5. [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Buildings/Palace.cs)

- **Power Plant — электростанция:** 160 щитов; содержание 4; технология Refining. [Пробел] Параметры есть; производственный эффект в расчёте щитов не найден. [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Buildings/PowerPlant.cs)

- **Recycling Cntr. — центр переработки:** 200 щитов; содержание 2; технология Recycling. [Пробел] Параметры есть; работающего эффекта переработки/снижения загрязнения не найдено. [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Buildings/RecyclingCenter.cs)

- **SS Component — компонент корабля:** 160 щитов; содержание 0; технология Plastics. [Пробел] Требуется также глобальный Apollo Program. Производство тратит щиты, но добавление компонента к кораблю оставлено TODO. [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Buildings/SSComponent.cs)

- **SS Module — модуль корабля:** 320 щитов; содержание 0; технология Robotics. [Пробел] Требуется также глобальный Apollo Program. Добавление модуля к кораблю оставлено TODO. [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Buildings/SSModule.cs)

- **SS Structural — каркас корабля:** 80 щитов; содержание 0; технология Space Flight. [Пробел] Требуется также глобальный Apollo Program. Добавление каркаса к кораблю оставлено TODO. [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Buildings/SSStructural.cs)

- **SDI Defense — противоракетная оборона:** 200 щитов; содержание 4; технология SuperConductor. [Пробел] Параметры есть; в ядерной атаке нет проверки перехвата SDI. [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Buildings/SdiDefense.cs)

- **Temple — храм:** 40 щитов; содержание 1; технология Ceremonial Burial. Вычитает 1 из бюджета недовольных; Mysticism удваивает эффект, активный Oracle удваивает ещё раз. Защищает от события извержения. [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Buildings/Temple.cs)

- **University — университет:** 160 щитов; содержание 3; технология University. Добавляет floor(50%) науки после Library, до Copernicus/SETI. Library не проверяется как обязательная предпосылка постройки. [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Buildings/University.cs)

Общие формулы, последовательность бонусов и продажа: [города и экономика](03-cities-and-economy.md). Источники действующих эффектов: [ресурсы и доходы](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/City.cs#L93-L293), [настроения](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/City.cs#L531-L596), [рост и постройка](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/City.cs#L735-L863), [бедствия](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/City.cs#L878-L1009), [защита](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Units/BaseUnit.cs#L152-L201).

## Чудеса

- Содержание чудес — 0. Цена покупки с нулевым запасом — 8 золотых за щит, с частичным запасом — 4 за недостающий щит.
- Чудо нельзя строить при наличии его экземпляра в списке уже построенных чудес мира.
- Технология устаревания проверяется у всех цивилизаций. Открытие её любым игроком отключает эффекты, которые явно проверяют устаревание.
- Устаревшее, но ещё не построенное чудо не исключается общей проверкой доступности; интерфейс лишь помечает его. Это спорное поведение.

- **Apollo Program — программа «Аполлон»:** 600 щитов; требуется Space Flight; устаревание: не задано. [Реализовано частично] Глобально открывает производство деталей корабля при нужных технологиях. Сам космический корабль не завершён; раскрытие всей карты этим чудом не найдено. [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Wonders/ApolloProgram.cs)

- **Colossus — Колосс:** 200 щитов; требуется Bronze Working; устаревание: Electricity. Активное чудо даёт +1 торговли каждой положительно производящей торговлю клетке собственного города после прочих клеточных поправок. [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Wonders/Colossus.cs)

- **Copernicus' Observatory — обсерватория Коперника:** 300 щитов; требуется Astronomy; устаревание: Automobile. Активное чудо удваивает науку своего города после Library/University, до SETI и специалистов. [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Wonders/CopernicusObservatory.cs)

- **Cure for Cancer — лекарство от рака:** 600 щитов; требуется Genetic Engineering; устаревание: не задано. Добавляет 1 к бюджету счастливых в каждом городе владельца. [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Wonders/CureForCancer.cs)

- **Darwin's Voyage — путешествие Дарвина:** 300 щитов; требуется RailRoad; устаревание: не задано. [Пробел] Автоматическая выдача двух технологий не найдена в обработке постройки/науки. [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Wonders/DarwinsVoyage.cs)

- **Great Library — Великая библиотека:** 300 щитов; требуется Literacy; устаревание: University. [Пробел] Автоматическое получение чужих открытий не найдено. [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Wonders/GreatLibrary.cs)

- **Great Wall — Великая стена:** 300 щитов; требуется Masonry; устаревание: Gunpowder. [Пробел] Общая защита городов/дипломатический эффект не найдены; бой проверяет обычное здание City Walls. [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Wonders/GreatWall.cs)

- **Hanging Gardens — висячие сады:** 300 щитов; требуется Pottery; устаревание: Invention. Активное чудо добавляет 1 к бюджету счастливых в каждом городе владельца. [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Wonders/HangingGardens.cs)

- **Hoover Dam — дамба Гувера:** 600 щитов; требуется Electronics; устаревание: не задано. [Пробел] Производственный эффект не найден в формуле щитов. [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Wonders/HooverDam.cs)

- **Isaac Newton's College — колледж Ньютона:** 400 щитов; требуется Theory of Gravity; устаревание: Nuclear Fission. [Пробел] Научный бонус не найден в формуле науки. [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Wonders/IsaacNewtonsCollege.cs)

- **J.S.Bach's Cathedral — собор Баха:** 400 щитов; требуется Religion; устаревание: не задано. Вычитает 2 из бюджета недовольных собственных городов на том же материке. [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Wonders/JSBachsCathedral.cs)

- **Lighthouse — маяк:** 200 щитов; требуется MapMaking; устаревание: Magnetism. Активное чудо даёт +1 движение кораблям владельца, объединённое через «или» с Magellan. Защита Trireme от гибели в открытом море не реализована. [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Wonders/Lighthouse.cs)

- **Magellan's Expedition — экспедиция Магеллана:** 400 щитов; требуется Navigation; устаревание: не задано. Даёт +1 движение кораблям владельца, объединённое через «или» с активным Lighthouse. [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Wonders/MagellansExpedition.cs)

- **Manhattan Project — Манхэттенский проект:** 600 щитов; требуется Nuclear Fission; устаревание: не задано. Глобально разрешает всем игрокам производство Nuclear при наличии у них Rocketry. [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Wonders/ManhattanProject.cs)

- **Michelangelo's Chapel — капелла Микеланджело:** 300 щитов; требуется Religion; устаревание: Communism. [Пробел] Бонус к соборам/счастью не найден в расчёте жителей. [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Wonders/MichelangelosChapel.cs)

- **Oracle — оракул:** 300 щитов; требуется Mysticism; устаревание: Religion. Активное чудо удваивает эффект Temple в городах владельца; с Mysticism эффект храма достигает 4. [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Wonders/Oracle.cs)

- **Pyramids — пирамиды:** 300 щитов; требуется Masonry; устаревание: Communism. Активное чудо обнуляет начальный счётчик анархии и открывает выбор всех обычных правлений без их технологий. [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Wonders/Pyramids.cs)

- **SETI Program — программа SETI:** 600 щитов; требуется Computers; устаревание: не задано. Даёт +floor(50%) науки каждому городу владельца после Library/University/Copernicus, до специалистов. [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Wonders/SETIProgram.cs)

- **Shakespeare's Theatre — театр Шекспира:** 400 щитов; требуется Medicine; устаревание: Electronics. Активное чудо обнуляет бюджет недовольных только своего города. [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Wonders/ShakespearesTheatre.cs)

- **United Nations — Организация Объединённых Наций:** 600 щитов; требуется Communism; устаревание: не задано. [Пробел] Действующий дипломатический эффект не найден. [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Wonders/UnitedNations.cs)

- **Women's Suffrage — женское избирательное право:** 600 щитов; требуется Industrialization; устаревание: не задано. [Пробел] Снижение военного недовольства не найдено; соответствующей полной механики нет в расчёте жителей. [Источник](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Wonders/WomensSuffrage.cs)

Источники действующих эффектов: [торговля](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/City.cs#L181-L212), [наука](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/City.cs#L279-L291), [счастье](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/City.cs#L531-L596), [правления](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Player.cs#L176-L182), [доступность объектов](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Player.cs#L278-L344), [движение кораблей](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Units/BaseUnitSea.cs#L118-L124), [глобальное устаревание](https://github.com/Solen1985/CivOne/blob/008c69a0fecbd31155154220aa370dbda14a02e9/src/Game.cs#L398-L400).

## Что не считать готовой системой

Название чуда или постройки не подтверждает известный по Civilization эффект. Особенно это касается Darwin, Great Library, Great Wall, Hoover Dam, Newton, Michelangelo, United Nations, Women’s Suffrage, электростанций, SDI и экологии. Для нашей игры эти эффекты нужно отдельно спроектировать или проверить по другому источнику.
