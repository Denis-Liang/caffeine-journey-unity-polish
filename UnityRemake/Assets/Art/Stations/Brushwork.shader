Shader "CaffeineJourney/Washi brushwork"{
 Properties{_BaseMap("Source drawing",2D)="white"{} _DryInk("Drawn portion",Range(0,1))=1}
 SubShader{Tags{"RenderPipeline"="UniversalPipeline" "RenderType"="Opaque"} Cull Off
 Pass{HLSLPROGRAM
 #pragma vertex vert
 #pragma fragment frag
 #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
 TEXTURE2D(_BaseMap); SAMPLER(sampler_BaseMap);
 CBUFFER_START(UnityPerMaterial)
 float4 _BaseMap_ST; float _DryInk;
 CBUFFER_END
 struct A{float3 positionOS:POSITION;float2 uv:TEXCOORD0;};struct V{float4 pos:SV_POSITION;float2 uv:TEXCOORD0;};
 V vert(A v){V o;o.pos=TransformObjectToHClip(v.positionOS);o.uv=v.uv;return o;}
 half4 frag(V i):SV_Target{float4 art=SAMPLE_TEXTURE2D(_BaseMap,sampler_BaseMap,i.uv);
 float advance=_DryInk*1.07-.025;float ink=smoothstep(i.uv.x-.024,i.uv.x+.015,advance+.012*sin(i.uv.y*34));
 return half4(lerp(float3(.80,.72,.56),art.rgb,ink),1);}
 ENDHLSL}}}

