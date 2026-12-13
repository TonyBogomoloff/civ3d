using System;
using System.Collections.Generic;
using System.Linq;

namespace Civ3D.Core
{
    public enum TerrainKind { Ocean, Grassland, Plains, Forest, Hills, Mountains }
    public enum UnitKind { Settler, Militia }
    public enum ProductionKind { None, Militia, Settler }
    public enum CommandKind { Move, FoundCity, SetProduction, EndTurn }

    [Serializable] public sealed class TileState { public TerrainKind terrain; public bool explored; }
    [Serializable] public sealed class UnitState
    {
        public int id, owner = 1, x, y, movement = Ruleset.MoveBudget, homeCityId;
        public UnitKind kind;
    }
    [Serializable] public sealed class CityState
    {
        public int id, owner = 1, x, y, size = 1, food, shields;
        public string name;
        public ProductionKind production = ProductionKind.Militia;
        public List<int> workers = new List<int>();
    }
    [Serializable] public sealed class GameState
    {
        public string ruleset = Ruleset.Version, scenario = "first-shores-24";
        public int width, height, turn = 1, player = 1, nextId = 2, visualSeed = 1981, trade;
        public TileState[] tiles;
        public List<UnitState> units = new List<UnitState>();
        public List<CityState> cities = new List<CityState>();
        public bool Contains(int x, int y) => x >= 0 && y >= 0 && x < width && y < height;
        public int Index(int x, int y) => y * width + x;
        public TileState Tile(int x, int y) => Contains(x, y) ? tiles[Index(x, y)] : null;
        public UnitState Unit(int id) => units.Find(u => u.id == id);
        public CityState City(int id) => cities.Find(c => c.id == id);
        public CityState CityAt(int x, int y) => cities.Find(c => c.x == x && c.y == y);
    }
    [Serializable] public sealed class ScenarioData
    {
        public string id = "first-shores-24";
        public int seed = 1981, startX = 7, startY = 8;
        public string[] rows;
        public GameState Create()
        {
            if (rows == null || rows.Length < 3 || rows.Any(r => r == null || r.Length != rows[0].Length))
                throw new ArgumentException("Некорректная карта сценария.");
            var s = new GameState { scenario = id, visualSeed = seed, width = rows[0].Length, height = rows.Length };
            s.tiles = new TileState[s.width * s.height];
            const string symbols = "~gpfhm";
            for (int y = 0; y < s.height; y++) for (int x = 0; x < s.width; x++)
            {
                int kind = symbols.IndexOf(rows[y][x]);
                if (kind < 0) throw new ArgumentException("Неизвестный тип клетки.");
                s.tiles[s.Index(x,y)] = new TileState { terrain = (TerrainKind)kind };
            }
            if (!s.Contains(startX,startY) || s.Tile(startX,startY).terrain == TerrainKind.Ocean)
                throw new ArgumentException("Старт должен быть на суше.");
            s.units.Add(new UnitState { id = 1, kind = UnitKind.Settler, x = startX, y = startY });
            Simulation.Reveal(s, startX, startY, 1, false);
            return s;
        }
    }
    public readonly struct Command
    {
        public readonly CommandKind Kind;
        public readonly int Id, X, Y, ExpectedTurn;
        public readonly ProductionKind Production;
        public Command(CommandKind kind, int id = 0, int x = 0, int y = 0,
            ProductionKind production = ProductionKind.None, int expectedTurn = -1)
        { Kind = kind; Id = id; X = x; Y = y; Production = production; ExpectedTurn = expectedTurn; }
    }
    public sealed class CommandResult
    {
        public bool Success;
        public string Message;
        public int CreatedId;
        public readonly List<int> Travelled = new List<int>();
        public readonly List<string> Events = new List<string>();
        public static CommandResult Fail(string message) => new CommandResult { Message = message };
        public static CommandResult Ok(string message) => new CommandResult { Success = true, Message = message };
    }
    public readonly struct Yield
    {
        public readonly int Food, Shields, Trade;
        public Yield(int food, int shields, int trade) { Food = food; Shields = shields; Trade = trade; }
    }
    public readonly struct CityIncome
    {
        public readonly int Food, FoodCost, Shields, ShieldCost, Trade;
        public int NetFood => Food - FoodCost;
        public int NetShields => Shields - ShieldCost;
        public CityIncome(int f, int fc, int s, int sc, int t) { Food = f; FoodCost = fc; Shields = s; ShieldCost = sc; Trade = t; }
    }
    public static class Ruleset
    {
        public const string Version = "0.1";
        public const int MoveBudget = 3, MaxCitySize = 6, MinimumCityDistance = 3;
        public static Yield YieldFor(TerrainKind t) => t == TerrainKind.Ocean ? new Yield(1,0,2)
            : t == TerrainKind.Grassland ? new Yield(2,1,0)
            : t == TerrainKind.Plains ? new Yield(1,1,0)
            : t == TerrainKind.Forest ? new Yield(1,2,0)
            : t == TerrainKind.Hills ? new Yield(1,0,0) : new Yield(0,1,0);
        public static int StepCost(TerrainKind t) => t == TerrainKind.Ocean ? int.MaxValue
            : (t == TerrainKind.Forest || t == TerrainKind.Hills) ? 6 : t == TerrainKind.Mountains ? 9 : 3;
        public static int GrowthCost(int size) => 10 * (size + 1);
        public static int ProductionCost(ProductionKind p) => p == ProductionKind.Settler ? 40 : p == ProductionKind.Militia ? 10 : 0;
        public static int Distance(int x, int y, int a, int b) => Math.Max(Math.Abs(x-a), Math.Abs(y-b));
        public static string TerrainName(TerrainKind t) => new[] {"Океан","Луга","Равнины","Лес","Холмы","Горы"}[(int)t];
        public static string UnitName(UnitKind k) => k == UnitKind.Settler ? "Переселенцы" : "Ополчение";
        public static string ProductionName(ProductionKind p) => p == ProductionKind.None ? "Нет заказа" : p == ProductionKind.Militia ? "Ополчение" : "Переселенцы";
    }
}
