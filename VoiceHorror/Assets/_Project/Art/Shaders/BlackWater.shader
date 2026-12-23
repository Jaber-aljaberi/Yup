// Still water under the ground: it shows the floor at its edge, a mirror at a glance, and is never quite at rest.
// The mirror is what the camera already sees, followed along the reflected ray.
Shader "VoiceHorror/Black Water"
{
    Properties
    {
        _Ripple ("Ripple height", Range(0,1)) = 0.30
        _Murk ("How fast it goes black", Range(0.5,12)) = 5
    }
    SubShader
    {
        Tags { "Queue"="Transparent-150" "RenderType"="Transparent" "IgnoreProjector"="True" }
        GrabPass { "_BehindWater" }
        CGPROGRAM
        #pragma surface surf StandardSpecular noshadow
        #pragma target 3.0
        half _Ripple, _Murk;
        sampler2D _BehindWater;
        UNITY_DECLARE_DEPTH_TEXTURE(_CameraDepthTexture);
        struct Input { float3 worldPos; float4 screenPos; };

        float H(float2 p) { p = frac(p * float2(123.34, 456.21)); p += dot(p, p + 45.32); return frac(p.x * p.y); }
        float N(float2 p)
        {
            float2 i = floor(p), f = frac(p); f = f * f * f * (f * (f * 6 - 15) + 10);
            return lerp(lerp(H(i), H(i + float2(1, 0)), f.x), lerp(H(i + float2(0, 1)), H(i + 1), f.x), f.y);
        }
        // Now and then a drop falls from the ceiling into each square; its rings travel and die.
        float Drop(float2 p, float t)
        {
            float2 c = floor(p); float s = 0;
            [unroll] for (int y = -1; y <= 1; y++) [unroll] for (int x = -1; x <= 1; x++)
            {
                float2 q = c + float2(x, y); float h = H(q), k = t * 0.13 + h * 9, age = frac(k) * 7.0;
                float2 at = q + 0.2 + 0.6 * float2(H(q + floor(k)), H(q + 7.7 + floor(k)));
                float d = length(p - at), e = d - age * 0.20;
                s += sin(e * 46) * exp(-abs(e) * 10) * exp(-age * 0.8);
            }
            return s;
        }
        float Height(float2 p)
        {
            float t = _Time.y;
            return N(p * 1.3 + t * float2(0.05, 0.03)) * 0.5 + N(p * 3.7 - t * float2(0.07, 0.11)) * 0.18 + N(p * 11 + t * 0.19) * 0.035 + Drop(p * 0.45, t) * 0.05;
        }
        float Scene(float2 uv) { return LinearEyeDepth(SAMPLE_DEPTH_TEXTURE_LOD(_CameraDepthTexture, float4(uv, 0, 0))); }

        void surf(Input i, inout SurfaceOutputStandardSpecular o)
        {
            float2 p = i.worldPos.xz; float e = 0.02, h = Height(p);
            float2 g = float2(Height(p + float2(e, 0)) - h, Height(p + float2(0, e)) - h) / e * _Ripple * 0.35;
            float3 n = normalize(float3(-g.x, 1, -g.y)), v = normalize(i.worldPos - _WorldSpaceCameraPos), r = reflect(v, n);
            r.y = abs(r.y);
            float scum = smoothstep(0.62, 0.80, N(p * 0.8 + 3.1) * 0.7 + N(p * 6.3) * 0.3); // dust that lies on it

            // The floor under it, bent by the ripples and lost within a hand's depth.
            float2 uv = i.screenPos.xy / i.screenPos.w, bent = uv + g * 0.05 / max(0.5, i.screenPos.w);
            float deep = Scene(bent) - i.screenPos.w;
            if (deep < 0) { bent = uv; deep = max(0, Scene(uv) - i.screenPos.w); }
            float3 below = tex2Dlod(_BehindWater, float4(bent, 0, 0)).rgb * exp(-deep * _Murk * float3(1.25, 1.0, 1.05));

            float3 mirror = 0;
            float s = 0.12, last = 0;
            [unroll] for (int k = 0; k < 22; k++)
            {
                float4 c = mul(UNITY_MATRIX_VP, float4(i.worldPos + r * s, 1));
                float4 gp = ComputeGrabScreenPos(c), sp = ComputeScreenPos(c);
                float2 guv = gp.xy / gp.w, suv = sp.xy / sp.w;
                float gap = c.w - Scene(suv);
                if (c.w > 0 && gap > 0 && gap < 0.5 + (s - last) * 1.6)
                {
                    float2 edge = smoothstep(0, 0.12, suv) * smoothstep(0, 0.12, 1 - suv);
                    mirror = tex2Dlod(_BehindWater, float4(guv, 0, 0)).rgb * edge.x * edge.y;
                    break;
                }
                last = s; s *= 1.27;
            }
            float f = 0.03 + 0.97 * pow(1 - saturate(-dot(v, n)), 4);
            o.Emission = (below * (1 - f) + min(mirror, 6) * f) * (1 - scum * 0.65);
            o.Normal = normalize(float3(-g, 1));
            o.Albedo = scum * float3(0.050, 0.040, 0.028);
            o.Specular = lerp(0.04, 0.02, scum);
            o.Smoothness = lerp(0.93, 0.5, scum);
        }
        ENDCG
    }
    FallBack "Diffuse"
}
