using System;
using System.IO;
using System.Linq;
using Civ3D.Core;
using Civ3D.Game;
using NUnit.Framework;
using UnityEngine;

namespace Civ3D.Tests
{
    public sealed class RulesAndSaveTests
    {
        static GameState Flat()
        {
            var s=new ScenarioData{startX=3,startY=3,rows=Enumerable.Repeat("ggggggggg",9).ToArray()}.Create();
            foreach(var t in s.tiles)t.explored=true;return s;
        }
        static CommandResult Do(GameState s,CommandKind kind,int id=0,int x=0,int y=0,ProductionKind production=ProductionKind.None)
            =>Simulation.Execute(s,new Command(kind,id,x,y,production));
        static CityState Found(GameState s){Assert.That(Do(s,CommandKind.FoundCity,1).Success,Is.True);return s.cities[0];}

        [Test] public void InvalidMovementCannotChangeStateAndExpensiveTerrainUsesTheWholeTurn()
        {
            var s=Flat();s.Tile(4,3).terrain=TerrainKind.Ocean;
            foreach(var target in new[]{new[]{-1,3},new[]{4,3}})
            {
                string before=JsonUtility.ToJson(s);Assert.That(Do(s,CommandKind.Move,1,target[0],target[1]).Success,Is.False);
                Assert.That(JsonUtility.ToJson(s),Is.EqualTo(before));
            }
            s.Tile(4,3).terrain=TerrainKind.Forest;s.units[0].movement=2;
            string partial=JsonUtility.ToJson(s);Assert.That(Do(s,CommandKind.Move,1,4,3).Success,Is.False);
            Assert.That(JsonUtility.ToJson(s),Is.EqualTo(partial));
            s.units[0].movement=3;Assert.That(Do(s,CommandKind.Move,1,4,3).Success,Is.True);
            Assert.That(s.units[0].movement,Is.Zero);
            Assert.That(Do(s,CommandKind.FoundCity,1).Success,Is.False);
            Do(s,CommandKind.EndTurn);Found(s);
            Assert.That(Do(s,CommandKind.FoundCity,1).Success,Is.False);
            Assert.That(s.units,Is.Empty);Assert.That(s.cities.Count,Is.EqualTo(1));
            int turn=s.turn;Assert.That(Simulation.Execute(s,new Command(CommandKind.EndTurn,expectedTurn:turn-1)).Success,Is.False);
            Assert.That(s.turn,Is.EqualTo(turn));
        }

        [Test] public void FrontierPreviewDoesNotReadHiddenTerrainOrRevealRejectedWater()
        {
            var s=Flat();s.Tile(4,3).explored=false;s.Tile(4,3).terrain=TerrainKind.Ocean;
            var water=Simulation.FindPath(s,s.units[0],4,3);s.Tile(4,3).terrain=TerrainKind.Mountains;
            CollectionAssert.AreEqual(water,Simulation.FindPath(s,s.units[0],4,3));
            s.Tile(4,3).terrain=TerrainKind.Ocean;string before=JsonUtility.ToJson(s);
            Assert.That(Do(s,CommandKind.Move,1,4,3).Success,Is.False);Assert.That(JsonUtility.ToJson(s),Is.EqualTo(before));
        }

        [Test] public void GrowthPopulationGateAndProductionAreAppliedOnce()
        {
            var s=Flat();var c=Found(s);c.production=ProductionKind.Settler;c.shields=40;c.food=18;
            Do(s,CommandKind.EndTurn);Assert.That(c.food,Is.EqualTo(20));Assert.That(c.size,Is.EqualTo(1));
            Assert.That(s.units,Is.Empty,"Strict growth threshold; settlers require population two.");
            Do(s,CommandKind.EndTurn);
            Assert.That(s.units.Count,Is.EqualTo(1));Assert.That(s.units[0].kind,Is.EqualTo(UnitKind.Settler));
            Assert.That(s.units[0].homeCityId,Is.EqualTo(c.id));Assert.That(c.size,Is.EqualTo(1));
            Assert.That(c.shields,Is.Zero);Assert.That(c.production,Is.EqualTo(ProductionKind.None));
            Do(s,CommandKind.EndTurn);Assert.That(s.units.Count,Is.EqualTo(1));
            Assert.That(Simulation.Income(s,c).FoodCost,Is.EqualTo(3));
        }

