using System;
using Civ3D.Core;
using Civ3D.Game;
using Civ3D.Presentation;
using Civ3D.UI;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using UnityEngine.UIElements;

namespace Civ3D
{
    public sealed class GameBootstrap:MonoBehaviour
    {
        public bool visualProbe,startInGame;
        public GameSession Session {get;private set;}
        public WorldBuilder World {get;private set;}
        public ViewModeController Views {get;private set;}
        public GameHud Hud {get;private set;}
        public SaveService Saves {get;private set;}
        public string BuildVersion=>Resources.Load<TextAsset>("Data/BuildVersion")?.text.Trim()??"0.1.0-development";
        GameState displayed;
        public static string Argument(string name)
        {
            var args=Environment.GetCommandLineArgs();int i=Array.IndexOf(args,name);return i>=0&&i+1<args.Length?args[i+1]:null;
        }
        void Awake()
        {
            Application.runInBackground=true;Application.targetFrameRate=60;QualitySettings.vSyncCount=0;
            var data=JsonUtility.FromJson<ScenarioData>(Resources.Load<TextAsset>("Data/Island").text);
            if(visualProbe)data=new ScenarioData{startX=2,startY=2,rows=new[]{"~~gggg","~~ggff","~~ggff","~~gghh","~~gghh","~~gggg"}};
            Session=new GameSession(data);
            // Keep existing campaigns accessible after the display-name change.
            string savePath=Argument("--save-directory")??System.IO.Path.Combine(System.IO.Path.GetDirectoryName(Application.persistentDataPath),"Первые берега");Saves=new SaveService(savePath);
            SetupLighting();
            World=new GameObject("Island world").AddComponent<WorldBuilder>();World.transform.SetParent(transform,false);World.Build(Session.State);displayed=Session.State;
            var cameraObject=new GameObject("Main Camera");cameraObject.tag="MainCamera";cameraObject.transform.SetParent(transform,false);
            var camera=cameraObject.AddComponent<Camera>();camera.clearFlags=CameraClearFlags.Skybox;camera.backgroundColor=Palette.Sky;
            camera.allowHDR=false;cameraObject.AddComponent<AudioListener>();cameraObject.AddComponent<UniversalAdditionalCameraData>().renderPostProcessing=false;
            Views=gameObject.AddComponent<ViewModeController>();Views.Initialize(camera,World,Session);
            var audio=gameObject.AddComponent<GameAudio>();
            Hud=new GameObject("Game UI").AddComponent<GameHud>();Hud.transform.SetParent(transform,false);
            Hud.Initialize(Session,World,Views,audio,Resources.Load<PanelSettings>("UI/PanelSettings"));
            Hud.NewRequested=NewGame;Hud.LoadRequested=LoadGame;Hud.SaveRequested=SaveGame;Hud.QuitRequested=Quit;
            Session.Changed+=StateChanged;Session.SelectionChanged+=()=>World.SelectTile(Session.SelectedX,Session.SelectedY);
            if(visualProbe)
            {
                Session.NewGame();Session.Dispatch(new Command(CommandKind.FoundCity,1));
                Session.State.units.Add(new UnitState{id=Session.State.nextId++,kind=UnitKind.Militia,x=2,y=2});
                for(int i=0;i<Session.State.tiles.Length;i++)Session.State.tiles[i].explored=true;
                World.Refresh();Views.Strategy.distance=88;Views.FocusSelection();Hud.ShowMenu(false);Hud.Refresh();
                Session.Notify("Пробная сцена: дом, человек, лес, склон и берег. F — спуститься.");
            }
            else if(startInGame)NewGame();
            if(Argument("--verify-poc")!=null)gameObject.AddComponent<PlayerAcceptance>();
        }
        void SetupLighting()
        {
            RenderSettings.ambientMode=AmbientMode.Trilight;RenderSettings.ambientSkyColor=Palette.Sky*.75f;
            RenderSettings.ambientEquatorColor=Palette.Equator*.6f;RenderSettings.ambientGroundColor=Palette.Shadow;
            RenderSettings.fog=true;RenderSettings.fogMode=FogMode.Linear;RenderSettings.fogColor=Palette.Sky;
            RenderSettings.skybox=Resources.Load<Material>("Rendering/IslandSky");
            var sun=new GameObject("Warm island sun");sun.transform.SetParent(transform,false);sun.transform.rotation=Quaternion.Euler(47,-32,0);
            var light=sun.AddComponent<Light>();light.type=LightType.Directional;light.color=Palette.Sun;light.intensity=1.15f;
            light.shadows=LightShadows.Soft;light.shadowBias=.08f;light.shadowNormalBias=.3f;RenderSettings.sun=light;
            var volume=new GameObject("Island atmosphere").AddComponent<Volume>();volume.transform.SetParent(transform,false);volume.isGlobal=true;
            volume.sharedProfile=Resources.Load<VolumeProfile>("Rendering/IslandVolume");
        }
        void StateChanged(CommandResult result)
        {
            if(displayed!=Session.State){World.Build(Session.State);displayed=Session.State;World.SetWalk(false);}
            else World.Refresh(result);
        }
        public void NewGame()
        {
            Views.ExitWalk();Session.NewGame();Views.Restore(new CameraSnapshot{targetX=(Session.SelectedX+.5f)*24,targetZ=(Session.SelectedY+.5f)*24,
                tileX=Session.SelectedX,tileY=Session.SelectedY});Hud.ShowMenu(false);Hud.Refresh();
        }
        public void SaveGame()
        {
            if(!Session.Started||Session.Busy){Session.Notify("Сохранение доступно после начала партии и завершения команды.");return;}
            if(visualProbe){Session.Notify("Пробная сцена не записывает сохранения.");return;}
            try{Saves.Save(Session.State,Views.Snapshot(),BuildVersion);Session.Notify("Партия сохранена. Можно продолжить после перезапуска.");}
            catch(Exception e){Session.Notify("Не удалось сохранить: "+e.Message);}
        }
        public void LoadGame()
        {
            if(Session.Busy)return;
            try
            {
                var doc=Saves.Load(out var warning);Views.ExitWalk();Session.Load(doc.state,doc.view);Views.Restore(doc.view);
                Hud.ShowMenu(false);Hud.Refresh();Session.Notify(warning??"Партия загружена. Продолжаем историю острова.");
            }
            catch(Exception e){Session.Notify(e.Message);}
        }
        void Update()
        {
            if(UnityEngine.InputSystem.Keyboard.current?.f12Key.wasPressedThisFrame==true)
            {
                string path=System.IO.Path.Combine(Application.persistentDataPath,"Screenshots");System.IO.Directory.CreateDirectory(path);
                ScreenCapture.CaptureScreenshot(System.IO.Path.Combine(path,"Civ3D-"+DateTime.Now.ToString("yyyyMMdd-HHmmss")+".png"));
                Session.Notify("Скриншот сохранён в папке Screenshots.");
            }
        }
        void Quit(){Views.ReleaseMouse();Application.Quit();}
        void OnDestroy(){if(Session!=null)Session.Changed-=StateChanged;}
    }
}
