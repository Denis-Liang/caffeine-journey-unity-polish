using UnityEngine;
using UnityEngine.UIElements;

namespace CaffeineJourney.Remake
{
    internal static class JourneyPointer
    {
        // The panel uses a top-left origin; Mouse.position uses the lower left.
        public static bool OverUI(JourneyRuntime story, Vector2 point)
        {
            if (point.x < 0 || point.y < 0 || point.x >= Screen.width || point.y >= Screen.height) return true;
            var root = story.GetComponent<UIDocument>()?.rootVisualElement;
            if (root?.panel == null) return false;
            var local = RuntimePanelUtils.ScreenToPanel(root.panel, new Vector2(point.x, Screen.height - point.y));
            for (var hit = root.panel.Pick(local); hit != null && hit != root; hit = hit.parent)
            {
                if (hit is Button || hit is TextField || hit is ScrollView || hit.ClassListContains("actions") ||
                    hit.ClassListContains("paper") || hit.ClassListContains("nav") || hit.ClassListContains("brand") ||
                    hit.ClassListContains("cover") || hit.ClassListContains("reader")) return true;
            }
            return false;
        }

        // Test a segment of the visible prop in screen space. The tolerance scales with
        // its physical size, with a small minimum so a distant handle remains reachable.
        public static bool NearSegment(Camera camera, Vector2 point, Vector3 a, Vector3 b, float radius)
        {
            Vector3 start = camera.WorldToScreenPoint(a), end = camera.WorldToScreenPoint(b);
            if (start.z < camera.nearClipPlane || end.z < camera.nearClipPlane) return false;
            Vector2 span = (Vector2)end - (Vector2)start;
            float t = span.sqrMagnitude > .001f
                ? Mathf.Clamp01(Vector2.Dot(point - (Vector2)start, span) / span.sqrMagnitude) : 0f;
            Vector3 world = Vector3.Lerp(a, b, t);
            Vector2 centre = Vector2.Lerp(start, end, t);
            float padding = Vector2.Distance(camera.WorldToScreenPoint(world),
                camera.WorldToScreenPoint(world + camera.transform.right * radius));
            return Vector2.Distance(centre, point) <= Mathf.Max(Screen.height * .009f, padding);
        }
    }
}
