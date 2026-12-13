using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using Civ3D.Core;
using Civ3D.Game;
using Civ3D.Presentation;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.UIElements;

namespace Civ3D.UI
{
    public sealed class GameHud:MonoBehaviour
    {
        public UIDocument Document {get;private set;}
        public Action NewRequested,LoadRequested,SaveRequested,QuitRequested;
        GameSession session;WorldBuilder world;ViewModeController views;GameAudio audio;
        VisualElement root,bar,goal,inspect,footer,mapPanel,menu,walk,markers,menuCard;
        Label turn,resources,objective,toast,walkHint;Image minimap;
        Button nextTurn;Texture2D mapTexture;
        readonly Dictionary<string,Button> pins=new Dictionary<string,Button>();
        bool lastWalk,confirmNew;
        public void Initialize(GameSession s,WorldBuilder w,ViewModeController v,GameAudio a,PanelSettings panel)
        {
            session=s;world=w;views=v;audio=a;
            Document=gameObject.AddComponent<UIDocument>();Document.panelSettings=panel;
            var tree=Resources.Load<VisualTreeAsset>("UI/GameHUD");Document.visualTreeAsset=tree;
            root=Document.rootVisualElement;root.pickingMode=PickingMode.Ignore;
            var font=Resources.Load<Font>("UI/DejaVuSans");root.style.unityFontDefinition=FontDefinition.FromFont(font);
            bar=root.Q("bar");goal=root.Q("goal");inspect=root.Q("inspector");footer=root.Q("footer");
            mapPanel=root.Q("map-panel");menu=root.Q("menu");menuCard=root.Q("menu-card");walk=root.Q("walk");markers=root.Q("markers");
            markers.pickingMode=PickingMode.Ignore;
            turn=root.Q<Label>("turn");resources=root.Q<Label>("resources");objective=root.Q<Label>("objective");
            toast=root.Q<Label>("toast");toast.pickingMode=PickingMode.Ignore;walkHint=root.Q<Label>("walk-hint");
            var menuButton=root.Q<Button>("menu-button");menuButton.clicked+=ToggleMenu;menuButton.focusable=false;
            nextTurn=root.Q<Button>("next-turn");nextTurn.clicked+=EndTurn;nextTurn.focusable=false;
            var descend=root.Q<Button>("descend");descend.clicked+=()=>{views.EnterWalk();Refresh();};descend.focusable=false;
            var back=root.Q<Button>("return");back.clicked+=()=>{views.ExitWalk();Refresh();};back.focusable=false;
            minimap=root.Q<Image>("minimap");minimap.RegisterCallback<PointerDownEvent>(e=>
            {
                if(session.Walking||session.MenuOpen||!session.Started)return;
                int x=Mathf.Clamp((int)(e.localPosition.x/minimap.resolvedStyle.width*session.State.width),0,session.State.width-1);
                int y=Mathf.Clamp((int)((1-e.localPosition.y/minimap.resolvedStyle.height)*session.State.height),0,session.State.height-1);
                session.Select(x,y);views.FocusSelection();e.StopPropagation();
            });
            session.SelectionChanged+=Refresh;session.Notice+=OnNotice;session.Changed+=OnChanged;
            views.PointerBlocked=PointerOverUi;views.ToggleMenu=ToggleMenu;views.SaveRequested=()=>SaveRequested?.Invoke();
            BuildMenu();Refresh();ShowMenu(true);
        }
        void OnDestroy()
        {
            if(session!=null){session.SelectionChanged-=Refresh;session.Notice-=OnNotice;session.Changed-=OnChanged;}
            if(mapTexture!=null)Destroy(mapTexture);
        }
        void OnNotice(string text){toast.text=text;toast.style.opacity=1;Refresh();}
        void OnChanged(CommandResult result)
        {
            if(result==null){foreach(var pin in pins.Values)pin.RemoveFromHierarchy();pins.Clear();}
            else audio.Play(result.CreatedId>0||result.Events.Any(e=>e.Contains("готовы")||e.Contains("рост"))?"milestone":"turn");
            Refresh();
        }
        public void EndTurn(){session.Dispatch(new Command(CommandKind.EndTurn,expectedTurn:session.State.turn));}
        public void ToggleMenu(){ShowMenu(!session.MenuOpen);}
        public void ShowMenu(bool visible)
        {
            if(!session.Started)visible=true;session.MenuOpen=visible;menu.style.display=visible?DisplayStyle.Flex:DisplayStyle.None;
            if(visible){views.ReleaseMouse();confirmNew=false;BuildMenu();}else if(session.Walking)views.CaptureMouse();
        }
        public bool PointerOverUi()
        {
            if(menu.resolvedStyle.display!=DisplayStyle.None)return true;
            if(root.panel==null||Mouse.current==null)return false;
            Vector2 p=Mouse.current.position.ReadValue();p.y=Screen.height-p.y;
            var hit=root.panel.Pick(RuntimePanelUtils.ScreenToPanel(root.panel,p));
            while(hit!=null&&hit!=root)
            {if(hit.ClassListContains("panel")||hit.ClassListContains("pin")||hit is Button)return true;hit=hit.parent;}
            return false;
        }
        Label Label(VisualElement parent,string text,string cls="body")
        {var l=new Label(text);l.AddToClassList(cls);parent.Add(l);return l;}
        Button Button(VisualElement parent,string text,Action action,string cls="action")
        {var b=new Button(()=>{audio.Play("click");action();}){text=text,focusable=false};b.AddToClassList(cls);parent.Add(b);return b;}
        void Pair(VisualElement parent,string key,string value)
        {var row=new VisualElement();row.AddToClassList("pair");Label(row,key,"muted");Label(row,value,"value");parent.Add(row);}
        void Meter(VisualElement parent,string text,float fraction,string cls)
        {
            Label(parent,text,"small");var track=new VisualElement();track.AddToClassList("meter");var fill=new VisualElement();fill.AddToClassList(cls);
            fill.style.width=Length.Percent(Mathf.Clamp01(fraction)*100);track.Add(fill);parent.Add(track);
        }
        public void Refresh()
        {
            if(root==null)return;var s=session.State;bool walking=session.Walking;lastWalk=walking;
            bar.style.display=walking?DisplayStyle.None:DisplayStyle.Flex;goal.style.display=walking?DisplayStyle.None:DisplayStyle.Flex;
            inspect.style.display=walking?DisplayStyle.None:DisplayStyle.Flex;footer.style.display=walking?DisplayStyle.None:DisplayStyle.Flex;
            mapPanel.style.display=walking?DisplayStyle.None:DisplayStyle.Flex;markers.style.display=walking?DisplayStyle.None:DisplayStyle.Flex;
            walk.style.display=walking?DisplayStyle.Flex:DisplayStyle.None;
            turn.text="ХОД  "+s.turn.ToString("00");
            root.Q<Label>("map-title").text=$"ОСТРОВ  /  {s.width} × {s.height}";
            int food=0,shields=0,trade=0;foreach(var c in s.cities){var inc=Simulation.Income(s,c);food+=inc.NetFood;shields+=Math.Max(0,inc.NetShields);trade+=inc.Trade;}
            resources.text=$"ГОРОДА  {s.cities.Count}     ● ПИЩА  {Signed(food)}     ▣ ЩИТЫ  {Signed(shields)}     ◆ ТОРГОВЛЯ  {Signed(trade)}";
            objective.text=s.cities.Count>=2?"ДВА ГОРОДА ОСНОВАНЫ\nОстров стал твоим домом. Продолжай исследование или начни новую историю.":
                s.cities.Count==0?"01 / 02   Найди место для первого города\nВыбери переселенцев, исследуй долину и нажми B.":
                "01 / 02   Основать второй город\nВырастить население → построить переселенцев → найти новое место.";
            nextTurn.SetEnabled(session.Started&&!session.Busy&&!session.Walking&&!session.MenuOpen);
            toast.text=session.Message;BuildInspector();UpdateMap();UpdatePins();
        }
        string Signed(int value)=>value>=0?"+"+value:value.ToString();
        void BuildInspector()
        {
            inspect.Clear();var s=session.State;int x=session.SelectedX,y=session.SelectedY;
            if(!s.Contains(x,y))return;var tile=s.Tile(x,y);
            if(!tile.explored){Label(inspect,"НЕИЗВЕСТНЫЙ БЕРЕГ","eyebrow");Label(inspect,"Здесь ещё не ступала твоя экспедиция.","heading");Label(inspect,"Отправь юнит в соседнюю клетку. Прогулка не открывает карту.","muted");return;}
            var city=s.City(session.SelectedCity);var unit=s.Unit(session.SelectedUnit);
            if(city!=null)
            {
                Label(inspect,"ТВОЁ ПОСЕЛЕНИЕ","eyebrow");Label(inspect,city.name,"heading");
                var inc=Simulation.Income(s,city);Pair(inspect,"Население",city.size+"  •  "+(5000*city.size*(city.size+1)).ToString("N0")+" чел.");
                Pair(inspect,"● Пища",$"{inc.Food} − {inc.FoodCost} = {Signed(inc.NetFood)}");
                Pair(inspect,"▣ Щиты",$"{inc.Shields} − {inc.ShieldCost} = {Signed(inc.NetShields)}");Pair(inspect,"◆ Торговля",Signed(inc.Trade));
                string growth=city.size>=Ruleset.MaxCitySize?"Достигнут предел PoC: 6 жителей":inc.NetFood>0?"Рост через "+Math.Max(1,(Ruleset.GrowthCost(city.size)-city.food+1+inc.NetFood-1)/inc.NetFood)+" ход.":inc.NetFood==0?"Нет избытка пищи для роста":"Дефицит пищи: возможен голод";
                Meter(inspect,$"Пища  {city.food} / {Ruleset.GrowthCost(city.size)}   ·   {growth}",(float)city.food/Ruleset.GrowthCost(city.size),"food-fill");
                int cost=Ruleset.ProductionCost(city.production);
                string production=city.production==ProductionKind.None?"Выбери следующий заказ":city.production==ProductionKind.Settler&&city.size<2?"Нужно население 2. Щиты сохраняются.":inc.NetShields<=0?"Нет свободных щитов: проверь содержание":"Готовность через "+Math.Max(1,(cost-city.shields+inc.NetShields-1)/inc.NetShields)+" ход.";
                Meter(inspect,$"{Ruleset.ProductionName(city.production)}  {city.shields}"+(cost>0?$" / {cost}":""),cost>0?(float)city.shields/cost:0,"shield-fill");
                Label(inspect,production,"muted");
                var orders=new VisualElement();orders.AddToClassList("row");inspect.Add(orders);
                Button(orders,"Ополчение · 10",()=>session.Dispatch(new Command(CommandKind.SetProduction,city.id,production:ProductionKind.Militia)),city.production==ProductionKind.Militia?"active-order":"action");
                Button(orders,"Переселенцы · 40",()=>session.Dispatch(new Command(CommandKind.SetProduction,city.id,production:ProductionKind.Settler)),city.production==ProductionKind.Settler?"active-order":"action");
                Label(inspect,"РАБОТАЮЩИЕ КЛЕТКИ","eyebrow");
                Label(inspect,"Центр + "+string.Join(", ",city.workers.Select(i=>$"({i%s.width+1},{i/s.width+1}) {Ruleset.TerrainName(s.tiles[i].terrain).ToLowerInvariant()}")),"small");
                Label(inspect,"Торговля учитывается; наука и казна появятся в MVP.","small");
                AddStack(x,y);Button(inspect,"Спуститься в поселение   F",()=>{views.EnterWalk();Refresh();},"primary");
            }
            else if(unit!=null)
            {
                Label(inspect,"ЭКСПЕДИЦИЯ","eyebrow");Label(inspect,Ruleset.UnitName(unit.kind),"heading");
                Pair(inspect,"↗ Движение",$"{unit.movement/3f:0.#} / 1");Pair(inspect,"Местность",Ruleset.TerrainName(tile.terrain));
                Label(inspect,unit.movement>0?"ПКМ — идти по маршруту. На краю разведки доступен один шаг в неизвестность.":"Движение закончено. Нажми Enter, чтобы продолжить.","muted");
                if(unit.kind==UnitKind.Settler)
                {
                    var reason=Simulation.FoundingBlock(s,unit.id);var found=Button(inspect,"Основать город   B",()=>session.Dispatch(new Command(CommandKind.FoundCity,unit.id)),"primary");
                    found.SetEnabled(reason==null);if(reason!=null)Label(inspect,reason,"small");
                }
                var home=s.City(unit.homeCityId);if(home!=null)Label(inspect,"Родной город: "+home.name,"small");
                AddStack(x,y);var colocated=s.CityAt(x,y);if(colocated!=null)Button(inspect,"Открыть город «"+colocated.name+"»",()=>session.Select(x,y,explicitCity:colocated.id));
                Button(inspect,"Осмотреть с земли   F",()=>{views.EnterWalk();Refresh();});
            }
            else
            {
                Label(inspect,$"КЛЕТКА  {x+1} : {y+1}","eyebrow");Label(inspect,Ruleset.TerrainName(tile.terrain),"heading");
                var yield=Ruleset.YieldFor(tile.terrain);Pair(inspect,"● Пища",yield.Food.ToString());Pair(inspect,"▣ Щиты",yield.Shields.ToString());Pair(inspect,"◆ Торговля",yield.Trade.ToString());
                var button=Button(inspect,"Спуститься на землю   F",()=>{views.EnterWalk();Refresh();},"primary");button.SetEnabled(tile.terrain!=TerrainKind.Ocean);
            }
        }
        void AddStack(int x,int y)
        {
            var stack=session.State.units.Where(u=>u.x==x&&u.y==y).ToArray();if(stack.Length==0)return;
            Label(inspect,"ЮНИТЫ НА КЛЕТКЕ","eyebrow");
            foreach(var u in stack)Button(inspect,Ruleset.UnitName(u.kind)+$"  ·  #{u.id}  ·  {u.movement/3f:0.#} хода",()=>session.Select(x,y,u.id),"unit-row");
        }
        void UpdateMap()
        {
            var s=session.State;if(mapTexture==null||mapTexture.width!=s.width){if(mapTexture!=null)Destroy(mapTexture);mapTexture=new Texture2D(s.width,s.height){filterMode=FilterMode.Point};minimap.image=mapTexture;}
            var pixels=new Color[s.tiles.Length];for(int i=0;i<pixels.Length;i++)pixels[i]=s.tiles[i].explored?(s.tiles[i].terrain==TerrainKind.Ocean?Palette.Water:Palette.Terrain(s.tiles[i].terrain)):Palette.Fog;
            foreach(var c in s.cities)pixels[s.Index(c.x,c.y)]=Palette.Accent;foreach(var u in s.units)pixels[s.Index(u.x,u.y)]=Palette.Text;
            mapTexture.SetPixels(pixels);mapTexture.Apply();
        }
        void UpdatePins()
        {
            var valid=new HashSet<string>();
            foreach(var c in session.State.cities){string id="c"+c.id;valid.Add(id);Pin(id,c.name+"  "+c.size,()=>session.Select(c.x,c.y,explicitCity:c.id),true);}
            foreach(var u in session.State.units){string id="u"+u.id;valid.Add(id);Pin(id,u.kind==UnitKind.Settler?"П":"О",()=>session.Select(u.x,u.y,u.id),false);}
            foreach(var key in pins.Keys.Where(k=>!valid.Contains(k)).ToArray()){pins[key].RemoveFromHierarchy();pins.Remove(key);}
        }
        void Pin(string id,string text,Action select,bool city)
        {
            if(!pins.TryGetValue(id,out var pin)){pin=Button(markers,text,select,city?"city-pin":"unit-pin");pin.AddToClassList("pin");pins.Add(id,pin);}
            pin.text=text;
        }
        void BuildMenu()
        {
            menuCard.Clear();Label(menuCard,"CIV 3D  /  PROOF OF CONCEPT","eyebrow");Label(menuCard,"Попутанные\nберега","menu-title");
            Label(menuCard,"Один остров. Первые поселения.\nТвой мир с высоты и с земли.","menu-subtitle");
            if(session.Started)Button(menuCard,"Продолжить",()=>ShowMenu(false),"primary");
            Button(menuCard,confirmNew?"Начать заново — несохранённый прогресс будет потерян":"Новая история",()=>
            {if(session.Started&&!confirmNew){confirmNew=true;BuildMenu();return;}NewRequested?.Invoke();BuildMenu();ShowMenu(false);},session.Started?"action":"primary");
            Button(menuCard,"Загрузить сохранение",()=>LoadRequested?.Invoke());
            if(session.Started)Button(menuCard,"Сохранить партию   F5",()=>SaveRequested?.Invoke());
            if(session.Walking)Button(menuCard,"Вернуться к стратегии",()=>{views.ExitWalk();ShowMenu(false);Refresh();});
            var volume=new Slider("Звук",0,1){value=audio.Gain};volume.AddToClassList("volume");volume.RegisterValueChangedCallback(e=>audio.SetGain(e.newValue));menuCard.Add(volume);
            Button(menuCard,"Выйти из игры",()=>QuitRequested?.Invoke(),"quiet");
            Label(menuCard,"WASD — камера · ПКМ — движение · B — город\nEnter — ход · F — прогулка · F5 — сохранить","small");
            Label(menuCard,"Модели: Blender + Kenney CC0  ·  Шрифт: DejaVu\nИгра вдохновлена Civilization I. Неофициальный PoC.","credits");
        }
        void LateUpdate()
        {
            if(root==null)return;
            if(lastWalk!=session.Walking)Refresh();
            nextTurn.SetEnabled(session.Started&&!session.MenuOpen&&!session.Walking&&!session.Busy);
            if(session.Walking){walkHint.text=views.MouseCaptured?"WASD — идти  ·  мышь — смотреть  ·  Shift — быстрее  ·  Esc — меню":"Мышь освобождена. ЛКМ — продолжить осмотр.  F — к карте";return;}
            foreach(var pair in pins)
            {
                Vector3 p;bool city=pair.Key[0]=='c';int id=int.Parse(pair.Key.Substring(1));
                if(city){var c=session.State.City(id);if(c==null)continue;p=world.Center(c.x,c.y)+Vector3.up*11;}
                else{if(!world.Units.TryGetValue(id,out var u))continue;p=u.transform.position+Vector3.up*4.5f;}
                var screen=views.View.WorldToScreenPoint(p);var pin=pair.Value;
                bool visible=screen.z>0&&screen.x>0&&screen.x<Screen.width&&screen.y>0&&screen.y<Screen.height;
                pin.style.display=visible?DisplayStyle.Flex:DisplayStyle.None;if(!visible)continue;
                var point=RuntimePanelUtils.ScreenToPanel(root.panel,new Vector2(screen.x,Screen.height-screen.y));
                pin.style.left=point.x-(city?70:18);pin.style.top=point.y-(city?18:18);pin.style.width=city?140:36;
            }
        }
    }
}
