// What a night camera does to the picture: contact shade in the corners, glow round a flame, a film curve
// that keeps fire from burning out flat, grain. For the Built-in pipeline; FilmLook.cs runs the passes.
Shader "Hidden/VoiceHorror/Film Look"
{
    Properties { _MainTex ("", 2D) = "black" {} }
    CGINCLUDE
    #include "UnityCG.cginc"
    #pragma target 3.0

    sampler2D _MainTex, _Glow, _Shade;
    float4 _MainTex_TexelSize, _MainTex_ST;
    UNITY_DECLARE_DEPTH_TEXTURE(_CameraDepthTexture);
    float4 _CameraDepthTexture_TexelSize;
    float4 _Ray;      // xy: tan of half the field of view
    float4 _Look;     // x exposure, y glow, z shade, w grain
    float4 _Mood;     // x vignette, y fear, z hurt, w seconds
    float _Spread;

    struct v2f { float4 pos : SV_POSITION; float2 uv : TEXCOORD0; float2 duv : TEXCOORD1; };

    v2f vert(appdata_img v)
    {
        v2f o;
        o.pos = UnityObjectToClipPos(v.vertex);
        o.uv = o.duv = v.texcoord;
        #if UNITY_UV_STARTS_AT_TOP
        if (_MainTex_TexelSize.y < 0) o.duv.y = 1 - o.duv.y;
        #endif
        return o;
    }

    // Sixteen turns laid out four by four; the blur that follows takes in exactly one of each.
    float Turn(float2 p) { p = floor(fmod(p, 4)); return (p.x * 4 + p.y + 0.5) / 16; }

    float Grain(float2 p, float s)
    {
        float3 q = frac(float3(p.xyx) * float3(0.1031, 0.1030, 0.0973) + s * float3(0.731, 0.517, 0.293));
        q += dot(q, q.yzx + 33.33);
        return frac((q.x + q.y) * q.z);
    }

    float3 View(float2 uv)
    {
        float z = LinearEyeDepth(SAMPLE_DEPTH_TEXTURE_LOD(_CameraDepthTexture, float4(uv, 0, 0)));
        return float3((uv * 2 - 1) * _Ray.xy * z, z);
    }

    // The side with the smaller step belongs to the same surface.
    float3 Edge(float3 p, float3 a, float3 b) { a -= p; b = p - b; return abs(a.z) < abs(b.z) ? a : b; }

    half4 FragShade(v2f i) : SV_Target
    {
        float3 p = View(i.duv);
        if (p.z > 45 || p.z < 0.9) return half4(1, 0, 0, 1); // the hands are nearer than anything they could shade
        float2 t = _CameraDepthTexture_TexelSize.xy;
        float3 n = normalize(cross(Edge(p, View(i.duv + float2(0, t.y)), View(i.duv - float2(0, t.y))),
                                   Edge(p, View(i.duv + float2(t.x, 0)), View(i.duv - float2(t.x, 0)))));
        float a = Turn(i.pos.xy) * 6.2832, sum = 0;
        float2 reach = 0.55 / (_Ray.xy * p.z) * 0.5;
        reach = min(reach, 0.16);
        [unroll] for (int k = 0; k < 10; k++)
        {
            float r = sqrt((k + 0.5) / 10.0), q = a + k * 2.39996;
            float2 uv = i.duv + float2(cos(q), sin(q)) * r * reach;
            float3 d = View(uv) - p;
            float l = dot(d, d);
            sum += max(0, dot(d, n) - 0.025 * p.z) / (l + 0.02) * saturate(1 - l / 0.9);
        }
        return half4(saturate(1 - sum * 0.11 * saturate((p.z - 0.9) / 1.6)), 0, 0, 1);
    }

    half4 FragShadeBlur(v2f i) : SV_Target
    {
        float z = LinearEyeDepth(SAMPLE_DEPTH_TEXTURE(_CameraDepthTexture, i.duv)), w = 0, s = 0;
        [unroll] for (int y = -2; y <= 1; y++)
            [unroll] for (int x = -2; x <= 1; x++)
            {
                float2 o = (float2(x, y) + 0.5) * _MainTex_TexelSize.xy;
                float2 od = float2(o.x, _MainTex_TexelSize.y < 0 ? -o.y : o.y);
                float zz = LinearEyeDepth(SAMPLE_DEPTH_TEXTURE_LOD(_CameraDepthTexture, float4(i.duv + od, 0, 0)));
                float k = 1 / (0.02 + abs(zz - z) / z);
                s += tex2Dlod(_MainTex, float4(i.uv + o, 0, 0)).r * k; w += k;
            }
        return s / w;
    }

    half3 Box(float2 uv, float s)
    {
        float4 o = _MainTex_TexelSize.xyxy * float4(-1, -1, 1, 1) * s;
        return (tex2D(_MainTex, uv + o.xy).rgb + tex2D(_MainTex, uv + o.zy).rgb + tex2D(_MainTex, uv + o.xw).rgb + tex2D(_MainTex, uv + o.zw).rgb) * 0.25;
    }

    half4 FragBright(v2f i) : SV_Target
    {
        half3 c = min(Box(i.uv, 1), 12);
        half b = max(c.r, max(c.g, c.b));
        half soft = clamp(b - 0.55, 0, 0.9);
        return half4(c * max(soft * soft / 1.8, b - 1.0) / max(b, 1e-4), 1);
    }
    half4 FragDown(v2f i) : SV_Target { return half4(Box(i.uv, 1), 1); }
    half4 FragUp(v2f i) : SV_Target { return half4(Box(i.uv, 0.5) * _Spread, 1); }

    half3 Curve(half3 x) { return saturate(x * (2.51 * x + 0.03) / (x * (2.43 * x + 0.59) + 0.14)); }

    half4 FragFilm(v2f i) : SV_Target
    {
        float2 m = i.uv - 0.5;
        float r2 = dot(m, m);
        // A little colour fringe at the rim, more when you are hurt.
        float2 fringe = m * r2 * (0.006 + 0.030 * _Mood.z + 0.010 * _Mood.y);
        half3 c = half3(tex2D(_MainTex, i.uv - fringe).r, tex2D(_MainTex, i.uv).g, tex2D(_MainTex, i.uv + fringe).b);
        half lum = dot(c, half3(0.3, 0.59, 0.11));
        half shade = tex2D(_Shade, i.duv).r;
        c *= lerp(1, shade, _Look.z * saturate(1.15 - lum * 0.6)); // bright light fills a corner
        c += tex2D(_Glow, i.duv).rgb * _Look.y;
        c = Curve(c * _Look.x);
        half g = dot(c, half3(0.3, 0.59, 0.11));
        // Eyes lose colour in the dark, and in fear.
        c = lerp(g * half3(0.92, 0.98, 1.10), c, saturate(0.55 + g * 2.2) * (1 - 0.38 * _Mood.y));
        c *= 1 - saturate(r2 * (_Mood.x + 0.75 * _Mood.y));
        c += (Grain(i.pos.xy, frac(floor(_Mood.w * 24) * 0.618)) + Grain(i.pos.yx + 17, frac(floor(_Mood.w * 24) * 0.414)) - 1) * _Look.w * (1.0 - 0.6 * g) * (1 + _Mood.y);
        return half4(c, 1);
    }
    ENDCG

    SubShader
    {
        Cull Off ZWrite Off ZTest Always
        Pass { CGPROGRAM
            #pragma vertex vert
            #pragma fragment FragShade
            ENDCG }
        Pass { CGPROGRAM
            #pragma vertex vert
            #pragma fragment FragShadeBlur
            ENDCG }
        Pass { CGPROGRAM
            #pragma vertex vert
            #pragma fragment FragBright
            ENDCG }
        Pass { CGPROGRAM
            #pragma vertex vert
            #pragma fragment FragDown
            ENDCG }
        Pass { Blend One One CGPROGRAM
            #pragma vertex vert
            #pragma fragment FragUp
            ENDCG }
        Pass { CGPROGRAM
            #pragma vertex vert
            #pragma fragment FragFilm
            ENDCG }
    }
}
