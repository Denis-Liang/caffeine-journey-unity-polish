using System.Collections.Generic;
using UnityEngine;

namespace CaffeineJourney.Remake
{
    // FBX clips are sometimes sampled before the first interaction. Read the designer's
    // rest rotations from the skin instead of mistaking that sampled pose for neutral.
    internal sealed class ArmBindPose
    {
        readonly Dictionary<Transform, Quaternion> locals = new Dictionary<Transform, Quaternion>();

        public ArmBindPose(Transform root)
        {
            foreach (var skin in root.GetComponentsInChildren<SkinnedMeshRenderer>(true))
            {
                if (!skin.sharedMesh) continue;
                var bones = skin.bones;
                var poses = skin.sharedMesh.bindposes;
                if (poses.Length != bones.Length) continue;
                var indices = new Dictionary<Transform, int>();
                for (int i = 0; i < bones.Length; i++)
                    if (bones[i]) indices[bones[i]] = i;
                for (int i = 0; i < bones.Length; i++)
                {
                    var joint = bones[i];
                    if (!joint || !joint.parent || locals.ContainsKey(joint)) continue;
                    if (indices.TryGetValue(joint.parent, out int parent))
                        locals.Add(joint, (poses[parent] * poses[i].inverse).rotation);
                }
            }
        }

        public Quaternion Local(Transform bone)
        {
            return locals.TryGetValue(bone, out var q) ? q : bone.localRotation;
        }
    }

    internal sealed class AnatomicalArm
    {
        readonly Transform upper, fore, hand, knuckle;
        readonly Quaternion upperBind, foreBind, wristBind;
        readonly Vector3 upperAxis, foreAxis, palmAxis, palmNormal;
        readonly Vector3 upperNormal, foreNormal, shoulderRestAxis, shoulderRestPole;
        readonly float upperLength, foreLength, handLength;
        readonly float wristBend, wristSideBend, forearmRoll;

        // These are signed angles relative to this actor's own skeleton. The four degrees
        // of freedom are elbow swivel, forearm roll, wrist flexion and wrist deviation.
        struct Angles
        {
            public float swivel, roll, flex, deviation;
        }

        Angles previous, frameStart, pose;
        int frame = -100;
        bool continuous;
        Quaternion previousWrist, startWrist;
        bool gripping, gripAtFrameStart;
        Vector3 lastOffset,lastAim,lastContact,startOffset,startAim,startContact;

        public Vector3 PalmNormal => hand.rotation * palmNormal;

        public AnatomicalArm(ArmBindPose bind, Transform shoulder, Transform elbow,
            Transform wrist, Transform middle, Transform index, Transform little, Vector3 inward,
            float wristBendLimit=63f,float wristSideBendLimit=24f,float forearmRollLimit=76f)
        {
            upper = shoulder; fore = elbow; hand = wrist; knuckle = middle;
            wristBend=wristBendLimit;wristSideBend=wristSideBendLimit;forearmRoll=forearmRollLimit;
            upperBind = bind.Local(upper); foreBind = bind.Local(fore); wristBind = bind.Local(hand);
            upperLength = Vector3.Distance(upper.position, fore.position);
            foreLength = Vector3.Distance(fore.position, hand.position);
            handLength = Vector3.Distance(hand.position, knuckle.position);
            upperAxis = upper.InverseTransformDirection(fore.position - upper.position).normalized;
            foreAxis = fore.InverseTransformDirection(hand.position - fore.position).normalized;
            palmAxis = hand.InverseTransformDirection(knuckle.position - hand.position).normalized;
            var across = hand.InverseTransformDirection(index.position - little.position);
            palmNormal = Vector3.Cross(palmAxis, across).normalized;

            // Construct a right-handed local frame from measured axes after the FBX axis
            // conversion. Its sign is selected from the inward-facing neutral palm.
            var u = upperBind * upperAxis;
            var f = upperBind * foreBind * foreAxis;
            var restPalm = upper.parent.rotation * upperBind * foreBind * wristBind * palmNormal;
            if (Vector3.Dot(restPalm, inward) < 0) palmNormal = -palmNormal;
            var hinge = Vector3.Cross(u, f).normalized;
            upperNormal = Quaternion.Inverse(upperBind) * hinge;
            foreNormal = Quaternion.Inverse(upperBind * foreBind) * hinge;
            shoulderRestAxis = (u * upperLength + f * foreLength).normalized;
            shoulderRestPole = Vector3.ProjectOnPlane(u, shoulderRestAxis).normalized;
        }

