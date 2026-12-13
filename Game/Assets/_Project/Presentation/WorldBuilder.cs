using System;
using System.Collections.Generic;
using System.Linq;
using Civ3D.Core;
using UnityEngine;
using UnityEngine.Rendering;
using Object=UnityEngine.Object;

namespace Civ3D.Presentation
{
    public sealed class WorldBuilder : MonoBehaviour
    {
        public const float TileSize=24f;
        public const int GroundLayer=8,ObstacleLayer=9;
        public GameState State {get;private set;}
        public readonly Dictionary<int,UnitView> Units=new Dictionary<int,UnitView>();
        public readonly Dictionary<int,Transform> Cities=new Dictionary<int,Transform>();
        readonly Dictionary<int,int> cityStages=new Dictionary<int,int>();
        readonly Dictionary<string,GameObject> models=new Dictionary<string,GameObject>();
        readonly List<UnityEngine.Object> owned=new List<UnityEngine.Object>();
        Transform terrainRoot,decorRoot,objectRoot,fogRoot,walkWalls;
        GameObject[] decorations;
        Material groundMaterial,waterMaterial,lineMaterial,fogMaterial;
        Texture2D explored;
        Mesh fogMesh,gridMesh,wallMesh;
        GameObject gridObject;
        LineRenderer selection,pathLine;
        int selectedX=-1,selectedY=-1;

