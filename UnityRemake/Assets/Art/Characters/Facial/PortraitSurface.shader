Shader "Caffeine Journey/Portrait Surface"
{
    Properties
    {
        [MainTexture] _BaseMap("Surface", 2D) = "white" {}
        [MainColor] _BaseColor("Tint", Color) = (1,1,1,1)
        [Normal] _BumpMap("Surface normals", 2D) = "bump" {}
        _BumpScale("Normal strength", Range(0,1)) = .22
        _MetallicGlossMap("Material finish", 2D) = "white" {}
        _Smoothness("Smoothness", Range(0,1)) = .42
        _Metallic("Metallic", Range(0,1)) = 0
        [HideInInspector] _Cull("Culling", Float) = 2
        [HideInInspector] _Surface("Opaque", Float) = 0
        [HideInInspector] _OcclusionStrength("Occlusion", Float) = 1
        [HideInInspector] _SpecColor("Specular", Color) = (.2,.2,.2,1)
        [HideInInspector] _EmissionColor("Emission", Color) = (0,0,0,0)
        [HideInInspector] _Cutoff("Cutout", Range(0,1)) = .5
        [HideInInspector] _ZWrite("Depth", Float) = 1
    }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Opaque" "Queue"="Geometry" }
        Pass
        {
            Name "PortraitForward"
            Tags { "LightMode"="UniversalForwardOnly" }
            ZWrite On
            Cull Back
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex LitPassVertex
            #pragma fragment LitPassFragment
            #pragma shader_feature_local _NORMALMAP
            #pragma shader_feature_local_fragment _METALLICSPECGLOSSMAP
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE _MAIN_LIGHT_SHADOWS_SCREEN
            #pragma multi_compile _ _ADDITIONAL_LIGHTS_VERTEX _ADDITIONAL_LIGHTS
            #pragma multi_compile_fragment _ _ADDITIONAL_LIGHT_SHADOWS
            #pragma multi_compile_fragment _ _SHADOWS_SOFT _SHADOWS_SOFT_LOW _SHADOWS_SOFT_MEDIUM _SHADOWS_SOFT_HIGH
            #pragma multi_compile_fragment _ _SCREEN_SPACE_OCCLUSION
            #pragma multi_compile _ _CLUSTER_LIGHT_LOOP
            #pragma multi_compile_instancing
            #include_with_pragmas "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Fog.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/Shaders/LitInput.hlsl"

            // The room's 30 cm AO radius is designed for furnishings. Applied to a 0.1 mm
            // lip seam it paints both vermilion borders black. Keep the actual lights and
            // directional shadow, but limit ambient darkening of these small, moist surfaces.
            #define CreateAmbientOcclusionFactor EnvironmentOcclusionAtPortrait
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/AmbientOcclusion.hlsl"
            #undef CreateAmbientOcclusionFactor
            AmbientOcclusionFactor CreateAmbientOcclusionFactor(InputData shadingInput, SurfaceData surface)
            {
                AmbientOcclusionFactor ambient = EnvironmentOcclusionAtPortrait(shadingInput,surface);
                ambient.indirectAmbientOcclusion = lerp(1.0h,ambient.indirectAmbientOcclusion,0.11h);
                ambient.directAmbientOcclusion = lerp(1.0h,ambient.directAmbientOcclusion,0.17h);
                return ambient;
            }
            AmbientOcclusionFactor CreateAmbientOcclusionFactor(float2 uv,half surfaceOcclusion)
            {
                AmbientOcclusionFactor ambient = EnvironmentOcclusionAtPortrait(uv,surfaceOcclusion);
                ambient.indirectAmbientOcclusion = lerp(1.0h,ambient.indirectAmbientOcclusion,0.11h);
                ambient.directAmbientOcclusion = lerp(1.0h,ambient.directAmbientOcclusion,0.17h);
                return ambient;
            }
            #include "Packages/com.unity.render-pipelines.universal/Shaders/LitForwardPass.hlsl"
            ENDHLSL
        }
        UsePass "Universal Render Pipeline/Lit/DepthOnly"
        UsePass "Universal Render Pipeline/Lit/DepthNormals"
        UsePass "Universal Render Pipeline/Lit/ShadowCaster"
    }
}
