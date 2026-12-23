// The Standard shader with a cut-out, bent by the wind that PalmWind.cs sends in _PalmWind.
// Vertex colours from tools/blender/palm.py: R how many metres the vertex gives way in a full gust,
// G a number of its own for every leaf, B how much the blades at the edge tremble.
Shader "VoiceHorror/Palm Leaf"
{
    Properties
    {
        _Color ("Color", Color) = (1,1,1,1)
        _MainTex ("Albedo", 2D) = "white" {}
        _Cutoff ("Alpha Cutoff", Range(0,1)) = 0.4
        _Glossiness ("Smoothness", Range(0,1)) = 0.1
        [Gamma] _Metallic ("Metallic", Range(0,1)) = 0
        _BumpScale ("Normal Scale", Float) = 1
        [Normal] _BumpMap ("Normal Map", 2D) = "bump" {}
    }
    SubShader
    {
        Tags { "Queue"="AlphaTest" "RenderType"="TransparentCutout" "IgnoreProjector"="True" }
        LOD 300

        CGPROGRAM
        #pragma surface surf Standard vertex:vert alphatest:_Cutoff addshadow fullforwardshadows
        #pragma target 3.0

        sampler2D _MainTex, _BumpMap;
        fixed4 _Color;
        half _Glossiness, _Metallic, _BumpScale;
        float4 _PalmWind; // xy: direction on the ground, z: strength (0 = still), w: seconds of wind so far

        struct Input { float2 uv_MainTex; };

        // Keep in step with PalmWind.Gust.
        float Gust(float2 p, float t)
        {
            float s = dot(p, _PalmWind.xy) * 0.08;
            float a = sin(t * 0.45 - s) * 0.5 + 0.5;
            float b = sin(t * 0.17 - s * 0.35 + 1.7) * 0.5 + 0.5;
            return 0.15 + 0.85 * a * a * b;
        }

        void vert(inout appdata_full v)
        {
            float3 p = mul(unity_ObjectToWorld, v.vertex).xyz;
            float t = _PalmWind.w, ph = v.color.g * 6.2832, g = Gust(p.xz, t);
            float along = g * 0.75 + (0.10 + 0.30 * g) * sin(t * (1.5 + 0.8 * v.color.g) + ph);
            float cross = (0.08 + 0.26 * g) * sin(t * (1.1 + 0.6 * v.color.g) + ph * 1.7);
            float3 o = 0;
            o.xz = (_PalmWind.xy * along + float2(-_PalmWind.y, _PalmWind.x) * cross) * v.color.r;
            o.y = (0.10 * sin(t * 1.9 + ph) - 0.35 * along * along) * v.color.r;
            o.y += v.color.b * (0.006 + 0.030 * g) * sin(t * (7.0 + 3.0 * v.color.g) + dot(p, float3(3.1, 2.3, 2.7)) + ph);
            v.vertex.xyz += mul((float3x3)unity_WorldToObject, o * _PalmWind.z);
        }

        void surf(Input i, inout SurfaceOutputStandard o)
        {
            fixed4 c = tex2D(_MainTex, i.uv_MainTex) * _Color;
            o.Albedo = c.rgb;
            o.Alpha = c.a;
            o.Metallic = _Metallic;
            o.Smoothness = _Glossiness;
            o.Normal = UnpackScaleNormal(tex2D(_BumpMap, i.uv_MainTex), _BumpScale);
        }
        ENDCG
    }
    FallBack "Legacy Shaders/Transparent/Cutout/VertexLit"
}