        public void Place(Vector3 contact, Vector3 aim, Vector3 surface, Vector3 elbowPole)
        {
            if (aim.sqrMagnitude < .000001f) aim = knuckle.position - hand.position;
            aim.Normalize();
            BeginFrame();
            var wristTarget = contact - aim * handLength;
            if (continuous && gripAtFrameStart && (contact-startContact).sqrMagnitude < .0121f && Vector3.Dot(aim,startAim)>.9f)
                wristTarget=contact+startOffset;
            // A constrained wrist can change the offset from the wrist to the middle
            // knuckle. Move the wrist target to recover that contact without twisting.
            for (int pass = 0; pass < 6; pass++)
            {
                Solve(wristTarget, aim, surface, elbowPole);
                var miss = contact - knuckle.position;
                if (miss.sqrMagnitude < .00000036f) break;
                // Refit only the actual hand offset. Adding an unattainable arm
                // extension to the next guess can alternate between two elbows.
                wristTarget = Vector3.Lerp(wristTarget,contact + hand.position - knuckle.position,.78f);
            }
            previous = pose;
            previousWrist = hand.localRotation;
            gripping=true;lastOffset=hand.position-knuckle.position;lastAim=aim;lastContact=contact;
        }

        public void PlaceWrist(Vector3 target, Vector3 aim, Vector3 surface, Vector3 pole)
        {
            BeginFrame();
            Solve(target, aim.normalized, surface, pole);
            previous = pose;
            previousWrist = hand.localRotation;
            gripping=false;
        }

        void BeginFrame()
        {
            int now = Time.frameCount;
            if (frame == now) return;
            // During a pause in the performance (for example sitting down before
            // receiving tea) a planted hand can remain unchanged for dozens of
            // frames. Continue from that held local pose on the next reach.
            continuous = frame >= 0 && (now - frame <= 3 || Quaternion.Angle(previousWrist, hand.localRotation) < 1);
            frameStart = previous;
            startWrist = continuous ? previousWrist : hand.localRotation;
            gripAtFrameStart=gripping;startOffset=lastOffset;startAim=lastAim;startContact=lastContact;
            frame = now;
        }

        static float JointAngle(float requested, float minimum, float maximum, float last, bool follow, float rate)
        {
            // Both signs of a near-opposite target describe the same working surface.
            // Hold the preceding end of the range until it comes back around the joint.
            if (follow && Mathf.Abs(requested) > 143 && Mathf.Abs(last) > 8 && requested * last < 0)
                requested = Mathf.Sign(last) * Mathf.Abs(requested);
            float goal = Mathf.Clamp(requested, minimum, maximum);
            return follow ? Mathf.MoveTowards(last, goal, rate * Mathf.Min(Time.deltaTime, .06f)) : goal;
        }

