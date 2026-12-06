Shader "CaffeineJourney/Transmitted sencha"
{
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "Queue"="Transparent" "RenderType"="Transparent" }
        Pass
        {
            Blend SrcAlpha OneMinusSrcAlpha
            ZWrite Off
            Cull Off
            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            struct Attributes { float4 positionOS : POSITION; float2 uv : TEXCOORD0; };
            struct Varyings { float4 positionCS : SV_POSITION; float2 uv : TEXCOORD0; };
            Varyings Vert(Attributes v)
            {
                Varyings o;
                o.positionCS=TransformObjectToHClip(v.positionOS.xyz);
                o.uv=v.uv;
                return o;
            }
            half4 Frag(Varyings i) : SV_Target
            {
                half depth=saturate(1.0-abs(i.uv.y*2.0-1.0));
                half glint=exp2(-60.0*abs(i.uv.y-0.22));
                half3 color=lerp(half3(.74,.66,.38),half3(.25,.16,.045),depth);
                color+=half3(.43,.44,.29)*glint;
                return half4(color,.29+.47*depth+.13*glint);
            }
            ENDHLSL
        }
    }
}
