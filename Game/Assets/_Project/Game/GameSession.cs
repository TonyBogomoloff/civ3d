using System;
using Civ3D.Core;

namespace Civ3D.Game
{
    public sealed class GameSession
    {
        public GameState State {get;private set;}
        public int SelectedUnit,SelectedCity,SelectedX,SelectedY;
        public bool Walking {get;set;}
        public bool MenuOpen {get;set;}
        public bool Busy {get;private set;}
        public bool Started {get;private set;}
        public string Message {get;private set;}="Исследуй остров и основай два города.";
        public event Action<CommandResult> Changed;
        public event Action SelectionChanged;
        public event Action<string> Notice;
        readonly ScenarioData scenario;
        public GameSession(ScenarioData data) { scenario=data;State=data.Create();SelectedUnit=1;SelectedX=data.startX;SelectedY=data.startY; }
        public void NewGame()
        {
            State=scenario.Create();Started=true;Walking=false;MenuOpen=false;SelectedUnit=1;SelectedCity=0;
            SelectedX=scenario.startX;SelectedY=scenario.startY;Message="Первая экспедиция. ПКМ — движение, B — основать город.";
            Changed?.Invoke(null);SelectionChanged?.Invoke();
        }
        public void Load(GameState state,CameraSnapshot view)
        {
            var error=Simulation.Validate(state);if(error!=null)throw new ArgumentException(error);
            State=state;Started=true;Walking=false;MenuOpen=false;SelectedUnit=state.Unit(view.unitId)!=null?view.unitId:0;
            SelectedCity=state.City(view.cityId)!=null?view.cityId:0;SelectedX=view.tileX;SelectedY=view.tileY;
            Changed?.Invoke(null);SelectionChanged?.Invoke();
        }
        public void Select(int x,int y,int explicitUnit=0,int explicitCity=0)
        {
            if(!State.Contains(x,y)||Walking)return;
            SelectedX=x;SelectedY=y;SelectedUnit=0;SelectedCity=0;
            if(State.Tile(x,y).explored)
            {
                var city=State.CityAt(x,y);
                var unit=explicitUnit>0?State.Unit(explicitUnit):State.units.Find(u=>u.x==x&&u.y==y);
                if(explicitCity>0){SelectedCity=explicitCity;}
                else if(unit!=null)SelectedUnit=unit.id;
                else if(city!=null)SelectedCity=city.id;
            }
            SelectionChanged?.Invoke();
        }
        public void NextUnit()
        {
            var available=State.units.FindAll(u=>u.owner==State.player&&u.movement>0);
            if(available.Count==0){Notify("Все юниты завершили движение.");return;}
            int current=available.FindIndex(u=>u.id==SelectedUnit);var next=available[(current+1)%available.Count];Select(next.x,next.y,next.id);
        }
        public CommandResult Dispatch(Command command)
        {
            if(!Started||Busy||Walking||MenuOpen)return CommandResult.Fail(Walking?"В прогулке команды партии отключены.":"Закрой меню, чтобы продолжить.");
            Busy=true;CommandResult result;
            try
            {
                result=Simulation.Execute(State,command);
                if(result.Success)
                {
                    if(command.Kind==CommandKind.FoundCity){SelectedCity=result.CreatedId;SelectedUnit=0;}
                    var u=State.Unit(SelectedUnit);if(u!=null){SelectedX=u.x;SelectedY=u.y;}
                    else if(SelectedUnit>0)SelectedUnit=0;
                    Changed?.Invoke(result);SelectionChanged?.Invoke();
                }
            }
            finally {Busy=false;}
            Notify(result.Message);return result;
        }
        public void Notify(string message){Message=message;Notice?.Invoke(message);}
    }
}
