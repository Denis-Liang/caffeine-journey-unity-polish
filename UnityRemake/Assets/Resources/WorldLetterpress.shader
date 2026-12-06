Shader "CaffeineJourney/World letterpress"
{
    Properties { _MainTex ("Glyph atlas", 2D) = "white" {} }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "Queue"="Transparent" "RenderType"="Transparent" }
        Pass
        {
            Blend SrcAlpha OneMinusSrcAlpha
            Cull Off
            ZWrite Off
            ZTest LEqual
            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            TEXTURE2D(_MainTex);
            SAMPLER(sampler_MainTex);
            struct Input { float4 vertex : POSITION; float4 color : COLOR; float2 uv : TEXCOORD0; };
            struct Interpolator { float4 pos : SV_POSITION; float2 uv : TEXCOORD0; half4 color : COLOR; float side : TEXCOORD1; };
            Interpolator Vert(Input i)
            {
                Interpolator o;
                float3 world=TransformObjectToWorld(i.vertex.xyz);
                o.pos=TransformWorldToHClip(world);
                o.side=dot(GetWorldSpaceViewDir(world),TransformObjectToWorldDir(float3(0,0,-1)));
                o.uv=i.uv;
                o.color=i.color;
                return o;
            }
            half4 Frag(Interpolator i) : SV_Target
            {
                clip(i.side);
                half a=SAMPLE_TEXTURE2D(_MainTex,sampler_MainTex,i.uv).a;
                return half4(i.color.rgb,a*i.color.a);
            }
            ENDHLSL
        }
    }
}