        public Vector3 Center(int x,int y) => new Vector3((x+.5f)*TileSize,Height((x+.5f)*TileSize,(y+.5f)*TileSize),(y+.5f)*TileSize);
        float BaseHeight(int x,int y)
        {
            var t=State.Tile(x,y);if(t==null||t.terrain==TerrainKind.Ocean)return -3f;
            return t.terrain==TerrainKind.Mountains?22f:t.terrain==TerrainKind.Hills?10f:3.1f;
        }
        public float Height(float x,float z)
        {
            float gx=x/TileSize-.5f,gz=z/TileSize-.5f;int ix=Mathf.FloorToInt(gx),iz=Mathf.FloorToInt(gz);
            float u=Mathf.SmoothStep(0,1,gx-ix),v=Mathf.SmoothStep(0,1,gz-iz);
            float h=Mathf.Lerp(Mathf.Lerp(BaseHeight(ix,iz),BaseHeight(ix+1,iz),u),Mathf.Lerp(BaseHeight(ix,iz+1),BaseHeight(ix+1,iz+1),u),v);
            return h+Mathf.Max(0,Mathf.Min(1,h/3))*0.36f*Mathf.Sin(x*.07f)*Mathf.Cos(z*.09f);
        }
        Color GroundColor(float x,float z)
        {
            int tx=Mathf.Clamp(Mathf.FloorToInt(x/TileSize),0,State.width-1),ty=Mathf.Clamp(Mathf.FloorToInt(z/TileSize),0,State.height-1);
            float h=Height(x,z);Color c=Palette.Terrain(State.Tile(tx,ty).terrain);
            if(h<2.1f)c=Color.Lerp(Palette.Sand,c,Mathf.Clamp01((h-.7f)/1.4f));
            return c*Mathf.Lerp(.91f,1.08f,Mathf.PerlinNoise(x*.065f,z*.065f));
        }
        Transform Root(string name,Transform parent=null)
        {var o=new GameObject(name);o.transform.SetParent(parent==null?transform:parent,false);return o.transform;}
        Material Material(string shader,Color color)
        {
            var s=Shader.Find(shader);if(s==null)throw new InvalidOperationException("Не найден shader "+shader);
            var m=new Material(s);if(m.HasProperty("_BaseColor"))m.SetColor("_BaseColor",color);
            else if(m.HasProperty("_Color"))m.SetColor("_Color",color);owned.Add(m);return m;
        }
        public void Build(GameState state)
        {
            Clear();State=state;
            terrainRoot=Root("Terrain • 8×8 chunks");decorRoot=Root("Environment");objectRoot=Root("Settlements and units");
            fogRoot=Root("Unexplored");walkWalls=Root("Walk visibility boundary");
            groundMaterial=Material("Civ3D/Island",Palette.Grass);waterMaterial=Material("Civ3D/Island",Palette.Water);
            waterMaterial.SetFloat("_Water",1);fogMaterial=Material("Universal Render Pipeline/Unlit",Palette.Fog);
            lineMaterial=Material("Universal Render Pipeline/Unlit",Palette.Accent);
            explored=new Texture2D(state.width,state.height,TextureFormat.RGBA32,false,true){filterMode=FilterMode.Point,wrapMode=TextureWrapMode.Clamp};owned.Add(explored);
            foreach(var m in new[]{groundMaterial,waterMaterial}){m.SetTexture("_Explored",explored);m.SetVector("_WorldSize",new Vector4(state.width*TileSize,state.height*TileSize,0,0));}
            for(int y=0;y<state.height;y+=8)for(int x=0;x<state.width;x+=8)BuildChunk(x,y);
            var water=GameObject.CreatePrimitive(PrimitiveType.Plane);water.name="Sea";water.transform.SetParent(terrainRoot,false);
            water.transform.position=new Vector3(state.width*TileSize/2,.45f,state.height*TileSize/2);
            water.transform.localScale=new Vector3(state.width*TileSize/10,1,state.height*TileSize/10);
            water.GetComponent<Renderer>().sharedMaterial=waterMaterial;Destroy(water.GetComponent<Collider>());
            fogMesh=new Mesh{name="Unknown surface"};owned.Add(fogMesh);MakeMeshObject("Unknown surface",fogMesh,fogMaterial,fogRoot,false);
            gridMesh=new Mesh{name="Known tile grid"};owned.Add(gridMesh);
            var gridMat=Material("Universal Render Pipeline/Unlit",Color.Lerp(Palette.Grass,Palette.Shadow,.55f));
            gridObject=MakeMeshObject("Grid",gridMesh,gridMat,terrainRoot,false);
            wallMesh=new Mesh{name="Opaque unknown boundary"};owned.Add(wallMesh);
            MakeMeshObject("Boundary",wallMesh,Material("Universal Render Pipeline/Unlit",Palette.Sky),walkWalls,false);
            selection=Line("Selected tile",.22f);selection.loop=true;
            pathLine=Line("Route preview",.32f);pathLine.startColor=pathLine.endColor=Palette.Accent;
            decorations=new GameObject[state.tiles.Length];
            for(int i=0;i<state.tiles.Length;i++)BuildDecor(i);
            var importedMeshes=new HashSet<Mesh>(decorRoot.GetComponentsInChildren<MeshFilter>().Select(f=>f.sharedMesh));
            StaticBatchingUtility.Combine(decorRoot.gameObject);
            foreach(var mesh in decorRoot.GetComponentsInChildren<MeshFilter>().Select(f=>f.sharedMesh).Distinct())
                if(mesh!=null&&!importedMeshes.Contains(mesh))owned.Add(mesh);
            Refresh();
        }
        void Clear()
        {
            for(int i=transform.childCount-1;i>=0;i--)DestroyImmediate(transform.GetChild(i).gameObject);
            foreach(var obj in owned)if(obj!=null)Destroy(obj);owned.Clear();Units.Clear();Cities.Clear();cityStages.Clear();
        }
        void OnDestroy(){foreach(var o in owned)if(o!=null)Destroy(o);}
        GameObject MakeMeshObject(string name,Mesh mesh,Material mat,Transform parent,bool ground)
        {
            var o=new GameObject(name);o.transform.SetParent(parent,false);o.AddComponent<MeshFilter>().sharedMesh=mesh;
            var r=o.AddComponent<MeshRenderer>();r.sharedMaterial=mat;r.shadowCastingMode=ground?ShadowCastingMode.On:ShadowCastingMode.Off;
            if(ground){o.layer=GroundLayer;o.AddComponent<MeshCollider>().sharedMesh=mesh;}
            return o;
        }
        void BuildChunk(int tx,int ty)
        {
            int sx=Math.Min(8,State.width-tx)*4,sy=Math.Min(8,State.height-ty)*4;
            var verts=new List<Vector3>();var colors=new List<Color>();var tris=new List<int>();
            for(int y=0;y<sy;y++)for(int x=0;x<sx;x++)
            {
                float wx=tx*TileSize+x*6,wz=ty*TileSize+y*6;
                Vector3 a=new Vector3(wx,Height(wx,wz),wz),b=new Vector3(wx,Height(wx,wz+6),wz+6),
                    c=new Vector3(wx+6,Height(wx+6,wz+6),wz+6),d=new Vector3(wx+6,Height(wx+6,wz),wz);
                foreach(var p in new[]{a,b,c,a,c,d}){tris.Add(verts.Count);verts.Add(p);colors.Add(GroundColor(p.x,p.z).linear);}
            }
            var m=new Mesh{name="Terrain "+tx+","+ty};m.SetVertices(verts);m.SetColors(colors);m.SetTriangles(tris,0);m.RecalculateNormals();m.RecalculateBounds();owned.Add(m);
            MakeMeshObject(m.name,m,groundMaterial,terrainRoot,true);
        }
        LineRenderer Line(string name,float width)
        {
            var o=new GameObject(name);o.transform.SetParent(transform,false);var l=o.AddComponent<LineRenderer>();
            l.sharedMaterial=lineMaterial;l.widthMultiplier=width;l.numCornerVertices=3;l.numCapVertices=3;l.useWorldSpace=true;
            l.shadowCastingMode=ShadowCastingMode.Off;l.positionCount=0;return l;
        }
        public GameObject Model(string key,Transform parent,Vector3 position,Quaternion rotation,float scale=1)
        {
            if(!models.TryGetValue(key,out var prefab)){prefab=Resources.Load<GameObject>("Art/"+key);models[key]=prefab;}
            var o=new GameObject(key.Substring(key.LastIndexOf('/')+1));o.transform.SetParent(parent,false);
            if(prefab!=null)Instantiate(prefab,o.transform,false);
            else
            {
                var fallback=GameObject.CreatePrimitive(key.Contains("tree")?PrimitiveType.Capsule:PrimitiveType.Cube);fallback.transform.SetParent(o.transform,false);
                fallback.transform.localScale=key.Contains("tree")?new Vector3(3,5,3):new Vector3(3,2,3);
                fallback.GetComponent<Renderer>().sharedMaterial=groundMaterial;Destroy(fallback.GetComponent<Collider>());
            }
            // Placement and colliders use Unity's upright axes; the FBX child retains its import correction.
            o.transform.position=position;o.transform.rotation=rotation;o.transform.localScale=Vector3.one*scale;
            return o;
        }
        void BuildDecor(int i)
        {
            var tile=State.tiles[i];if(tile.terrain==TerrainKind.Ocean)return;
            int x=i%State.width,y=i/State.width;
            var root=Root("Cell "+x+","+y,decorRoot);decorations[i]=root.gameObject;
            var random=new System.Random(State.visualSeed+i*7919);
            int count=tile.terrain==TerrainKind.Forest?16:tile.terrain==TerrainKind.Mountains?2:tile.terrain==TerrainKind.Hills?2:((i*7)%11==0?1:0);
            for(int k=0;k<count;k++)
            {
                float px=(x+.16f+(float)random.NextDouble()*.68f)*TileSize,pz=(y+.16f+(float)random.NextDouble()*.68f)*TileSize;
                if(tile.terrain==TerrainKind.Forest)
                {px=(x+.12f+(k%4+(float)random.NextDouble()*.45f)*.22f)*TileSize;pz=(y+.12f+(k/4+(float)random.NextDouble()*.45f)*.22f)*TileSize;}
                string key=tile.terrain==TerrainKind.Forest?new[]{"tree_oak","tree_pine","tree_birch"}[k%3]:tile.terrain==TerrainKind.Mountains?"rock_large":tile.terrain==TerrainKind.Hills?"rock_small":"bush";
                var o=Model("Environment/"+key,root,new Vector3(px,Height(px,pz),pz),Quaternion.Euler(0,random.Next(360),0),.85f+(float)random.NextDouble()*.3f);
                if(tile.terrain==TerrainKind.Forest)Obstacle(o, new Vector3(.65f,3.8f,.65f),new Vector3(0,1.9f,0));
                else if(tile.terrain==TerrainKind.Hills||tile.terrain==TerrainKind.Mountains)Obstacle(o,new Vector3(2f,1.7f,2f),new Vector3(0,.7f,0));
            }
        }
        void Obstacle(GameObject o,Vector3 size,Vector3 center)
        {o.layer=ObstacleLayer;var b=o.AddComponent<BoxCollider>();b.size=size;b.center=center;}
        public void Refresh(CommandResult action=null)
        {
            var data=new Color32[State.tiles.Length];for(int i=0;i<data.Length;i++){byte value=(byte)(State.tiles[i].explored?255:0);data[i]=new Color32(value,value,value,255);}
            explored.SetPixels32(data);explored.Apply(false);
            for(int i=0;i<decorations.Length;i++)if(decorations[i]!=null)decorations[i].SetActive(State.tiles[i].explored&&State.CityAt(i%State.width,i/State.width)==null);
            RefreshFog();
            foreach(int id in Units.Keys.Where(id=>State.Unit(id)==null).ToArray()){Destroy(Units[id].gameObject);Units.Remove(id);}
            foreach(var u in State.units)
            {
                if(!Units.TryGetValue(u.id,out var v))
                {
                    var root=Root("Unit "+u.id,objectRoot);var model=Model("Units/"+(u.kind==UnitKind.Settler?"settlers":"militia"),root,Center(u.x,u.y),Quaternion.identity);
                    root.position=Center(u.x,u.y);model.transform.localPosition=Vector3.zero;v=root.gameObject.AddComponent<UnitView>();v.Initialize(model.transform,this);Units.Add(u.id,v);
                }
                int stack=State.units.Where(a=>a.x==u.x&&a.y==u.y).OrderBy(a=>a.id).ToList().IndexOf(u);
                var p=Center(u.x,u.y)+new Vector3(stack*1.6f,0,State.CityAt(u.x,u.y)!=null?-5f:0);
                p.y=Height(p.x,p.z);v.SetTarget(p,action!=null&&action.Travelled.Count>0);
                v.gameObject.SetActive(State.Tile(u.x,u.y).explored);
            }
            foreach(var c in State.cities)
            {
                int stage=c.size==1?1:c.size<4?2:3;
                if(!Cities.ContainsKey(c.id)||cityStages[c.id]!=stage)BuildCity(c,stage);
            }
            if(selectedX>=0)SelectTile(selectedX,selectedY);
        }
        void BuildCity(CityState c,int stage)
        {
            if(Cities.TryGetValue(c.id,out var old))Destroy(old.gameObject);
            var root=Root(c.name,objectRoot);Cities[c.id]=root;cityStages[c.id]=stage;
            Vector3 center=Center(c.x,c.y);root.position=center;
            Vector2[] positions={new Vector2(-7,6),new Vector2(7,6),new Vector2(-7,-6),new Vector2(7,-6),new Vector2(0,9),new Vector2(-9,0),new Vector2(9,0)};
            int houses=stage==1?3:stage==2?5:7;
            for(int i=0;i<houses;i++)
            {
                Vector3 p=center+new Vector3(positions[i].x,0,positions[i].y);p.y=Height(p.x,p.z);
                var o=Model("Environment/house_"+new[]{"a","b","c"}[i%3],root,p,Quaternion.Euler(0,i%2==0?90:-90,0));
                Obstacle(o,new Vector3(i%3==2?5:4.8f,3.3f,4f),new Vector3(0,1.65f,0));
            }
            var civic=Model("Environment/settlement_center",root,center+new Vector3(0,0,1),Quaternion.identity,.6f);
            Obstacle(civic,new Vector3(5.6f,3.5f,4.4f),new Vector3(0,1.75f,0));
            var store=Model("Environment/warehouse",root,center+new Vector3(1,0,-8),Quaternion.Euler(0,90,0),.55f);
            Obstacle(store,new Vector3(6,3.4f,4.5f),new Vector3(0,1.7f,0));
            var pulse=root.gameObject.AddComponent<SettlementPulse>();pulse.enabled=Application.isPlaying;
        }
        void RefreshFog()
        {
            var vertices=new List<Vector3>();var triangles=new List<int>();var grid=new List<Vector3>();
            var walls=new List<Vector3>();var wallTris=new List<int>();
            for(int y=0;y<State.height;y++)for(int x=0;x<State.width;x++)
            {
                if(!State.Tile(x,y).explored)
                {
                    int b=vertices.Count;float a=x*TileSize,z=y*TileSize;
                    vertices.AddRange(new[]{new Vector3(a,1,z),new Vector3(a,1,z+TileSize),new Vector3(a+TileSize,1,z+TileSize),new Vector3(a+TileSize,1,z)});
                    triangles.AddRange(new[]{b,b+1,b+2,b,b+2,b+3});continue;
                }
                for(int side=0;side<4;side++)
                {
                    int nx=x+(side==1?1:side==3?-1:0),ny=y+(side==0?1:side==2?-1:0);
                    Vector3 a,b;
                    if(side==0){a=new Vector3(x*TileSize,0,(y+1)*TileSize);b=a+Vector3.right*TileSize;}
                    else if(side==1){a=new Vector3((x+1)*TileSize,0,(y+1)*TileSize);b=a-Vector3.forward*TileSize;}
                    else if(side==2){a=new Vector3((x+1)*TileSize,0,y*TileSize);b=a-Vector3.right*TileSize;}
                    else{a=new Vector3(x*TileSize,0,y*TileSize);b=a+Vector3.forward*TileSize;}
                    for(int k=0;k<4;k++){var p=Vector3.Lerp(a,b,k/4f);var q=Vector3.Lerp(a,b,(k+1)/4f);p.y=Height(p.x,p.z)+.09f;q.y=Height(q.x,q.z)+.09f;grid.Add(p);grid.Add(q);}
                    if(!State.Contains(nx,ny)||!State.Tile(nx,ny).explored)
                    {
                        for(int k=0;k<4;k++)
                        {
                            var p=Vector3.Lerp(a,b,k/4f);var q=Vector3.Lerp(a,b,(k+1)/4f);
                            var lowP=p;var lowQ=q;lowP.y=lowQ.y=-5;
                            p.y=Mathf.Max(1,Height(p.x,p.z));q.y=Mathf.Max(1,Height(q.x,q.z));
                            int edge=vertices.Count;vertices.AddRange(new[]{lowP,lowQ,q,p});
                            triangles.AddRange(new[]{edge,edge+1,edge+2,edge,edge+2,edge+3,edge+2,edge+1,edge,edge+3,edge+2,edge});
                        }
                        int w=walls.Count;a.y=-5;b.y=-5;walls.AddRange(new[]{a,b,b+Vector3.up*125,a+Vector3.up*125});
                        wallTris.AddRange(new[]{w,w+1,w+2,w,w+2,w+3,w+2,w+1,w,w+3,w+2,w});
                    }
                }
            }
            fogMesh.Clear();fogMesh.SetVertices(vertices);fogMesh.SetTriangles(triangles,0);fogMesh.RecalculateNormals();
            gridMesh.Clear();gridMesh.SetVertices(grid);gridMesh.SetIndices(Enumerable.Range(0,grid.Count).ToArray(),MeshTopology.Lines,0);
            wallMesh.Clear();wallMesh.SetVertices(walls);wallMesh.SetTriangles(wallTris,0);wallMesh.RecalculateNormals();
        }
        public void SetWalk(bool walk){walkWalls.gameObject.SetActive(walk);gridObject.SetActive(!walk);selection.enabled=!walk;pathLine.enabled=!walk;}
        public void SelectTile(int x,int y)
        {
            selectedX=x;selectedY=y;
            if(!State.Contains(x,y)){selection.positionCount=0;return;}
            var p=new List<Vector3>();
            for(int side=0;side<4;side++)for(int k=0;k<8;k++)
            {
                float u=k/8f;float px=(x+(side==0?u:side==1?1:side==2?1-u:0))*TileSize;
                float pz=(y+(side==0?0:side==1?u:side==2?1:1-u))*TileSize;
                p.Add(new Vector3(px,State.Tile(x,y).explored?Mathf.Max(.65f,Height(px,pz))+.22f:1.15f,pz));
            }
            selection.positionCount=p.Count;selection.SetPositions(p.ToArray());
        }
        public void Preview(UnitState u,List<int> path)
        {
            if(u==null||path==null||path.Count==0){pathLine.positionCount=0;return;}
            var p=new List<Vector3>{Center(u.x,u.y)+Vector3.up*.6f};
            foreach(int i in path){var point=State.tiles[i].explored?Center(i%State.width,i/State.width):new Vector3((i%State.width+.5f)*TileSize,1,(i/State.width+.5f)*TileSize);p.Add(point+Vector3.up*.6f);}
            pathLine.positionCount=p.Count;pathLine.SetPositions(p.ToArray());
        }
        public bool IsWalkable(Vector3 p)
        {
            int x=Mathf.FloorToInt(p.x/TileSize),y=Mathf.FloorToInt(p.z/TileSize);
            var t=State.Tile(x,y);return t!=null&&t.explored&&t.terrain!=TerrainKind.Ocean&&Height(p.x,p.z)>.65f;
        }
    }
    public sealed class UnitView:MonoBehaviour
    {
        Transform model;WorldBuilder world;Vector3 target;float gait;
        readonly List<Transform> limbs=new List<Transform>();readonly List<Quaternion> rotations=new List<Quaternion>();
        public void Initialize(Transform m,WorldBuilder w)
        {
            model=m;world=w;target=transform.position;
            foreach(var child in m.GetComponentsInChildren<Transform>())if(child.name.ToLowerInvariant().Contains("leg")||child.name.ToLowerInvariant().Contains("wheel")){limbs.Add(child);rotations.Add(child.localRotation);}
        }
        public void SetTarget(Vector3 p,bool animate){target=p;if(!animate)transform.position=p;}
        void Update()
        {
            var delta=target-transform.position;bool moving=delta.sqrMagnitude>.015f;
            if(moving){var next=Vector3.MoveTowards(transform.position,target,Time.deltaTime*45);next.y=world.Height(next.x,next.z);transform.position=next;
                var flat=new Vector3(delta.x,0,delta.z);if(flat.sqrMagnitude>.01f)transform.rotation=Quaternion.Slerp(transform.rotation,Quaternion.LookRotation(flat),Time.deltaTime*12);}
            gait=Mathf.Lerp(gait,moving?1:0,Time.deltaTime*10);
            model.localPosition=Vector3.up*(Mathf.Sin(Time.time*14)*.035f*gait+Mathf.Sin(Time.time*2.7f)*.006f);
            for(int i=0;i<limbs.Count;i++)limbs[i].localRotation=rotations[i]*Quaternion.Euler(Mathf.Sin(Time.time*14+i*Mathf.PI)*18*gait,0,0);
        }
    }
    public sealed class SettlementPulse:MonoBehaviour
    {
        float life;
        void Update(){life+=Time.deltaTime;transform.localScale=Vector3.one*Mathf.Lerp(.9f,1,Mathf.SmoothStep(0,1,life*2));if(life>.5f)Destroy(this);}
    }
}
