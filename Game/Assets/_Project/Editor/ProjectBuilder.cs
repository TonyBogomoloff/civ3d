using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using Civ3D.Core;
using Civ3D.Game;
using UnityEditor;
using UnityEditor.Build.Reporting;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using UnityEngine.SceneManagement;
using UnityEngine.UIElements;

namespace Civ3D.Editor
{
    public static class ProjectBuilder
    {
        const string Root="Assets/_Project/";
        public static void Configure()
        {
            EditorSettings.serializationMode=SerializationMode.ForceText;
            PlayerSettings.companyName="Civ3D";PlayerSettings.productName="Попутанные берега";PlayerSettings.bundleVersion="0.1.0";
            PlayerSettings.defaultScreenWidth=1920;PlayerSettings.defaultScreenHeight=1080;PlayerSettings.fullScreenMode=FullScreenMode.Windowed;
            PlayerSettings.resizableWindow=true;PlayerSettings.runInBackground=true;PlayerSettings.colorSpace=ColorSpace.Linear;
            PlayerSettings.enableFrameTimingStats=true;
            PlayerSettings.SetScriptingBackend(UnityEditor.Build.NamedBuildTarget.Standalone,ScriptingImplementation.Mono2x);
            PlayerSettings.SetApiCompatibilityLevel(UnityEditor.Build.NamedBuildTarget.Standalone,ApiCompatibilityLevel.NET_Standard);
            PlayerSettings.SetGraphicsAPIs(BuildTarget.StandaloneLinux64,new[]{GraphicsDeviceType.OpenGLCore});
            var player=new SerializedObject(AssetDatabase.LoadAllAssetsAtPath("ProjectSettings/ProjectSettings.asset")[0]);
            var input=player.FindProperty("activeInputHandler");if(input!=null)input.intValue=1;player.ApplyModifiedPropertiesWithoutUndo();
            var tagSettings=new SerializedObject(AssetDatabase.LoadAllAssetsAtPath("ProjectSettings/TagManager.asset")[0]);
            var layers=tagSettings.FindProperty("layers");layers.GetArrayElementAtIndex(8).stringValue="Ground";layers.GetArrayElementAtIndex(9).stringValue="Obstacles";tagSettings.ApplyModifiedPropertiesWithoutUndo();
            foreach(string guid in AssetDatabase.FindAssets("t:UniversalRenderPipelineAsset",new[]{"Assets"}))
            {
                var urp=AssetDatabase.LoadAssetAtPath<UniversalRenderPipelineAsset>(AssetDatabase.GUIDToAssetPath(guid));
                urp.supportsHDR=false;urp.msaaSampleCount=2;urp.renderScale=1;urp.shadowDistance=110;urp.mainLightShadowmapResolution=1024;
                urp.supportsCameraDepthTexture=false;urp.supportsCameraOpaqueTexture=false;
                var settings=new SerializedObject(urp);
                settings.FindProperty("m_MainLightShadowsSupported").boolValue=true;
                settings.FindProperty("m_SoftShadowsSupported").boolValue=true;
                settings.ApplyModifiedPropertiesWithoutUndo();EditorUtility.SetDirty(urp);
            }
            ConfigureRenderers();
            MakeUi();MakeAtmosphere();ImportArt();
            Directory.CreateDirectory(Root+"Scenes");
            MakeScene("Bootstrap",false,false);MakeScene("Island",false,true);MakeScene("VisualProbe",true,true);
            EditorBuildSettings.scenes=new[]{new EditorBuildSettingsScene(Root+"Scenes/Bootstrap.unity",true),new EditorBuildSettingsScene(Root+"Scenes/Island.unity",true)};
            AssetDatabase.SaveAssets();EditorSceneManager.OpenScene(Root+"Scenes/Bootstrap.unity");
            Debug.Log("Civ3D project configured: URP, input, 3 scenes, catalog, Linux.");
        }
        static void ConfigureRenderers()
        {
            foreach(string guid in AssetDatabase.FindAssets("t:UniversalRendererData",new[]{"Assets"}))
            {
                var renderer=AssetDatabase.LoadAssetAtPath<UniversalRendererData>(AssetDatabase.GUIDToAssetPath(guid));
                renderer.renderingMode=RenderingMode.Forward;renderer.depthPrimingMode=DepthPrimingMode.Disabled;
                // URP still calls Create on disabled features, whose resources may have been stripped.
                foreach(var feature in renderer.rendererFeatures.Where(f=>f!=null&&f.GetType().Name=="ScreenSpaceAmbientOcclusion").ToArray())
                {renderer.rendererFeatures.Remove(feature);UnityEngine.Object.DestroyImmediate(feature,true);}
                EditorUtility.SetDirty(renderer);
            }
        }
        static void MakeScene(string name,bool probe,bool start)
        {
            var scene=EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);
            var boot=new GameObject("Civ3D • "+name).AddComponent<GameBootstrap>();boot.visualProbe=probe;boot.startInGame=start;
            EditorSceneManager.SaveScene(scene,Root+"Scenes/"+name+".unity");
        }
        static void MakeUi()
        {
            string path=Root+"Resources/UI/PanelSettings.asset";
            var panel=AssetDatabase.LoadAssetAtPath<PanelSettings>(path);
            if(panel==null){panel=ScriptableObject.CreateInstance<PanelSettings>();AssetDatabase.CreateAsset(panel,path);}
            panel.scaleMode=PanelScaleMode.ScaleWithScreenSize;panel.referenceResolution=new Vector2Int(1920,1080);
            panel.screenMatchMode=PanelScreenMatchMode.MatchWidthOrHeight;panel.match=.5f;panel.sortingOrder=10;
            string theme=Root+"Resources/UI/GameTheme.tss";
            if(!File.Exists(theme))File.WriteAllText(theme,"@import url(\"unity-theme://default\");\n");
            AssetDatabase.ImportAsset(theme,ImportAssetOptions.ForceSynchronousImport);
            panel.themeStyleSheet=AssetDatabase.LoadAssetAtPath<ThemeStyleSheet>(theme);
            EditorUtility.SetDirty(panel);
        }
        static void MakeAtmosphere()
        {
            Directory.CreateDirectory(Root+"Resources/Rendering");AssetDatabase.Refresh();
            string path=Root+"Resources/Rendering/IslandVolume.asset";
            var profile=AssetDatabase.LoadAssetAtPath<VolumeProfile>(path);
            if(profile==null){profile=ScriptableObject.CreateInstance<VolumeProfile>();AssetDatabase.CreateAsset(profile,path);}
            Add<Tonemapping>(profile).mode.Override(TonemappingMode.Neutral);
            var color=Add<ColorAdjustments>(profile);color.contrast.Override(6);color.saturation.Override(2);
            Add<Vignette>(profile).intensity.Override(.13f);var bloom=Add<Bloom>(profile);bloom.intensity.Override(0);
            EditorUtility.SetDirty(profile);
            var sky=CreateMaterial("IslandSky","Skybox/Procedural",Presentation.Palette.Sky,Root+"Resources/Rendering/");
            sky.SetColor("_SkyTint",Presentation.Palette.Sky);sky.SetColor("_GroundColor",Presentation.Palette.Shadow);sky.SetFloat("_AtmosphereThickness",.7f);sky.SetFloat("_Exposure",1.1f);EditorUtility.SetDirty(sky);
            CreateMaterial("TerrainShaderReference","Civ3D/Island",Presentation.Palette.Grass,Root+"Resources/Rendering/");
            CreateMaterial("UnlitReference","Universal Render Pipeline/Unlit",Presentation.Palette.Accent,Root+"Resources/Rendering/");
        }
        static T Add<T>(VolumeProfile profile) where T:VolumeComponent
        {
            if(profile.TryGet<T>(out var value))return value;value=profile.Add<T>(true);AssetDatabase.AddObjectToAsset(value,profile);return value;
        }
        static Material CreateMaterial(string name,string shader,Color color,string folder)
        {
            string path=folder+name+".mat";var mat=AssetDatabase.LoadAssetAtPath<Material>(path);
            var s=Shader.Find(shader);if(s==null)throw new Exception("Missing shader: "+shader);
            if(mat==null){mat=new Material(s){name=name};AssetDatabase.CreateAsset(mat,path);}mat.shader=s;
            if(mat.HasProperty("_BaseColor"))mat.SetColor("_BaseColor",color);
            else if(mat.HasProperty("_Color"))mat.SetColor("_Color",color);
            if(mat.HasProperty("_Smoothness"))mat.SetFloat("_Smoothness",.08f);EditorUtility.SetDirty(mat);return mat;
        }
        public static void ImportArt()
        {
            string folder=Root+"Resources/Rendering/Materials/";Directory.CreateDirectory(folder);AssetDatabase.Refresh();
            var hex=new Dictionary<string,string>{{"forest","248000"},{"forest_light","189018"},{"forest_dark","205800"},{"land","709030"},
                {"grass","6CA444"},{"hill","587020"},{"hill_light","84B854"},{"rock","88888C"},{"rock_dark","4C4C4C"},{"rock_light","A4A4A4"},
                {"crest","E8E8E8"},{"bark","8C5828"},{"wood","A87840"},{"wall","D0C49C"},{"wall_light","ECE8A8"},{"roof","8C5828"},
                {"roof_dark","704020"},{"door","382C20"},{"ocean","5448A0"},{"water_light","5860C0"},{"sand","D0D888"}};
            foreach(string path in Directory.GetFiles(Root+"Resources/Art","*.fbx",SearchOption.AllDirectories))
            {
                var importer=(ModelImporter)AssetImporter.GetAtPath(path);importer.globalScale=1;importer.useFileScale=true;
                importer.bakeAxisConversion=true;importer.importAnimation=false;importer.isReadable=path.Contains("/Environment/");
                importer.materialImportMode=ModelImporterMaterialImportMode.ImportStandard;
                importer.SaveAndReimport();
                var materials=AssetDatabase.LoadAllAssetsAtPath(path).OfType<Material>().ToArray();
                foreach(var src in materials)
                {
                    Color color=Color.white;string key=src.name.StartsWith("Env_")?src.name.Substring(4):src.name;
                    if(hex.TryGetValue(key,out var value))ColorUtility.TryParseHtmlString("#"+value,out color);
                    else if(src.name.Contains("TeamColor"))ColorUtility.TryParseHtmlString("#304AAB",out color);
                    var mat=CreateMaterial(src.name,"Universal Render Pipeline/Lit",color,folder);
                    if(src.name.Contains("Civ1UnitPalette"))mat.SetTexture("_BaseMap",AssetDatabase.LoadAssetAtPath<Texture2D>(Root+"Resources/Art/Units/Textures/Civ1UnitPalette.png"));
                    importer.AddRemap(new AssetImporter.SourceAssetIdentifier(typeof(Material),src.name),mat);
                }
                importer.SaveAndReimport();
            }
            var atlas=(TextureImporter)AssetImporter.GetAtPath(Root+"Resources/Art/Units/Textures/Civ1UnitPalette.png");
            if(atlas!=null){atlas.filterMode=FilterMode.Point;atlas.wrapMode=TextureWrapMode.Clamp;atlas.mipmapEnabled=false;atlas.sRGBTexture=true;atlas.textureCompression=TextureImporterCompression.Uncompressed;atlas.SaveAndReimport();}
            AssetDatabase.SaveAssets();
        }
        public static void ValidateCatalog()
        {
            string[] names={"Units/settlers","Units/militia","Environment/tree_oak","Environment/tree_pine","Environment/tree_birch",
                "Environment/rock_large","Environment/rock_small","Environment/bush","Environment/house_a","Environment/house_b","Environment/house_c",
                "Environment/settlement_center","Environment/warehouse"};
            foreach(string name in names)
            {
                var prefab=Resources.Load<GameObject>("Art/"+name);if(prefab==null)throw new Exception("Missing model "+name);
                foreach(var r in prefab.GetComponentsInChildren<Renderer>())foreach(var m in r.sharedMaterials)
                    if(m==null||m.shader==null||!m.shader.name.StartsWith("Universal Render Pipeline/"))throw new Exception("Invalid material "+name);
            }
            var scenario=JsonUtility.FromJson<ScenarioData>(Resources.Load<TextAsset>("Data/Island").text);
            var error=Simulation.Validate(scenario.Create());if(error!=null)throw new Exception(error);
            Debug.Log("Catalog validation passed.");
        }
        public static void AuditCatalog()
        {
            foreach(string name in new[]{"Environment/tree_oak","Environment/house_a","Units/militia","Units/settlers"})
            {
                var prefab=Resources.Load<GameObject>("Art/"+name);var instance=UnityEngine.Object.Instantiate(prefab);
                var renderers=instance.GetComponentsInChildren<Renderer>();var bounds=renderers[0].bounds;
                foreach(var renderer in renderers)bounds.Encapsulate(renderer.bounds);
                Debug.Log("ASSET_AUDIT "+name+" rootEuler="+prefab.transform.localEulerAngles+" rootScale="+prefab.transform.localScale+" importedBounds="+bounds.size);
                instance.transform.rotation=Quaternion.identity;bounds=renderers[0].bounds;
                foreach(var renderer in renderers)bounds.Encapsulate(renderer.bounds);
                Debug.Log("ASSET_AUDIT "+name+" forcedIdentityBounds="+bounds.size);UnityEngine.Object.DestroyImmediate(instance);
            }
        }
        public static void BuildLinux(){Build(false);}
        public static void BuildProbe(){Build(true);}
        public static void BuildEmpty()
        {
            var scene=EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);
            var camera=new GameObject("M0 Camera").AddComponent<Camera>();camera.clearFlags=CameraClearFlags.SolidColor;
            camera.backgroundColor=new Color(.025f,.04f,.065f);camera.gameObject.AddComponent<EmptyPlayerSmoke>();
            string path=Root+"Scenes/EmptySmoke.unity";EditorSceneManager.SaveScene(scene,path);
            string directory=Path.GetFullPath(Path.Combine(Application.dataPath,"../../Builds/Linux-m0"));Directory.CreateDirectory(directory);
            var report=BuildPipeline.BuildPlayer(new BuildPlayerOptions{scenes=new[]{path},locationPathName=Path.Combine(directory,"Civ3D.x86_64"),
                target=BuildTarget.StandaloneLinux64,options=BuildOptions.None});
            if(report.summary.result!=BuildResult.Succeeded)throw new Exception("Empty Linux build failed: "+report.summary.result);
        }
        static void Build(bool probe)
        {
            PlayerSettings.productName="Попутанные берега";
            ConfigureRenderers();ValidateCatalog();AssetDatabase.SaveAssets();
            string repository=Path.GetFullPath(Path.Combine(Application.dataPath,"../.."));
            string directory=Path.Combine(repository,"Builds",probe?"Linux-m1":"Linux");Directory.CreateDirectory(directory);
            var options=new BuildPlayerOptions{scenes=probe?new[]{Root+"Scenes/VisualProbe.unity"}:new[]{Root+"Scenes/Bootstrap.unity",Root+"Scenes/Island.unity"},
                locationPathName=Path.Combine(directory,"Civ3D.x86_64"),target=BuildTarget.StandaloneLinux64,options=BuildOptions.None};
            var report=BuildPipeline.BuildPlayer(options);
            if(report.summary.result!=BuildResult.Succeeded)throw new Exception("Linux build failed: "+report.summary.result);
            File.WriteAllText(Path.Combine(directory,"VERSION.txt"),Resources.Load<TextAsset>("Data/BuildVersion").text);
            Debug.Log("Linux build succeeded: "+report.summary.totalSize+" bytes; "+options.locationPathName);
        }
    }
}
