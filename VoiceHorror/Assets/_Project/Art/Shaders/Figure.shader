// Everyone in the story, and the player's own arms. The maps come from tools/blender/skins.py (packed: G height, B hollows, A smoothness).
// Skin lets a little red light round the edge of a shadow; cloth catches light on its loose fibres; both carry a detail map
// (pores or yarn) for when they come close, and both take the lantern's bounce, like Surface.shader.
Shader "VoiceHorror/Figure"
{
    Properties
    {
        _Color ("Color", Color) = (1,1,1,1)
        _MainTex ("Albedo", 2D) = "white" {}
        [Normal] _BumpMap ("Normal", 2D) = "bump" {}
        _MetallicGlossMap ("Height, hollows, smoothness", 2D) = "white" {}
        [NoScaleOffset] _Grit ("Detail: normal xy, tone, height", 2D) = "gray" {}
        _GritSize ("Detail repeats per picture", Float) = 0
        _GritDeep ("Detail strength", Range(0,3)) = 1
        _Skin ("Skin (1) or cloth (0)", Range(0,1)) = 0
    }
    SubShader
    {
        Tags { "RenderType"="Opaque" }
        LOD 300

        CGPROGRAM
        #pragma surface surf Figure vertex:vert fullforwardshadows
        #pragma target 3.5
        #include "UnityPBSLighting.cginc"

        sampler2D _MainTex, _BumpMap, _MetallicGlossMap, _Grit;
        fixed4 _Color;
        half _GritSize, _GritDeep, _Skin;
        float4 _BouncePos;
        half4 _BounceColor;

        struct Input { float2 uv_MainTex; float3 worldPos; half3 up; };

        void vert(inout appdata_full v, out Input o)
        {
            UNITY_INITIALIZE_OUTPUT(Input, o);
            o.up = UnityObjectToWorldNormal(v.normal);
        }

        half4 LightingFigure(SurfaceOutputStandard s, half3 view, UnityGI gi)
        {
            half4 c = LightingStandard(s, view, gi);
            half nl = dot(s.Normal, gi.light.dir), nv = saturate(dot(s.Normal, view));
            // Light that went in on the lit side comes out red just past the edge of the shadow.
            half past = saturate((nl + 0.32) / 1.32) - saturate(nl);
            half fibres = pow(1 - nv, 4) * saturate(nl * 0.7 + 0.3) * 0.35;
            c.rgb += s.Albedo * gi.light.color * (_Skin * past * half3(0.34, 0.12, 0.07) + (1 - _Skin) * fibres);
            return c;
        }

        void LightingFigure_GI(SurfaceOutputStandard s, UnityGIInput data, inout UnityGI gi) { LightingStandard_GI(s, data, gi); }

        void surf(Input i, inout SurfaceOutputStandard o)
        {
            fixed4 c = tex2D(_MainTex, i.uv_MainTex) * _Color;
            half4 p = tex2D(_MetallicGlossMap, i.uv_MainTex);
            half3 n = UnpackNormal(tex2D(_BumpMap, i.uv_MainTex));
            float far = distance(i.worldPos, _WorldSpaceCameraPos);
            half close = _GritSize > 0 ? saturate((3.2 - far) / 2.4) : 0;
            half4 g = lerp(half4(0.5, 0.5, 0.5, 0.5), tex2D(_Grit, i.uv_MainTex * _GritSize), close);
            n.xy += (g.xy - 0.5) * _GritDeep;
            o.Albedo = c.rgb * (0.5 + g.z);
            o.Normal = normalize(n);
            o.Smoothness = p.a;
            o.Occlusion = p.b;
            float3 to = _BouncePos.xyz - i.worldPos;
            float d2 = dot(to, to);
            half round1 = 0.55 * (0.70 - 0.30 * dot(i.up, to / sqrt(d2 + 1e-4)));
            o.Emission = o.Albedo * p.b * _BounceColor.rgb * (_BouncePos.w * round1 / (1 + d2 * 0.16)) * saturate(1 - d2 / 150);
            o.Alpha = 1;
        }
        ENDCG
    }
    FallBack "Diffuse"
}
