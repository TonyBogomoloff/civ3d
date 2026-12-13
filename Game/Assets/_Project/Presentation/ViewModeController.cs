using System;
using Civ3D.Core;
using Civ3D.Game;
using UnityEngine;
using UnityEngine.InputSystem;

namespace Civ3D.Presentation
{
    public sealed class ViewModeController:MonoBehaviour
    {
        public Camera View {get;private set;}
        public GameSession Session {get;private set;}
        public CameraSnapshot Strategy {get;private set;}=new CameraSnapshot();
        public Func<bool> PointerBlocked;
        public Action ToggleMenu,SaveRequested;
        public bool MouseCaptured => Cursor.lockState==CursorLockMode.Locked;
        public Vector3 ObserverPosition=>walker==null?Vector3.zero:walker.transform.position;
        WorldBuilder world;CharacterController walker;float walkYaw,walkPitch,gravity;Vector3 lastSafe;
        bool focused=true;int hoverX=-1,hoverY=-1;

        public void Initialize(Camera camera,WorldBuilder map,GameSession session)
        {
            View=camera;world=map;Session=session;
            var o=new GameObject("Observer • no game state");o.transform.SetParent(transform,false);
            walker=o.AddComponent<CharacterController>();walker.height=1.8f;walker.radius=.35f;walker.center=new Vector3(0,.9f,0);
            walker.stepOffset=.3f;walker.slopeLimit=42;walker.skinWidth=.04f;walker.enabled=false;
            Strategy.targetX=(session.SelectedX+.5f)*WorldBuilder.TileSize;Strategy.targetZ=(session.SelectedY+.5f)*WorldBuilder.TileSize;
            ApplyStrategy();world.SetWalk(false);
        }
        public CameraSnapshot Snapshot()
        {
            return new CameraSnapshot{targetX=Strategy.targetX,targetZ=Strategy.targetZ,distance=Strategy.distance,yaw=Strategy.yaw,pitch=Strategy.pitch,
                unitId=Session.SelectedUnit,cityId=Session.SelectedCity,tileX=Session.SelectedX,tileY=Session.SelectedY};
        }
        public void Restore(CameraSnapshot view){ExitWalk();Strategy=view;ApplyStrategy();}
        public void FocusSelection()
        {
            if(Session.Walking)return;Strategy.targetX=(Session.SelectedX+.5f)*24;Strategy.targetZ=(Session.SelectedY+.5f)*24;ApplyStrategy();
        }
        public bool EnterWalk()
        {
            if(!Session.Started||Session.Busy||Session.Walking)return false;
            if(!world.State.Tile(Session.SelectedX,Session.SelectedY).explored){Session.Notify("Сначала открой эту клетку юнитом.");return false;}
            if(!TrySafeSpawn(Session.SelectedX,Session.SelectedY,out var position)){Session.Notify("Рядом нет безопасной открытой суши для прогулки.");return false;}
            walker.enabled=false;walker.transform.position=position;walker.enabled=true;lastSafe=position;walkYaw=Strategy.yaw;walkPitch=3;gravity=0;
            Session.Walking=true;Session.MenuOpen=false;world.SetWalk(true);CaptureMouse();ApplyWalk();
            Session.Notify("Прогулка: WASD, мышь, Shift. F — вернуться к карте.");return true;
        }
        public void ExitWalk()
        {
            if(Session==null)return;Session.Walking=false;if(walker!=null)walker.enabled=false;
            ReleaseMouse();world.SetWalk(false);ApplyStrategy();
        }
        public bool TrySafeSpawn(int x,int y,out Vector3 position)
        {
            Vector2[] offsets={new Vector2(0,-2.7f),new Vector2(0,2.7f),new Vector2(3,0),new Vector2(-3,0),new Vector2(0,-6),new Vector2(0,6),new Vector2(7,7),new Vector2(-7,-7)};
            for(int radius=0;radius<=2;radius++)for(int dy=-radius;dy<=radius;dy++)for(int dx=-radius;dx<=radius;dx++)
            {
                if(Mathf.Max(Mathf.Abs(dx),Mathf.Abs(dy))!=radius||!world.State.Contains(x+dx,y+dy))continue;
                foreach(var offset in offsets)
                {
                    var c=world.Center(x+dx,y+dy)+new Vector3(offset.x,0,offset.y);
                    if(!world.IsWalkable(c)||!world.IsWalkable(c+Vector3.right*.45f)||!world.IsWalkable(c-Vector3.right*.45f))continue;
                    if(!Physics.Raycast(new Vector3(c.x,150,c.z),Vector3.down,out var hit,180,1<<WorldBuilder.GroundLayer))continue;
                    if(Vector3.Angle(hit.normal,Vector3.up)>40)continue;
                    c=hit.point+Vector3.up*.08f;
                    if(Physics.CheckCapsule(c+Vector3.up*.4f,c+Vector3.up*1.5f,.4f,1<<WorldBuilder.ObstacleLayer))continue;
                    position=c;return true;
                }
            }
            position=Vector3.zero;return false;
        }
        public void ReleaseMouse(){Cursor.lockState=CursorLockMode.None;Cursor.visible=true;}
        public void CaptureMouse(){if(focused&&Session.Walking&&!Session.MenuOpen){Cursor.lockState=CursorLockMode.Locked;Cursor.visible=false;}}
        void OnApplicationFocus(bool value){focused=value;if(!value)ReleaseMouse();}
        void OnDisable(){ReleaseMouse();}
        void ApplyStrategy()
        {
            if(View==null||world==null)return;
            var target=new Vector3(Strategy.targetX,world.Height(Strategy.targetX,Strategy.targetZ),Strategy.targetZ);
            View.transform.rotation=Quaternion.Euler(Strategy.pitch,Strategy.yaw,0);
            View.transform.position=target-View.transform.forward*Strategy.distance;View.fieldOfView=48;View.nearClipPlane=.2f;View.farClipPlane=1200;
            RenderSettings.fogStartDistance=400;RenderSettings.fogEndDistance=950;
        }
        void ApplyWalk()
        {
            View.transform.position=walker.transform.position+Vector3.up*1.7f;View.transform.rotation=Quaternion.Euler(walkPitch,walkYaw,0);
            View.fieldOfView=68;View.nearClipPlane=.08f;View.farClipPlane=600;RenderSettings.fogStartDistance=85;RenderSettings.fogEndDistance=210;
        }
        void Update()
        {
            if(Session==null||Keyboard.current==null||Mouse.current==null)return;
            var k=Keyboard.current;var m=Mouse.current;
            if(k.escapeKey.wasPressedThisFrame){ReleaseMouse();ToggleMenu?.Invoke();}
            if(k.f5Key.wasPressedThisFrame)SaveRequested?.Invoke();
            if(k.fKey.wasPressedThisFrame&&Session.Started){if(Session.Walking)ExitWalk();else if(!Session.MenuOpen)EnterWalk();}
            if(!Session.Started||Session.MenuOpen||!focused)return;
            if(Session.Walking){UpdateWalk(k,m);return;}
            if(k.enterKey.wasPressedThisFrame)Session.Dispatch(new Command(CommandKind.EndTurn,expectedTurn:Session.State.turn));
            if(k.bKey.wasPressedThisFrame)Session.Dispatch(new Command(CommandKind.FoundCity,Session.SelectedUnit));
            if(k.tabKey.wasPressedThisFrame){Session.NextUnit();FocusSelection();}
            bool blocked=PointerBlocked!=null&&PointerBlocked();
            float horizontal=(k.dKey.isPressed?1:0)-(k.aKey.isPressed?1:0),vertical=(k.wKey.isPressed?1:0)-(k.sKey.isPressed?1:0);
            var right=Quaternion.Euler(0,Strategy.yaw,0)*Vector3.right;var forward=Quaternion.Euler(0,Strategy.yaw,0)*Vector3.forward;
            var motion=(right*horizontal+forward*vertical)*Time.deltaTime*Strategy.distance*.55f;
            Strategy.targetX=Mathf.Clamp(Strategy.targetX+motion.x,0,world.State.width*24);Strategy.targetZ=Mathf.Clamp(Strategy.targetZ+motion.z,0,world.State.height*24);
            if(!blocked)
            {
                Strategy.distance=Mathf.Clamp(Strategy.distance-m.scroll.ReadValue().y*.13f,45,540);
                if(m.middleButton.isPressed){var delta=m.delta.ReadValue();Strategy.yaw+=delta.x*.22f;Strategy.pitch=Mathf.Clamp(Strategy.pitch-delta.y*.14f,28,78);}
            }
            ApplyStrategy();
            if(blocked){world.Preview(null,null);return;}
            var ray=View.ScreenPointToRay(m.position.ReadValue());Vector3 point;
            if(Physics.Raycast(ray,out var hit,1600,1<<WorldBuilder.GroundLayer))point=hit.point;
            else{var plane=new Plane(Vector3.up,Vector3.zero);if(!plane.Raycast(ray,out float dist))return;point=ray.GetPoint(dist);}
            int x=Mathf.FloorToInt(point.x/24),y=Mathf.FloorToInt(point.z/24);
            if(!Session.State.Contains(x,y))return;
            if(m.leftButton.wasPressedThisFrame){Session.Select(x,y);world.SelectTile(x,y);}
            var unit=Session.State.Unit(Session.SelectedUnit);
            if(x!=hoverX||y!=hoverY||m.leftButton.wasPressedThisFrame){hoverX=x;hoverY=y;world.Preview(unit,Simulation.FindPath(Session.State,unit,x,y));}
            if(m.rightButton.wasPressedThisFrame&&unit!=null){Session.Dispatch(new Command(CommandKind.Move,unit.id,x,y));hoverX=-1;}
        }
        void UpdateWalk(Keyboard k,Mouse m)
        {
            if(!MouseCaptured){if(m.leftButton.wasPressedThisFrame&&(PointerBlocked==null||!PointerBlocked()))CaptureMouse();else return;}
            var delta=m.delta.ReadValue();walkYaw+=delta.x*.11f;walkPitch=Mathf.Clamp(walkPitch-delta.y*.11f,-82,82);
            float x=(k.dKey.isPressed?1:0)-(k.aKey.isPressed?1:0),z=(k.wKey.isPressed?1:0)-(k.sKey.isPressed?1:0);
            var horizontal=Quaternion.Euler(0,walkYaw,0)*new Vector3(x,0,z).normalized*(k.leftShiftKey.isPressed?7:4);
            var candidate=walker.transform.position+horizontal*Time.deltaTime;
            if(!world.IsWalkable(candidate)||!world.IsWalkable(candidate+Vector3.right*.4f)||!world.IsWalkable(candidate-Vector3.right*.4f)
                ||!world.IsWalkable(candidate+Vector3.forward*.4f)||!world.IsWalkable(candidate-Vector3.forward*.4f))horizontal=Vector3.zero;
            gravity=walker.isGrounded?-2:Mathf.Max(-30,gravity-20*Time.deltaTime);
            walker.Move((horizontal+Vector3.up*gravity)*Time.deltaTime);
            if(walker.isGrounded&&world.IsWalkable(walker.transform.position))lastSafe=walker.transform.position;
            if(!world.IsWalkable(walker.transform.position)||walker.transform.position.y<world.Height(walker.transform.position.x,walker.transform.position.z)-3)
            {walker.enabled=false;walker.transform.position=lastSafe;walker.enabled=true;gravity=0;}
            ApplyWalk();
        }
    }
}
