using System;
using System.Collections.Generic;
using System.IO;
using UnityEngine;

namespace CaffeineJourney.Remake
{
    // Only constructed when a player is explicitly launched with -journey-joints.
    // Sample real deformed skin independently from the IK targets and bone pivots.
    internal sealed class PoleHandSurvey : IDisposable
    {
        readonly StreamWriter writer;
        readonly Mesh deformed = new Mesh();
        readonly List<Vector3> vertices = new List<Vector3>(11000);
        readonly Dictionary<KyotoGuestSequence.Figure, SkinnedMeshRenderer> skins = new();
        readonly Dictionary<SkinnedMeshRenderer, HashSet<int>> workingVertices = new();
        float next;

        internal PoleHandSurvey(string dir)
        {
            string path = Path.Combine(dir, "kyoto-pole-skin.tsv");
            bool first = !File.Exists(path);
            writer = new StreamWriter(new FileStream(path, FileMode.Append, FileAccess.Write, FileShare.ReadWrite));
            if (first) writer.WriteLine("frame\ttime_s\tnode\tactor\tweight\tskin_vertices\tmin_surface_m\tnearest_abs_surface_m\tvertices_inside_2mm\tthumb_region_vertices\tthumb_min_surface_m\trigid_raw_error_m\trigid_fit_error_m");
        }

        internal void Sample(KyotoGuestSequence.Figure actor, string node, float weight, Vector3 origin, Vector3 axis, Vector3 up)
        {
            if (Time.unscaledTime < next) return;
            next = Time.unscaledTime + .08f;
            if (!skins.TryGetValue(actor, out var skin))
            {
                foreach (var candidate in actor.Root.GetComponentsInChildren<SkinnedMeshRenderer>(true))
                    if (candidate.name == "HostSkin") { skin = candidate; break; }
                skins.Add(actor, skin);
            }
            if (!skin) return;
            skin.BakeMesh(deformed);
            deformed.GetVertices(vertices);
            if (!workingVertices.TryGetValue(skin, out var handIndices))
            {
                handIndices = new HashSet<int>();
                var materials = skin.sharedMaterials;
                for (int i = 0; i < materials.Length && i < deformed.subMeshCount; i++)
                    if (materials[i] && materials[i].name.Contains("WorkingHands"))
                        handIndices.UnionWith(deformed.GetTriangles(i));
                workingVertices.Add(skin, handIndices);
            }
            if (handIndices.Count == 0) return;
            var matrix = actor.RegisteredSkin.SkinSurveyMatrix(vertices,out float rawError,out float fitError);
            var knuckle = actor.Knuckle(1);
            var wrist = actor.Wrist(1);
            var palmDirection = (knuckle - wrist).normalized;
            var thumbBase = actor.Digit(1, "Thumb1").position;
            var thumbJoint = actor.Digit(1, "Thumb2").position;
            var thumbSegment = thumbJoint - thumbBase;
            var hand = 0;
            var thumb = 0;
            var inside = 0;
            float min = float.PositiveInfinity, closest = float.PositiveInfinity, thumbMin = float.PositiveInfinity;
            var transverse = Vector3.Cross(up, axis).normalized;
            var left = actor.Knuckle(0);
            foreach (int index in handIndices)
            {
                var p = matrix.MultiplyPoint3x4(vertices[index]);
                float toRight = (p - knuckle).sqrMagnitude;
                if (toRight > (p - left).sqrMagnitude || toRight > .11f * .11f || Vector3.Dot(p - wrist, palmDirection) < .022f) continue;
                float surface = BambooSurface(p - origin, axis, up, transverse);
                hand++;
                min = Mathf.Min(min, surface);
                closest = Mathf.Min(closest, Mathf.Abs(surface));
                if (surface < -.002f) inside++;
                // Include the thumb pulp beyond its terminal bone origin. Thumb1/
                // Thumb2 are the two actual joints in all three Kyoto FBX sources.
                float u = Mathf.Clamp(Vector3.Dot(p - thumbBase, thumbSegment) / thumbSegment.sqrMagnitude, .55f, 1.8f);
                if ((p - (thumbBase + u * thumbSegment)).sqrMagnitude < .018f * .018f)
                {
                    thumb++;
                    thumbMin = Mathf.Min(thumbMin, surface);
                }
            }
            writer.WriteLine(FormattableString.Invariant($"{Time.frameCount}\t{Time.realtimeSinceStartup:F4}\t{node}\t{actor.Root.name}\t{weight:F3}\t{hand}\t{min:F5}\t{closest:F5}\t{inside}\t{thumb}\t{thumbMin:F5}\t{rawError:F6}\t{fitError:F6}"));
        }

        static float BambooSurface(Vector3 p, Vector3 axis, Vector3 up, Vector3 transverse)
        {
            // The actual Blender mesh has 17 transverse rings at 100 mm intervals,
            // each a regular hexagon of circumradius 22 mm. Include its six flats,
            // which lie 2.95 mm inside the circle used for the joint proxy.
            float x = Vector3.Dot(p, axis);
            float ring = Mathf.Clamp((x + .8f) * 10, 0, 15.99999f);
            float a = Mathf.Floor(ring) * .1f - .8f, b = a + .1f;
            float height = -.060f * Mathf.Lerp(a * a, b * b, ring - Mathf.Floor(ring)) / .64f;
            float slope = -.060f * (a + b) / .64f;
            float y = Vector3.Dot(p, transverse);
            float z = (Vector3.Dot(p, up) - height) / Mathf.Sqrt(1 + slope * slope);
            // Reflect into the sector between the rightmost vertex and the top flat.
            float angle = Mathf.Repeat(Mathf.Atan2(z, y) + Mathf.PI / 6, Mathf.PI / 3) - Mathf.PI / 6;
            float radius = Mathf.Sqrt(y * y + z * z);
            var point = new Vector2(radius * Mathf.Cos(angle), radius * Mathf.Abs(Mathf.Sin(angle)));
            var start = new Vector2(.022f, 0);
            var edge = new Vector2(-.011f, .01905256f);
            var offset = point - start;
            float u = Mathf.Clamp01(Vector2.Dot(offset, edge) / edge.sqrMagnitude);
            float gap = (offset - u * edge).magnitude;
            return Vector2.Dot(offset, new Vector2(.8660254f, .5f)) < 0 ? -gap : gap;
        }

        public void Dispose()
        {
            writer.Dispose();
            UnityEngine.Object.Destroy(deformed);
        }
    }
}