        [Test] public void DeficitsAndSharedWorkersRespectStableOwnership()
        {
            var s=Flat();var c=Found(s);c.size=3;
            foreach(var t in s.tiles)t.terrain=TerrainKind.Plains;
            for(int i=0;i<9;i++)s.units.Add(new UnitState{id=s.nextId++,kind=UnitKind.Militia,x=3,y=3,homeCityId=c.id});
            s.units.Last().x=8;int distant=s.units.Last().id;Simulation.AssignWorkers(s);
            Do(s,CommandKind.EndTurn);
            Assert.That(c.size,Is.EqualTo(2));Assert.That(c.food,Is.Zero);Assert.That(s.Unit(distant),Is.Null);
            Assert.That(s.units.Count,Is.EqualTo(8));
            var second=new CityState{id=s.nextId++,x=6,y=3,name="Second",size=3};s.cities.Add(second);Simulation.AssignWorkers(s);
            var worked=s.cities.SelectMany(v=>v.workers).ToArray();Assert.That(worked.Distinct().Count(),Is.EqualTo(worked.Length));
            Assert.That(Simulation.Validate(s),Is.Null);
        }

        [Test] public void PreparedIslandReachesTwoCitiesWithinThirtyTurns()
        {
            var s=JsonUtility.FromJson<ScenarioData>(Resources.Load<TextAsset>("Data/Island").text).Create();
            Assert.That(Do(s,CommandKind.Move,1,8,8).Success,Is.True);Do(s,CommandKind.EndTurn);var c=Found(s);
            while(!s.units.Any(u=>u.kind==UnitKind.Militia)&&s.turn<30)Do(s,CommandKind.EndTurn);
            Assert.That(s.turn,Is.EqualTo(7));Do(s,CommandKind.SetProduction,c.id,production:ProductionKind.Settler);
            while(!s.units.Any(u=>u.kind==UnitKind.Settler)&&s.turn<30)Do(s,CommandKind.EndTurn);
            Assert.That(s.turn,Is.EqualTo(22));var settler=s.units.First(u=>u.kind==UnitKind.Settler);
            while(settler.x<13){if(settler.movement==0)Do(s,CommandKind.EndTurn);Assert.That(Do(s,CommandKind.Move,settler.id,settler.x+1,8).Success,Is.True);}
            Do(s,CommandKind.EndTurn);Assert.That(Do(s,CommandKind.FoundCity,settler.id).Success,Is.True);
            Assert.That(s.cities.Count,Is.EqualTo(2));Assert.That(s.turn,Is.EqualTo(27));Assert.That(Simulation.Validate(s),Is.Null);
        }

        [Test] public void SaveRoundTripHasIdenticalContinuationAndCorruptionPreservesBackup()
        {
            string directory=Path.Combine(Path.GetTempPath(),"Civ3D-tests-"+Guid.NewGuid());
            try
            {
                var s=Flat();Found(s);var save=new SaveService(directory);var view=new CameraSnapshot{tileX=3,tileY=3,targetX=84,targetZ=84,unitId=0,cityId=s.cities[0].id};
                save.Save(s,view,"test");var loaded=save.Load(out _);
                Assert.That(JsonUtility.ToJson(loaded.state),Is.EqualTo(JsonUtility.ToJson(s)));
                Do(s,CommandKind.EndTurn);Do(loaded.state,CommandKind.EndTurn);
                Assert.That(JsonUtility.ToJson(loaded.state),Is.EqualTo(JsonUtility.ToJson(s)));
                save.Save(s,view,"test");string backup=File.ReadAllText(save.BackupPath);
                File.WriteAllText(save.Path,"broken-json");var recovered=save.Load(out var warning);
                Assert.That(warning,Is.Not.Empty);Assert.That(recovered.state.turn,Is.EqualTo(1));
                Assert.That(File.ReadAllText(save.Path),Is.EqualTo("broken-json"));Assert.That(File.ReadAllText(save.BackupPath),Is.EqualTo(backup));
                Assert.Throws<InvalidDataException>(()=>SaveService.Decode(backup.Replace("\"schema\": 1","\"schema\": 99")));
            }
            finally{if(Directory.Exists(directory))Directory.Delete(directory,true);}
        }
    }
}
