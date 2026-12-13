using System;
using System.Collections;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Linq;
using Civ3D.Core;
using Civ3D.Game;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.LowLevel;
using UnityEngine.UIElements;
using Debug=UnityEngine.Debug;

namespace Civ3D
{
    // Explicit, reproducible acceptance mode. Ordinary launches never instantiate this component.
    // The campaign uses the same commands and controller input as play, with no grants or map edits.
    public sealed class PlayerAcceptance:MonoBehaviour
    {
        [Serializable] public sealed class Performance
        {public string view;public int frames,timingSamples;public float meanMs,p95Ms,fps;public double meanCpuMs,meanGpuMs;}
        [Serializable] public sealed class Receipt
        {
            public string phase,build,utc,cpu,gpu,resolution,error;
            public bool passed;public int turn,cities,units;
            public double maxCommandMs,turnFixtureMs;
            public List<string> checks=new List<string>(),screenshots=new List<string>();
            public List<Performance> performance=new List<Performance>();
        }
        GameBootstrap boot;Receipt receipt;string output;bool runtimeError;
        void Start()
        {
            boot=GetComponent<GameBootstrap>();output=GameBootstrap.Argument("--verification-output");
            if(string.IsNullOrEmpty(output))throw new ArgumentException("--verification-output is required for verification.");
            // Dedicated devices keep the acceptance run independent of input in other desktop apps.
            // Ordinary launches do not instantiate this component or change input settings.
            InputSystem.settings.backgroundBehavior=InputSettings.BackgroundBehavior.IgnoreFocus;
            if(Keyboard.current!=null)InputSystem.DisableDevice(Keyboard.current);
            if(Mouse.current!=null)InputSystem.DisableDevice(Mouse.current);
            InputSystem.AddDevice<Keyboard>("AcceptanceKeyboard");InputSystem.AddDevice<Mouse>("AcceptanceMouse");
            Directory.CreateDirectory(output);
            receipt=new Receipt{phase=GameBootstrap.Argument("--verify-poc"),build=boot.BuildVersion,utc=DateTime.UtcNow.ToString("o"),
                cpu=SystemInfo.processorType,gpu=SystemInfo.graphicsDeviceName,resolution=Screen.width+"×"+Screen.height};
            Application.logMessageReceived+=Log;StartCoroutine(Guard(Run()));
        }
        void Log(string message,string trace,LogType type)
        {if(type==LogType.Exception||type==LogType.Error||type==LogType.Assert){runtimeError=true;receipt.error=message;}}
        IEnumerator Guard(IEnumerator run)
        {
            var stack=new Stack<IEnumerator>();stack.Push(run);string failure=null;
            while(stack.Count>0)
            {
                object step=null;bool next=false;
                try{next=stack.Peek().MoveNext();if(next)step=stack.Peek().Current;}
                catch(Exception e){failure=e.ToString();break;}
                if(!next){stack.Pop();continue;}
                if(step is IEnumerator child){stack.Push(child);continue;}
                yield return step;
            }
            receipt.passed=failure==null&&!runtimeError;if(failure!=null)receipt.error=failure;
            if(!receipt.passed)yield return Capture("FAIL-"+receipt.phase);
            receipt.turn=boot.Session.State.turn;receipt.cities=boot.Session.State.cities.Count;receipt.units=boot.Session.State.units.Count;
            File.WriteAllText(Path.Combine(output,receipt.phase+"-receipt.json"),JsonUtility.ToJson(receipt,true));
            boot.Views.ReleaseMouse();Application.logMessageReceived-=Log;
            Debug.Log("POC_ACCEPTANCE "+(receipt.passed?"PASS":"FAIL")+" "+receipt.phase+" "+receipt.error);
            Application.Quit(receipt.passed?0:1);
        }
        void Check(bool value,string label){if(!value)throw new InvalidOperationException(label);receipt.checks.Add(label);}
        Bounds BoundsOf(GameObject model)
        {
            var renderers=model.GetComponentsInChildren<Renderer>();var bounds=renderers[0].bounds;
            foreach(var renderer in renderers)bounds.Encapsulate(renderer.bounds);return bounds;
        }
        CommandResult Command(CommandKind kind,int id=0,int x=0,int y=0,ProductionKind production=ProductionKind.None)
        {
            var watch=Stopwatch.StartNew();var result=boot.Session.Dispatch(new Command(kind,id,x,y,production,boot.Session.State.turn));watch.Stop();
            receipt.maxCommandMs=Math.Max(receipt.maxCommandMs,watch.Elapsed.TotalMilliseconds);
            if(!result.Success)throw new InvalidOperationException(kind+": "+result.Message);return result;
        }
        IEnumerator Capture(string name)
        {
            yield return null;yield return new WaitForEndOfFrame();
            var texture=ScreenCapture.CaptureScreenshotAsTexture();string file=Path.Combine(output,name+".png");
            File.WriteAllBytes(file,texture.EncodeToPNG());Destroy(texture);receipt.screenshots.Add(file);
        }
        IEnumerator Frames(int count){for(int i=0;i<count;i++)yield return null;}
        IEnumerator Press(Key key,int frames=1)
        {
            if(!Application.isFocused)boot.Views.SendMessage("OnApplicationFocus",true);
            InputSystem.QueueStateEvent(Keyboard.current,new KeyboardState(key));yield return Frames(frames);
            InputSystem.QueueStateEvent(Keyboard.current,new KeyboardState());yield return Frames(2);
        }
        IEnumerator Measure(string view)
        {
            Application.targetFrameRate=-1;yield return Frames(90);var values=new List<float>();
            var timing=new FrameTiming[1];double cpu=0,gpu=0;int samples=0;
            for(int i=0;i<240;i++)
            {
                FrameTimingManager.CaptureFrameTimings();yield return null;values.Add(Time.unscaledDeltaTime*1000);
                if(FrameTimingManager.GetLatestTimings(1,timing)>0){cpu+=timing[0].cpuFrameTime;gpu+=timing[0].gpuFrameTime;samples++;}
            }
            values.Sort();receipt.performance.Add(new Performance{view=view,frames=values.Count,meanMs=values.Average(),p95Ms=values[(int)(values.Count*.95f)],fps=1000/values.Average(),
                timingSamples=samples,meanCpuMs=samples>0?cpu/samples:0,meanGpuMs=samples>0?gpu/samples:0});
            Application.targetFrameRate=60;
        }
        IEnumerator Walk(string name,int frames=80)
        {
            string before=JsonUtility.ToJson(boot.Session.State),camera=JsonUtility.ToJson(boot.Views.Snapshot());
            yield return Press(Key.F);Check(boot.Session.Walking,"Safe walk entry: "+name);
            Check(Mathf.Abs(boot.Views.View.transform.position.y-boot.Views.ObserverPosition.y-1.7f)<.01f,"Observer eye height is 1.7 metres: "+name);
            var position=boot.Views.ObserverPosition;yield return Press(Key.D,frames);
            Check(Vector3.Distance(position,boot.Views.ObserverPosition)>.4f,"CharacterController moves through the rendered world: "+name);
            Check(boot.World.IsWalkable(boot.Views.ObserverPosition),"Observer remains on explored dry land: "+name);
            yield return Press(Key.Enter);yield return Press(Key.B);
            Check(JsonUtility.ToJson(boot.Session.State)==before,"Walk and strategy keys preserve all logical state: "+name);
            yield return Capture(name+"-walk");
            if(name=="M6-city")yield return Measure("walk");
            if(name=="M6-grown-settlement")
            {
                Screen.SetResolution(1280,720,FullScreenMode.Windowed);yield return Frames(20);
                Check(Screen.width==1280&&Screen.height==720,"Player window resizes during walk");
                boot.Views.SendMessage("OnApplicationFocus",false);yield return Frames(2);
                Check(!boot.Views.MouseCaptured,"Focus-loss callback releases the cursor");
                boot.Views.SendMessage("OnApplicationFocus",true);boot.Views.CaptureMouse();
                Screen.SetResolution(1920,1080,FullScreenMode.Windowed);yield return Frames(20);
                Check(Screen.width==1920&&Screen.height==1080,"Player returns to 1080p after resize");
            }
            yield return Press(Key.Escape);Check(boot.Session.MenuOpen&&!boot.Views.MouseCaptured,"Pause releases cursor: "+name);
            boot.Hud.ShowMenu(false);yield return Press(Key.F);
            Check(!boot.Session.Walking&&!boot.Views.MouseCaptured,"Return releases cursor: "+name);
            Check(JsonUtility.ToJson(boot.Views.Snapshot())==camera,"Camera and selection restored: "+name);
            Check(JsonUtility.ToJson(boot.Session.State)==before,"State unchanged after round trip: "+name);
        }
        IEnumerator Run()
        {
            yield return Frames(20);
            if(receipt.phase=="probe")
            {
                Check(boot.visualProbe&&boot.Session.State.width==6,"M1 6×6 probe scene");
                var oak=boot.World.GetComponentsInChildren<Transform>().First(t=>t.name=="tree_oak");
                var house=boot.World.GetComponentsInChildren<Transform>().First(t=>t.name=="house_a");
                float oakHeight=BoundsOf(oak.gameObject).size.y,houseHeight=BoundsOf(house.gameObject).size.y;
                float humanHeight=BoundsOf(boot.World.Units.Values.First().gameObject).size.y;
                Check(oakHeight>5&&oakHeight<8&&houseHeight>3.5f&&houseHeight<4.2f&&humanHeight>1.7f&&humanHeight<2.3f,
                    "FBX axes preserve upright 6.4 m oak, 3.9 m house and 2.04 m militia");
                yield return Capture("M1-strategy");yield return Walk("M1-house");
                foreach(var tile in new[]{new[]{3,1},new[]{4,1},new[]{4,3}})
                {boot.Session.Select(tile[0],tile[1]);yield return Walk("M1-tile-"+tile[0]+"-"+tile[1],40);}
                yield break;
            }
            if(receipt.phase=="reload")
            {
                Check(!boot.Session.Started,"Separate process starts at main menu");boot.LoadGame();yield return Frames(30);
                Check(boot.Session.Started&&boot.Session.State.cities.Count==2&&!boot.Session.Walking,"M7 loaded both cities in strategy after process restart");
                string saved=File.ReadAllText(Path.Combine(output,"expected-saved-state.json"));
                Check(JsonUtility.ToJson(boot.Session.State)==saved,"Reload exactly equals saved logical state");
                Check(JsonUtility.ToJson(boot.Views.Snapshot())==File.ReadAllText(Path.Combine(output,"expected-camera.json")),"Reload restores camera and selection");
                Command(CommandKind.EndTurn);
                Check(JsonUtility.ToJson(boot.Session.State)==File.ReadAllText(Path.Combine(output,"expected-next-state.json")),"Next command after restart is deterministic");
                yield return Capture("M7-reloaded-next-turn");yield return Measure("strategy");
                yield return Walk("M6-city");yield break;
            }
            if(receipt.phase=="growth")
            {
                boot.LoadGame();yield return Frames(30);
                Check(boot.Session.Started&&boot.Session.State.cities.Count==2,"Continue the saved two-city campaign");
                var growing=boot.Session.State.cities[0];int limit=boot.Session.State.turn+100;
                while(growing.size<4&&boot.Session.State.turn<limit){Command(CommandKind.EndTurn);yield return null;}
                Check(growing.size>=4,"Third settlement stage reached by ordinary turns without resource grants");
                boot.Session.Select(growing.x,growing.y,explicitCity:growing.id);boot.Views.Strategy.distance=100;boot.Views.FocusSelection();yield return Frames(40);
                var buildings=boot.World.Cities[growing.id].Cast<Transform>().Select(t=>BoundsOf(t.gameObject)).ToArray();
                bool separate=true;
                for(int i=0;i<buildings.Length;i++)for(int j=i+1;j<buildings.Length;j++)
                    if(buildings[i].min.x<buildings[j].max.x&&buildings[i].max.x>buildings[j].min.x
                        &&buildings[i].min.z<buildings[j].max.z&&buildings[i].max.z>buildings[j].min.z)separate=false;
                Check(buildings.Length==9&&separate,"Third-stage buildings have separate ground footprints");
                yield return Capture("M6-grown-settlement");yield return Walk("M6-grown-settlement");
                Check(Simulation.Validate(boot.Session.State)==null,"Workers remain unique after both cities grow");yield break;
            }
            Check(receipt.phase=="campaign","Known acceptance phase");
            yield return Capture("M7-main-menu");
            // Invoke the public menu action, then use the game's input controller and command dispatcher.
            boot.Hud.NewRequested();yield return Frames(20);
            Check(boot.Session.Started&&boot.Session.State.width==24,"M3 new 24×24 island");
            yield return Capture("M3-first-expedition");
            Command(CommandKind.Move,1,8,8);yield return Frames(45);Command(CommandKind.EndTurn);Command(CommandKind.FoundCity,1);
            yield return Frames(40);yield return Capture("M4-first-city");var city=boot.Session.State.cities[0];
            while(!boot.Session.State.units.Any(u=>u.kind==UnitKind.Militia)&&boot.Session.State.turn<30){Command(CommandKind.EndTurn);yield return null;}
            Check(boot.Session.State.turn==7,"Militia produced on turn seven");
            Command(CommandKind.SetProduction,city.id,production:ProductionKind.Settler);
            var scout=boot.Session.State.units.First(u=>u.kind==UnitKind.Militia);
            int[][] route={new[]{7,8},new[]{6,8},new[]{5,8},new[]{4,8},new[]{3,8},new[]{3,9},new[]{3,10},new[]{4,11},new[]{5,12}};int step=0;
            while(!boot.Session.State.units.Any(u=>u.kind==UnitKind.Settler)&&boot.Session.State.turn<30)
            {
                if(step<route.Length){Command(CommandKind.Move,scout.id,route[step][0],route[step][1]);step++;}
                Command(CommandKind.EndTurn);yield return null;
                if(boot.Session.State.turn==13){yield return Frames(35);yield return Capture("M4-growth-and-scout");}
            }
            Check(boot.Session.State.turn==22,"New settlers produced on turn twenty-two");
            boot.Session.Select(city.x,city.y,explicitCity:city.id);boot.Views.FocusSelection();yield return Walk("M6-city");
            foreach(var tile in new[]{new[]{5,8},new[]{4,8},new[]{3,8}})
            {boot.Session.Select(tile[0],tile[1]);yield return Walk("M3-terrain-"+tile[0]+"-"+tile[1],40);}
            boot.Session.Select(0,0);Check(!boot.Views.EnterWalk(),"Unknown tile rejects walk entry");
            var settler=boot.Session.State.units.First(u=>u.kind==UnitKind.Settler);boot.Session.Select(settler.x,settler.y,settler.id);
            while(settler.x<13)
            {if(settler.movement==0)Command(CommandKind.EndTurn);Command(CommandKind.Move,settler.id,settler.x+1,8);yield return Frames(32);}
            Command(CommandKind.EndTurn);Command(CommandKind.FoundCity,settler.id);yield return Frames(40);
            Check(boot.Session.State.cities.Count==2&&boot.Session.State.turn==27,"M5 second city on turn twenty-seven without resource grants");
            Check(Simulation.Validate(boot.Session.State)==null,"Both cities have valid unique workers");
            var overview=boot.Views.Snapshot();overview.targetX=boot.Session.State.cities.Average(c=>(c.x+.5f)*24);
            overview.targetZ=boot.Session.State.cities.Average(c=>(c.y+.5f)*24);overview.distance=220;boot.Views.Restore(overview);
            yield return Frames(20);yield return Capture("M5-two-cities");
            var state=boot.Session.State;string exact=JsonUtility.ToJson(state);string cameraState=JsonUtility.ToJson(boot.Views.Snapshot());
            yield return Press(Key.F);Check(boot.Session.Walking,"Save from first person");yield return Press(Key.F5);
            Check(boot.Saves.Exists,"F5 writes the save from first person");var loaded=boot.Saves.Load(out _);
            Check(JsonUtility.ToJson(loaded.state)==exact,"Save contains game state without an observer unit");
            Check(JsonUtility.ToJson(loaded.view)==cameraState,"Save contains strategic camera");
            File.WriteAllText(Path.Combine(output,"expected-saved-state.json"),exact);File.WriteAllText(Path.Combine(output,"expected-camera.json"),cameraState);
            Simulation.Execute(loaded.state,new Command(CommandKind.EndTurn));File.WriteAllText(Path.Combine(output,"expected-next-state.json"),JsonUtility.ToJson(loaded.state));
            var fixture=JsonUtility.FromJson<GameState>(exact);
            while(fixture.units.Count<10)fixture.units.Add(new UnitState{id=fixture.nextId++,kind=UnitKind.Militia,x=fixture.cities[0].x,y=fixture.cities[0].y});
            var timer=Stopwatch.StartNew();Simulation.Execute(fixture,new Command(CommandKind.EndTurn));timer.Stop();receipt.turnFixtureMs=timer.Elapsed.TotalMilliseconds;
            Check(receipt.turnFixtureMs<100,"Two-city ten-unit turn is below 100 ms");
            yield return Capture("M7-save-during-walk");
        }
    }
}
