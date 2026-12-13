Shader "Civ3D/Island"
{
    Properties { _BaseColor("Color", Color) = (1,1,1,1) _Explored("Explored",2D)="white"{} _Water("Water",Float)=0 _WorldSize("World size",Vector)=(576,576,0,0) }
    SubShader
    {
        Tags { "RenderType"="Opaque" "RenderPipeline"="UniversalPipeline" "Queue"="Geometry" }
        Pass
        {
            Name "Forward" Tags { "LightMode"="UniversalForward" }
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE
            #pragma multi_compile_fragment _ _SHADOWS_SOFT
            #pragma multi_compile_fog
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
            TEXTURE2D(_Explored); SAMPLER(sampler_Explored);
            CBUFFER_START(UnityPerMaterial)
                float4 _BaseColor; float4 _WorldSize; float _Water;
            CBUFFER_END
            struct A { float4 positionOS:POSITION; float3 normalOS:NORMAL; float4 color:COLOR; };
            struct V { float4 positionCS:SV_POSITION; float3 world:TEXCOORD0; half3 normal:TEXCOORD1; half4 color:COLOR; half fog:TEXCOORD2; };
            V vert(A v) { V o; o.world=TransformObjectToWorld(v.positionOS.xyz);o.positionCS=TransformWorldToHClip(o.world);o.normal=TransformObjectToWorldNormal(v.normalOS);o.color=v.color;o.fog=ComputeFogFactor(o.positionCS.z);return o; }
            half4 frag(V i):SV_Target
            {
                float2 uv=i.world.xz/_WorldSize.xy;
                clip(SAMPLE_TEXTURE2D(_Explored,sampler_Explored,uv).r-.5);
                Light light=GetMainLight(TransformWorldToShadowCoord(i.world));
                half diffuse=saturate(dot(normalize(i.normal),light.direction));
                half3 baseColor=i.color.rgb;
                if(_Water>.5) { float wave=sin(i.world.x*.24+_Time.y*.7)*sin(i.world.z*.19+_Time.y*.4);baseColor=_BaseColor.rgb*(1+wave*.065);diffuse=.7; }
                half3 lit=baseColor*(.52+diffuse*.5*lerp(.5,1,light.shadowAttenuation))*light.color;
                return half4(MixFog(lit,i.fog),1);
            }
            ENDHLSL
        }
    }
}