        void Solve(Vector3 target, Vector3 aim, Vector3 surface, Vector3 pole)
        {
            var origin = upper.position;
            var toTarget = target - origin;
            var reach = toTarget.sqrMagnitude > .000001f ? toTarget.normalized : upper.parent.rotation * shoulderRestAxis;
            var restReach = upper.parent.rotation * shoulderRestAxis;
            var restPole = upper.parent.rotation * shoulderRestPole;
            var toReach = Vector3.Dot(restReach, reach) < -.9999f
                ? Quaternion.AngleAxis(180, restPole)
                : Quaternion.FromToRotation(restReach, reach);
            var reference = Vector3.ProjectOnPlane(toReach * restPole, reach).normalized;
            var desiredPole = Vector3.ProjectOnPlane(pole, reach);
            float swivel = desiredPole.sqrMagnitude > .0016f
                ? Vector3.SignedAngle(reference, desiredPole, reach) : frameStart.swivel;
            pose.swivel = JointAngle(swivel, -96, 96, frameStart.swivel, continuous, 270);
            var bend = Quaternion.AngleAxis(pose.swivel, reach) * reference;
            float distance = Mathf.Clamp(toTarget.magnitude, Mathf.Max(.06f, Mathf.Abs(upperLength - foreLength) + .001f),
                upperLength + foreLength - .00065f);
            float along = (upperLength * upperLength - foreLength * foreLength + distance * distance) / (2 * distance);
            var elbow = origin + reach * along + bend * Mathf.Sqrt(Mathf.Max(0, upperLength * upperLength - along * along));
            var upperDirection = (elbow - origin).normalized;
            var lowerDirection = (origin + reach * distance - elbow).normalized;
            var hinge = Vector3.Cross(bend, reach).normalized;
            upper.rotation = Frame(upperDirection, hinge, upperAxis, upperNormal);
            var untwisted = Frame(lowerDirection, hinge, foreAxis, foreNormal);

            // Roll is measured around elbow -> wrist, independently of wrist bending.
            // When the requested palm is edge-on to that axis there is no reliable
            // roll observation. Keep the preceding value at that singularity.
            var neutralNormal = untwisted * wristBind * palmNormal;
            var neutralPlane = Vector3.ProjectOnPlane(neutralNormal, lowerDirection);
            var surfacePlane = Vector3.ProjectOnPlane(surface, lowerDirection);
            float roll = frameStart.roll;
            if (neutralPlane.sqrMagnitude > .0001f && surfacePlane.sqrMagnitude > .016f)
                roll = Vector3.SignedAngle(neutralPlane, surfacePlane, lowerDirection);
            pose.roll = JointAngle(roll, -forearmRoll, forearmRoll, frameStart.roll, continuous, 245);
            fore.rotation = Quaternion.AngleAxis(pose.roll, lowerDirection) * untwisted;

            var neutral = fore.rotation * wristBind;
            var forward = neutral * palmAxis;
            var normal = neutral * palmNormal;
            var sideways = Vector3.Cross(forward, normal);
            float flex = Mathf.Atan2(Vector3.Dot(aim, normal), Vector3.Dot(aim, forward)) * Mathf.Rad2Deg;
            float deviation = Mathf.Asin(Mathf.Clamp(Vector3.Dot(aim, sideways), -1, 1)) * Mathf.Rad2Deg;
            pose.flex = JointAngle(flex, -Mathf.Min(54,wristBend), wristBend, frameStart.flex, continuous, 260);
            pose.deviation = JointAngle(deviation, -wristSideBend, wristSideBend, frameStart.deviation, continuous, 190);
            var flexed = Quaternion.AngleAxis(pose.flex, sideways);
            var deviated = Quaternion.AngleAxis(-pose.deviation, flexed * normal);
            var local = Quaternion.Inverse(fore.rotation) * (deviated * flexed * neutral);
            hand.localRotation = continuous
                ? Quaternion.RotateTowards(startWrist, local, 330f * Mathf.Min(Time.deltaTime, .06f))
                : local;
        }

        static Quaternion Frame(Vector3 axis, Vector3 normal, Vector3 boneAxis, Vector3 boneNormal)
        {
            return Quaternion.LookRotation(axis, normal) * Quaternion.Inverse(Quaternion.LookRotation(boneAxis, boneNormal));
        }
    }
}
