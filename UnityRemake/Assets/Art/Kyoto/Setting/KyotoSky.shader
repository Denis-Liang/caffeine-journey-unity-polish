Shader "CaffeineJourney/Kyoto Morning Sky"
{
    Properties { _Exposure("Exposure", Range(0.1,2))=1 }
    SubShader
    {
        Tags { "Queue"="Background" "RenderType"="Background" "PreviewType"="Skybox" }
        Cull Off ZWrite Off
        Pass
        {
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            struct Attributes { float4 positionOS:POSITION; };
            struct Varyings { float4 positionCS:SV_POSITION; float3 dir:TEXCOORD0; };
            float _Exposure;
            Varyings vert(Attributes input)
            {
                Varyings o;
                o.positionCS=TransformObjectToHClip(input.positionOS.xyz);
                o.dir=input.positionOS.xyz;
                return o;
            }
            half4 frag(Varyings input):SV_Target
            {
                float3 dir=normalize(input.dir);
                float y=saturate(dir.y);
                float3 horizon=float3(.76,.69,.54);
                float3 zenith=float3(.19,.34,.41);
                float3 sky=lerp(horizon,zenith,pow(y,.55));
                float solar=saturate(dot(dir,normalize(float3(-.64,.51,.49))));
                sky+=pow(solar,75)*float3(.32,.20,.07);
                sky+=smoothstep(.99952,.99993,solar)*float3(1.65,1.30,.63);
                return half4(sky*_Exposure,1);
            }
            ENDHLSL
        }
    }
}
