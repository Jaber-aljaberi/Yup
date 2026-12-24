// Everything the worlds are built of. The maps come from tools/blender/surfaces.py, all read off one height field:
// colour, normal, and a packed map (R metal, G height, B hollows, A smoothness).
// On top of that: depth you can see into (parallax), grit when your nose is at the wall, two shifted copies of the picture
// mixed by height so that no patch is seen twice, slow changes of tone over metres, and light that has bounced:
// uv2.xy + uv3.x hold the glow the fixed lamps leave on every vertex (square root), uv3.y how much of the sky it does not see,
// both from bounce() in export_worlds.py. The lantern's own bounce is worked out here (BounceLight.cs sends it).
Shader "VoiceHorror/Surface"
{
    Properties
    {
        _Color ("Color", Color) = (1,1,1,1)
        _MainTex ("Albedo", 2D) = "white" {}
        [Normal] _BumpMap ("Normal", 2D) = "bump" {}
        _MetallicGlossMap ("Metal, height, hollows, smoothness", 2D) = "black" {}
        _Metallic ("Metallic", Range(0,1)) = 0
        _Cutoff ("Alpha Cutoff", Range(0,1)) = 0.4
        _Depth ("Depth over side", Float) = 0.004
        _Shift ("Second copy: offset", Vector) = (0.43, 0.0, 0, 0)
        _Tone ("Tone change", Range(0,1)) = 0.3
        [NoScaleOffset] _Grit ("Grit: normal xy, tone, height", 2D) = "gray" {}
        _GritSize ("Grit repeats per picture", Float) = 0
        _EmissionColor ("Emission", Color) = (0,0,0,1)
    }
    SubShader
    {
        Tags { "RenderType"="Opaque" }
        LOD 300

        CGPROGRAM
        #pragma surface surf Standard vertex:vert fullforwardshadows addshadow
        #pragma target 3.5
        #pragma shader_feature_local _ALPHATEST_ON
        #pragma shader_feature_local _DEEP
        #pragma shader_feature_local _TWICE

        sampler2D _MainTex, _BumpMap, _MetallicGlossMap, _Grit;
        float4 _MainTex_TexelSize, _Shift;
        fixed4 _Color, _EmissionColor;
        half _Metallic, _Cutoff, _Depth, _Tone, _GritSize;
        float4 _BouncePos;   // xyz: the lantern, w: strength
        half4 _BounceColor;

        struct Input
        {
            float2 uv_MainTex;
            float3 worldPos;
            float3 viewDir;      // tangent space
            half4 baked;         // rgb: lamps, a: sky not seen
            half3 up;            // world normal
        };

        void vert(inout appdata_full v, out Input o)
        {
            UNITY_INITIALIZE_OUTPUT(Input, o);
            o.baked = half4(v.texcoord1.xy, v.texcoord2.xy);
            o.up = UnityObjectToWorldNormal(v.normal);
        }

        float Hash(float3 p) { p = frac(p * float3(0.1031, 0.1030, 0.0973)); p += dot(p, p.yzx + 33.33); return frac((p.x + p.y) * p.z); }
        float Cloud(float3 p)
        {
            float3 i = floor(p), f = frac(p); f = f * f * (3 - 2 * f);
            return lerp(lerp(lerp(Hash(i), Hash(i + float3(1,0,0)), f.x), lerp(Hash(i + float3(0,1,0)), Hash(i + float3(1,1,0)), f.x), f.y),
                        lerp(lerp(Hash(i + float3(0,0,1)), Hash(i + float3(1,0,1)), f.x), lerp(Hash(i + float3(0,1,1)), Hash(i + float3(1,1,1)), f.x), f.y), f.z);
        }

        // Walks along the line of sight until it is under the surface.
        float2 Sink(float2 uv, float3 v, float2 gx, float2 gy, float k)
        {
            float2 step = -v.xy / max(v.z, 0.28) * _Depth * k / 10;
            float h = 1, was = 0, at = 1;
            for (int i = 0; i < 10; i++)
            {
                float d = tex2Dgrad(_MetallicGlossMap, uv, gx, gy).g;
                if (d >= at) { float a = d - at, b = was; return uv - step * (a / max(a + b, 1e-4)); }
                was = at - d; at -= 0.1; uv += step;
            }
            return uv;
        }

        void surf(Input i, inout SurfaceOutputStandard o)
        {
            float2 uv = i.uv_MainTex;
            float far = distance(i.worldPos, _WorldSpaceCameraPos);
            float slow = Cloud(i.worldPos * 0.55), slower = Cloud(i.worldPos * 0.17 + 7.3);
            #ifdef _DEEP
            float2 gx = ddx(uv), gy = ddy(uv);
            float near = saturate((7 - far) / 4);
            UNITY_BRANCH if (near > 0) uv = Sink(uv, normalize(i.viewDir), gx, gy, near);
            #endif

            fixed4 c = tex2D(_MainTex, uv);
            half4 p = tex2D(_MetallicGlossMap, uv);
            half4 bump = tex2D(_BumpMap, uv);
            #ifdef _TWICE
            float2 uv2 = uv + _Shift.xy;
            half4 p2 = tex2D(_MetallicGlossMap, uv2);
            half w = saturate((slow * 1.6 + slower * 0.8 - 1.2) * 2.6 + 0.5 + (p2.g - p.g) * 1.2);
            c = lerp(c, tex2D(_MainTex, uv2), w);
            p = lerp(p, p2, w);
            bump = lerp(bump, tex2D(_BumpMap, uv2), w);
            #endif
            c *= _Color;
            #ifdef _ALPHATEST_ON
            clip(c.a - _Cutoff);
            #endif
            half3 n = UnpackNormal(bump);
            half close = _GritSize > 0 ? saturate((4.5 - far) / 3.5) : 0;
            half4 g = lerp(half4(0.5, 0.5, 0.5, 0.5), tex2D(_Grit, uv * _GritSize), close);
            n.xy += (g.xy - 0.5) * 1.5;

            half tone = 1 + _Tone * ((slow - 0.5) * 0.7 + (slower - 0.5) * 1.1);
            c.rgb *= tone * (0.45 + 1.1 * g.z);
            half hollow = p.b;
            half open = saturate(1.18 - i.baked.a * 0.66);

            o.Albedo = c.rgb;
            o.Normal = normalize(n);
            o.Metallic = max(_Metallic, p.r);
            o.Smoothness = p.a;
            o.Occlusion = hollow * open;

            half3 lamps = i.baked.rgb * i.baked.rgb;
            float3 to = _BouncePos.xyz - i.worldPos;
            float d2 = dot(to, to);
            // Light that left the lantern, met the walls round about and came back: strongest where there are walls, and on what faces away.
            half round1 = lerp(0.35, 1.0, saturate(i.baked.a * 1.6)) * (0.70 - 0.30 * dot(i.up, to / sqrt(d2 + 1e-4)));
            half3 mine = _BounceColor.rgb * (_BouncePos.w * round1 / (1 + d2 * 0.16)) * saturate(1 - d2 / 150);
            o.Emission = o.Albedo * (1 - o.Metallic) * hollow * (lamps + mine * lerp(1, open, 0.6)) + _EmissionColor.rgb;
            o.Alpha = 1;
        }
        ENDCG
    }
    FallBack "Diffuse"
}
