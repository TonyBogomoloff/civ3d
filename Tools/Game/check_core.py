#!/usr/bin/env python3
"""Compile and execute the real scene-independent campaign without an Editor license."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[2]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--editor", type=Path, default=Path.home() / "Unity/Hub/Editor/6000.6.0f1/Editor")
    args = parser.parse_args()
    data = json.loads((ROOT / "Game/Assets/_Project/Resources/Data/Island.json").read_text())
    source = r'''
using System; using System.Linq; using Civ3D.Core;
class CoreScenarioCheck {
 static void Check(bool v,string reason){if(!v)throw new Exception(reason);}
 static CommandResult Do(GameState s,CommandKind kind,int id=0,int x=0,int y=0,ProductionKind p=ProductionKind.None){return Simulation.Execute(s,new Command(kind,id,x,y,p));}
 static void Main(){
  var d=new ScenarioData{startX=__X__,startY=__Y__,rows=new string[]{__ROWS__}};var s=d.Create();
  Check(Do(s,CommandKind.Move,1,8,8).Success,"initial move");
  Check(!Do(s,CommandKind.FoundCity,1).Success,"movement gate");Do(s,CommandKind.EndTurn);
  Check(Do(s,CommandKind.FoundCity,1).Success,"first city");
  Check(!Do(s,CommandKind.FoundCity,1).Success&&s.cities.Count==1,"duplicate found");
  while(!s.units.Any(u=>u.kind==UnitKind.Militia)&&s.turn<30)Do(s,CommandKind.EndTurn);
  Check(s.units.Any(u=>u.kind==UnitKind.Militia),"militia missing");Console.WriteLine("Militia: turn "+s.turn);
  Do(s,CommandKind.SetProduction,s.cities[0].id,p:ProductionKind.Settler);
  while(!s.units.Any(u=>u.kind==UnitKind.Settler)&&s.turn<30)Do(s,CommandKind.EndTurn);
  Check(s.units.Any(u=>u.kind==UnitKind.Settler),"settlers missing");Console.WriteLine("Settlers: turn "+s.turn);
  var settler=s.units.First(u=>u.kind==UnitKind.Settler);
  while(settler.x<13){if(settler.movement==0)Do(s,CommandKind.EndTurn);Check(Do(s,CommandKind.Move,settler.id,settler.x+1,8).Success,"travel");}
  Do(s,CommandKind.EndTurn);Check(Do(s,CommandKind.FoundCity,settler.id).Success,"second city");
  Check(s.turn<=30&&s.cities.Count==2,"campaign target");Check(Simulation.Validate(s)==null,"valid state");
  var workers=s.cities.SelectMany(c=>c.workers).ToArray();Check(workers.Distinct().Count()==workers.Length,"double allocation");
  int turn=s.turn;Check(!Simulation.Execute(s,new Command(CommandKind.EndTurn,expectedTurn:turn-1)).Success&&s.turn==turn,"stale command");
  Console.WriteLine("PASS: second city at turn "+s.turn+"; no resource injection, no duplicate workers");
 }
}'''
    source = source.replace("__X__", str(data["startX"])).replace("__Y__", str(data["startY"]))
    source = source.replace("__ROWS__", ",".join(json.dumps(row) for row in data["rows"]))
    mono = args.editor / "Data/MonoBleedingEdge/bin/mono"
    compiler = args.editor / "Data/MonoBleedingEdge/lib/mono/4.5/csc.exe"
    core = ROOT / "Game/Assets/_Project/Core"
    with tempfile.TemporaryDirectory(prefix="civ3d-core-") as temporary:
        path = Path(temporary)
        (path / "Check.cs").write_text(source)
        subprocess.run([str(mono), str(compiler), "-nologo", "-out:"+str(path / "Check.exe"),
                        str(core / "State.cs"), str(core / "Simulation.cs"), str(path / "Check.cs")], check=True)
        subprocess.run([str(mono), str(path / "Check.exe")], check=True)


if __name__ == "__main__":
    main()
