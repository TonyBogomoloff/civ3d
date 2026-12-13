using System;
using System.Collections.Generic;
using System.Linq;

namespace Civ3D.Core
{
    public static class Simulation
    {
        public static CommandResult Execute(GameState s, Command c)
        {
            if (c.ExpectedTurn >= 0 && c.ExpectedTurn != s.turn) return CommandResult.Fail("Команда относится к предыдущему ходу.");
            switch (c.Kind)
            {
                case CommandKind.Move: return Move(s, c.Id, c.X, c.Y);
                case CommandKind.FoundCity: return Found(s, c.Id);
                case CommandKind.SetProduction:
                    var city = s.City(c.Id);
                    if (city == null || city.owner != s.player || !Enum.IsDefined(typeof(ProductionKind), c.Production))
                        return CommandResult.Fail("Город или заказ недоступен.");
                    city.production = c.Production;
                    return CommandResult.Ok("Заказ: " + Ruleset.ProductionName(c.Production));
                case CommandKind.EndTurn: return EndTurn(s);
                default: return CommandResult.Fail("Неизвестная команда.");
            }
        }
        public static void Reveal(GameState s, int x, int y, int radius, bool city)
        {
            for(int dy=-radius;dy<=radius;dy++) for(int dx=-radius;dx<=radius;dx++)
                if (s.Contains(x+dx,y+dy) && !(city && Math.Abs(dx)==radius && Math.Abs(dy)==radius))
                    s.Tile(x+dx,y+dy).explored = true;
        }
        public static List<int> FindPath(GameState s, UnitState u, int x, int y)
        {
            var empty = new List<int>();
            if (u == null || !s.Contains(x,y) || (u.x == x && u.y == y)) return empty;
            int target=s.Index(x,y), start=s.Index(u.x,u.y);
            // A frontier step does not inspect hidden terrain during preview.
            if (!s.tiles[target].explored)
                return Ruleset.Distance(u.x,u.y,x,y)==1 ? new List<int>{target} : empty;
            if(s.tiles[target].terrain==TerrainKind.Ocean) return empty;
            int n=s.tiles.Length;
            var distance=Enumerable.Repeat(int.MaxValue,n).ToArray();
            var parent=Enumerable.Repeat(-1,n).ToArray();
            var closed=new bool[n]; var open=new List<int>{start}; distance[start]=0;
            while(open.Count>0)
            {
                int current=open[0], best=int.MaxValue;
                foreach(int i in open)
                {
                    int score=distance[i]+3*Ruleset.Distance(i%s.width,i/s.width,x,y);
                    if(score<best || (score==best && i<current)) { best=score;current=i; }
                }
                open.Remove(current); closed[current]=true;
                if(current==target)
                {
                    var path=new List<int>();
                    while(current!=start) { path.Add(current);current=parent[current]; }
                    path.Reverse();return path;
                }
                int cx=current%s.width,cy=current/s.width;
                for(int dy=-1;dy<=1;dy++) for(int dx=-1;dx<=1;dx++)
                {
                    if((dx==0&&dy==0)||!s.Contains(cx+dx,cy+dy)) continue;
                    int next=s.Index(cx+dx,cy+dy);
                    if(closed[next]||!s.tiles[next].explored||s.tiles[next].terrain==TerrainKind.Ocean) continue;
                    int cost=distance[current]+Ruleset.StepCost(s.tiles[next].terrain);
                    if(cost>=distance[next]) continue;
                    distance[next]=cost;parent[next]=current;
                    if(!open.Contains(next))open.Add(next);
                }
            }
            return empty;
        }
        public static int MovementCharge(TerrainKind terrain, int remaining)
        {
            int price=Ruleset.StepCost(terrain);
            if(price==int.MaxValue||remaining<=0) return -1;
            if(price<=remaining)return price;
            return remaining==Ruleset.MoveBudget ? remaining : -1;
        }
        static CommandResult Move(GameState s,int id,int x,int y)
        {
            var u=s.Unit(id);
            if(u==null||u.owner!=s.player)return CommandResult.Fail("Выбери свой юнит.");
            if(!s.Contains(x,y))return CommandResult.Fail("За пределами острова.");
            if(u.movement<=0)return CommandResult.Fail("Движение закончено. Нажми Enter для нового хода.");
            var path=FindPath(s,u,x,y);
            if(path.Count==0)return CommandResult.Fail("Маршрут недоступен. Разведывай соседние неизвестные клетки по одной.");
            var result=CommandResult.Ok("Движение завершено.");
            foreach(int index in path)
            {
                int charge=MovementCharge(s.tiles[index].terrain,u.movement);
                if(charge<0)break;
                u.x=index%s.width;u.y=index/s.width;u.movement-=charge;
                Reveal(s,u.x,u.y,1,false);result.Travelled.Add(index);
            }
            if(result.Travelled.Count==0)return CommandResult.Fail(s.Tile(x,y).explored ? "Недостаточно движения или путь через воду." : "В этом направлении пройти нельзя.");
            AssignWorkers(s);
            if(result.Travelled.Count<path.Count)result.Message="Пройден доступный участок. Продолжи в следующем ходу.";
            return result;
        }
        public static string FoundingBlock(GameState s,int id)
        {
            var u=s.Unit(id);
            if(u==null||u.owner!=s.player||u.kind!=UnitKind.Settler)return "Для основания нужны переселенцы.";
            if(u.movement<=0)return "Переселенцам нужен новый ход.";
            var t=s.Tile(u.x,u.y);
            if(!t.explored||t.terrain==TerrainKind.Ocean||t.terrain==TerrainKind.Mountains)return "Здесь нельзя основать город.";
            if(s.cities.Any(c=>Ruleset.Distance(c.x,c.y,u.x,u.y)<Ruleset.MinimumCityDistance))return "До другого города должно быть не менее трёх клеток.";
            return null;
        }
        static CommandResult Found(GameState s,int id)
        {
            string block=FoundingBlock(s,id);if(block!=null)return CommandResult.Fail(block);
            var u=s.Unit(id);
            string[] names={"Аврора","Тихая бухта","Долина","Солнечный мыс","Новый берег","Высокий лес"};
            var city=new CityState{id=s.nextId++,x=u.x,y=u.y,owner=u.owner,name=names[s.cities.Count%names.Length]};
            s.cities.Add(city);s.units.Remove(u);Reveal(s,city.x,city.y,2,true);AssignWorkers(s);
            var r=CommandResult.Ok("Основан город «"+city.name+"».");r.CreatedId=city.id;return r;
        }
        public static void AssignWorkers(GameState s)
        {
            var used=new HashSet<int>(s.cities.Select(c=>s.Index(c.x,c.y)));
            foreach(var c in s.cities.OrderBy(c=>c.id))
            {
                c.workers.Clear(); var choices=new List<int>();
                for(int dy=-2;dy<=2;dy++)for(int dx=-2;dx<=2;dx++)
                {
                    if((Math.Abs(dx)==2&&Math.Abs(dy)==2)||!s.Contains(c.x+dx,c.y+dy))continue;
                    int i=s.Index(c.x+dx,c.y+dy);
                    if(!used.Contains(i)&&s.tiles[i].explored)choices.Add(i);
                }
                foreach(int i in choices.OrderByDescending(i=>Ruleset.YieldFor(s.tiles[i].terrain).Food)
                    .ThenByDescending(i=>Ruleset.YieldFor(s.tiles[i].terrain).Shields)
                    .ThenByDescending(i=>Ruleset.YieldFor(s.tiles[i].terrain).Trade).ThenBy(i=>i).Take(c.size))
                { c.workers.Add(i);used.Add(i); }
            }
        }
        public static CityIncome Income(GameState s, CityState c)
        {
            var center=Ruleset.YieldFor(s.Tile(c.x,c.y).terrain);
            int food=Math.Max(2,center.Food), shields=Math.Max(1,center.Shields), trade=Math.Max(1,center.Trade);
            foreach(int i in c.workers) { var v=Ruleset.YieldFor(s.tiles[i].terrain);food+=v.Food;shields+=v.Shields;trade+=v.Trade; }
            var home=s.units.Where(u=>u.homeCityId==c.id).ToArray();
            return new CityIncome(food,2*c.size+home.Count(u=>u.kind==UnitKind.Settler),shields,Math.Max(0,home.Length-c.size),trade);
        }
        static CommandResult EndTurn(GameState s)
        {
            AssignWorkers(s); var result=CommandResult.Ok("Начался новый ход.");
            foreach(var c in s.cities.OrderBy(c=>c.id))
            {
                var income=Income(s,c);c.food+=income.NetFood;
                if(c.food<0) { c.food=0;c.size=Math.Max(1,c.size-1);result.Events.Add(c.name+": нехватка пищи."); }
                else if(c.food>Ruleset.GrowthCost(c.size))
                {
                    if(c.size<Ruleset.MaxCitySize) { c.food-=Ruleset.GrowthCost(c.size);c.size++;result.Events.Add(c.name+": рост до "+c.size+" жителей."); }
                    else c.food=Ruleset.GrowthCost(c.size);
                }
                AssignWorkers(s); income=Income(s,c);
                if(income.NetShields<0)
                {
                    var remove=s.units.Where(u=>u.homeCityId==c.id).OrderByDescending(u=>Ruleset.Distance(u.x,u.y,c.x,c.y)).ThenByDescending(u=>u.id).FirstOrDefault();
                    if(remove!=null) { s.units.Remove(remove);result.Events.Add(c.name+": юнит распущен из-за содержания."); }
                }
                else if(c.production!=ProductionKind.None)c.shields+=income.NetShields;
                if(c.production!=ProductionKind.None && c.shields>=Ruleset.ProductionCost(c.production)
                    && (c.production!=ProductionKind.Settler||c.size>=2))
                {
                    var kind=c.production==ProductionKind.Settler?UnitKind.Settler:UnitKind.Militia;
                    var unit=new UnitState{id=s.nextId++,kind=kind,x=c.x,y=c.y,owner=c.owner,homeCityId=c.id};
                    s.units.Add(unit);c.shields=0;c.production=ProductionKind.None;
                    if(kind==UnitKind.Settler) { c.size--;c.food=Math.Min(c.food,Ruleset.GrowthCost(c.size)); }
                    result.Events.Add(c.name+": готовы "+Ruleset.UnitName(kind).ToLowerInvariant()+".");
                }
                s.trade+=Income(s,c).Trade;
            }
            AssignWorkers(s);s.turn++;
            foreach(var u in s.units)u.movement=Ruleset.MoveBudget;
            if(result.Events.Count>0)result.Message=string.Join("  •  ",result.Events);
            return result;
        }
        public static string Validate(GameState s)
        {
            if(s==null||s.width<3||s.height<3||s.width>64||s.height>64||s.tiles==null||s.tiles.Length!=s.width*s.height)
                return "Размер или данные карты повреждены.";
            if(s.ruleset!=Ruleset.Version||s.scenario!="first-shores-24"||s.turn<1||s.player!=1||s.trade<0)
                return "Неподдерживаемые правила или данные партии.";
            if(s.units==null||s.cities==null||s.units.Count>10000||s.cities.Count>576)return "Повреждён список объектов.";
            if(s.tiles.Any(t=>t==null||!Enum.IsDefined(typeof(TerrainKind),t.terrain)))return "Повреждён тип местности.";
            var ids=new HashSet<int>();var locations=new HashSet<int>();var worked=new HashSet<int>();
            foreach(var c in s.cities)
            {
                if(c==null||c.id<=0||!ids.Add(c.id)||c.owner!=1||!s.Contains(c.x,c.y)||!locations.Add(s.Index(c.x,c.y))
                    ||s.Tile(c.x,c.y).terrain==TerrainKind.Ocean||!s.Tile(c.x,c.y).explored||c.size<1||c.size>Ruleset.MaxCitySize
                    ||c.food<0||c.food>10000||c.shields<0||c.shields>100000||string.IsNullOrEmpty(c.name)||c.name.Length>100
                    ||!Enum.IsDefined(typeof(ProductionKind),c.production)||c.workers==null||c.workers.Count>c.size)
                    return "Повреждены данные города.";
            }
            foreach(var c in s.cities)foreach(int i in c.workers)
                if(i<0||i>=s.tiles.Length||!s.tiles[i].explored||locations.Contains(i)||!worked.Add(i)
                    ||Ruleset.Distance(c.x,c.y,i%s.width,i/s.width)>2
                    ||(Math.Abs(c.x-i%s.width)==2&&Math.Abs(c.y-i/s.width)==2))return "Повреждены назначения работников.";
            foreach(var u in s.units)
                if(u==null||u.id<=0||!ids.Add(u.id)||u.owner!=1||!s.Contains(u.x,u.y)||!s.Tile(u.x,u.y).explored
                    ||s.Tile(u.x,u.y).terrain==TerrainKind.Ocean||!Enum.IsDefined(typeof(UnitKind),u.kind)
                    ||u.movement<0||u.movement>Ruleset.MoveBudget||(u.homeCityId!=0&&s.City(u.homeCityId)==null))
                    return "Повреждены данные юнита.";
            if(s.nextId<=0||(ids.Count>0&&s.nextId<=ids.Max()))return "Повреждён счётчик идентификаторов.";
            return null;
        }
    }
}
