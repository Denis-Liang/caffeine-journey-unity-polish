using UnityEngine;
using UnityEngine.Rendering;

namespace CaffeineJourney.World
{
    public sealed class KyotoAtmosphere : MonoBehaviour
    {
        [SerializeField] public Material sky;
        Material previousSky;
        bool previousFog;
        Color previousFogColour, previousSkyColour, previousEquator, previousGround;
        float previousDensity;
        FogMode previousFogMode;
        AmbientMode previousAmbientMode;
        Light previousSun;

        void OnEnable()
        {
            previousSky = RenderSettings.skybox;
            previousFog = RenderSettings.fog;
            previousFogColour = RenderSettings.fogColor;
            previousDensity = RenderSettings.fogDensity;
            previousFogMode = RenderSettings.fogMode;
            previousAmbientMode = RenderSettings.ambientMode;
            previousSkyColour = RenderSettings.ambientSkyColor;
            previousEquator = RenderSettings.ambientEquatorColor;
            previousGround = RenderSettings.ambientGroundColor;
            previousSun = RenderSettings.sun;
            RenderSettings.skybox = sky;
            RenderSettings.fog = true;
            RenderSettings.fogMode = FogMode.ExponentialSquared;
            RenderSettings.fogDensity = 0.026f;
            RenderSettings.fogColor = new Color(.68f,.74f,.70f);
            RenderSettings.ambientMode = AmbientMode.Trilight;
            RenderSettings.ambientSkyColor = new Color(.69f,.76f,.79f);
            RenderSettings.ambientEquatorColor = new Color(.54f,.51f,.44f);
            RenderSettings.ambientGroundColor = new Color(.31f,.31f,.28f);
            RenderSettings.sun = GetComponentInChildren<Light>();
        }

        void OnDisable()
        {
            RenderSettings.skybox = previousSky;
            RenderSettings.fog = previousFog;
            RenderSettings.fogMode = previousFogMode;
            RenderSettings.fogDensity = previousDensity;
            RenderSettings.fogColor = previousFogColour;
            RenderSettings.ambientMode = previousAmbientMode;
            RenderSettings.ambientSkyColor = previousSkyColour;
            RenderSettings.ambientEquatorColor = previousEquator;
            RenderSettings.ambientGroundColor = previousGround;
            RenderSettings.sun = previousSun;
        }
    }
}

