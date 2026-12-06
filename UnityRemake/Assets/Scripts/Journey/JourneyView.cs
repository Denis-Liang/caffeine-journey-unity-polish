using UnityEngine;
using UnityEngine.InputSystem;

namespace CaffeineJourney.Remake
{
    // Authored shots describe the recommended view. Player offsets are applied last.
    internal sealed class JourneyView
    {
        readonly RaycastHit[] hits = new RaycastHit[24];
        readonly Transform observer;
        readonly Camera lens;
        bool focused, captured, recentering, resetPose = true;
        Vector2 dragStartPointer;
        int neutralUntil = -1;
        bool waitingForRelease;
        Vector3 pivot, baseDirection;
        float distance, yaw, pitch, zoom = 1;
        Vector3 heldBearing;
        bool holdingBearing;
        public bool OffCentre => Mathf.Abs(yaw)>12f || Mathf.Abs(pitch)>12f || Mathf.Abs(zoom-1)>.15f;
        string node, stage;
        public float Yaw => yaw;
        public float Pitch => pitch;
        public bool PointerRequested => !captured;
        public bool Looking => captured;
        public bool AcceptPointer => focused && !captured && !waitingForRelease && Time.frameCount > neutralUntil;
        public float WalkHeading => lens.transform.eulerAngles.y;

        public JourneyView(Camera lens, Transform observer)
        {
            this.lens = lens;
            this.observer = observer;
            focused = Application.isFocused || Application.isBatchMode;
        }
        void LeaveNeutral(int frames)
        {
            neutralUntil = Time.frameCount + frames;
        }
        public void Focus(bool active)
        {
            focused = active || Application.isBatchMode;
            waitingForRelease = true;
            LeaveNeutral(2);
            if (!focused) SetCaptured(false);
        }
        public void Select(string newNode, string newStage, StoryProgress state, bool newVisit)
        {
            // Choosing the observation lens brings its two samples into the
            // work area. Keep the player's own angle between samples and on reload.
            bool enterComparison = node == "afterSip" && newNode == "cupLens";
            bool change = stage != newStage || newVisit || enterComparison;
            if (change)
            {
                yaw = pitch = 0;
                zoom = 1;
                holdingBearing = false;
                recentering = false;
                resetPose = true;
            }
            node = newNode;
            stage = newStage;
            if (newVisit && state != null && state.viewNode == newNode)
            {
                if (float.IsFinite(state.lookYaw)) yaw = Mathf.DeltaAngle(0, state.lookYaw);
                if (float.IsFinite(state.lookPitch)) pitch = Mathf.Clamp(state.lookPitch, -78, 78);
                if (float.IsFinite(state.lookZoom) && state.lookZoom>0) zoom=Mathf.Clamp(state.lookZoom,.76f,1.65f);
                if(state.hasViewBearing && float.IsFinite(state.lookBearing))
                {
                    heldBearing=Quaternion.Euler(0,state.lookBearing,0)*Vector3.forward;
                    holdingBearing=true;
                }
            }
        }
        public void Save(StoryProgress state)
        {
            if (state == null || state.node != node) return;
            state.viewNode = node;
            state.lookYaw = yaw;
            state.lookPitch = pitch;
            state.viewPointer = true;
            state.lookZoom=zoom;
            state.hasViewBearing=holdingBearing;
            state.lookBearing=Mathf.Atan2(heldBearing.x,heldBearing.z)*Mathf.Rad2Deg;
        }
        public void Tick(JourneyRuntime story, Keyboard k)
        {
            var mouse = Mouse.current;
            if (waitingForRelease && Time.frameCount > neutralUntil &&
                (mouse == null || (!mouse.leftButton.isPressed && !mouse.rightButton.isPressed)))
                waitingForRelease = false;
            bool playable = story.State != null && !story.Overlay && !story.TextFocus;
            if (focused && playable && k != null && k.homeKey.wasPressedThisFrame) recentering = true;
            bool wasDragging = captured;
            bool canDrag = focused && playable && !waitingForRelease && mouse != null;
            if (captured && (!canDrag || !mouse.rightButton.isPressed))
            {
                SetCaptured(false);
                // A left press made during observation must not finish as an item drop or click.
                if (mouse != null && mouse.leftButton.isPressed) waitingForRelease = true;
            }
            else if (!captured && canDrag && mouse.rightButton.wasPressedThisFrame &&
                     mouse.rightButton.isPressed && !mouse.leftButton.isPressed && Time.frameCount > neutralUntil)
            {
                dragStartPointer = mouse.position.ReadValue();
                SetCaptured(true);
            }
            if (!focused || !playable) return;
            Vector2 rotation = Vector2.zero;
            if (captured && wasDragging)
            {
                var pixels = mouse.delta.ReadValue();
                rotation = new Vector2(pixels.x, -pixels.y) * .15f;
                float wheel=mouse.scroll.ReadValue().y;
                if(Mathf.Abs(wheel)>.01f)
                {
                    zoom=Mathf.Clamp(zoom*Mathf.Exp(-Mathf.Clamp(wheel,-120,120)*.0018f),.76f,1.65f);
                    recentering=false;
                }
            }
            if (k != null && k.shiftKey.isPressed)
            {
                rotation += new Vector2((k.rightArrowKey.isPressed ? 1 : 0) - (k.leftArrowKey.isPressed ? 1 : 0),
                                        (k.downArrowKey.isPressed ? 1 : 0) - (k.upArrowKey.isPressed ? 1 : 0))
                            * (85 * Time.unscaledDeltaTime);
            }
            if (rotation.sqrMagnitude > .00001f)
            {
                if(!holdingBearing && !resetPose)
                {
                    heldBearing=Vector3.ProjectOnPlane(baseDirection,Vector3.up).normalized;
                    holdingBearing=heldBearing.sqrMagnitude>.9f;
                }
                recentering = false;
            }
            yaw = Mathf.DeltaAngle(0, yaw + rotation.x);
            pitch = Mathf.Clamp(pitch + rotation.y, -78, 78);
            if (recentering)
            {
                float step = 240 * Time.unscaledDeltaTime;
                yaw = Mathf.MoveTowardsAngle(yaw, 0, step);
                pitch = Mathf.MoveTowards(pitch, 0, step);
                zoom = Mathf.MoveTowards(zoom,1,2.7f*Time.unscaledDeltaTime);
                if (Mathf.Abs(Mathf.DeltaAngle(yaw, 0)) < .01f && Mathf.Abs(pitch) < .01f)
                { yaw = pitch = 0; if(Mathf.Abs(zoom-1)<.01f){zoom=1;holdingBearing=false;recentering=false;} }
            }
        }
        void SetCaptured(bool take)
        {
            bool restorePointer = captured && !take && focused;
            captured = take;
            if (Application.isBatchMode) return;
            // The OS can release the pointer on an application switch.
            var desired = take ? CursorLockMode.Locked : CursorLockMode.None;
            if (Cursor.lockState != desired) Cursor.lockState = desired;
            if (Cursor.visible == take) Cursor.visible = !take;
            if (restorePointer) Mouse.current?.WarpCursorPosition(dragStartPointer);
        }
        public void Pose(Vector3 recommendedEye, Vector3 subject, Vector3? walkingCentre, Vector3? workCentre, bool atExhibit)
        {
            var delta = recommendedEye - subject;
            if (delta.sqrMagnitude < .001f) return;
            float offset = Mathf.Max(Mathf.Abs(yaw),Mathf.Abs(pitch));
            float inspection = workCentre.HasValue ? Mathf.SmoothStep(0,1,Mathf.InverseLerp(4,35,offset)) : 0;
            if(inspection>0)
            {
                subject=Vector3.Lerp(subject,workCentre.Value,inspection);
                var horizontal=Vector3.ProjectOnPlane(delta,Vector3.up).normalized;
                var atEyeLevel=horizontal*1.90f+Vector3.up*.50f;
                delta=Vector3.Lerp(delta,atEyeLevel,inspection);
            }
            float t = resetPose ? 1 : 1 - Mathf.Exp(-10 * Time.unscaledDeltaTime);
            pivot = Vector3.Lerp(pivot, subject, t);
            baseDirection = resetPose ? delta.normalized : Vector3.Slerp(baseDirection, delta.normalized, t).normalized;
            distance = Mathf.Lerp(distance, delta.magnitude*zoom, t);
            resetPose = false;
            // The pitch limit applies to the complete camera angle, including sloped teaching shots.
            float elevation = Mathf.Asin(Mathf.Clamp(baseDirection.y,-1,1)) * Mathf.Rad2Deg;
            float up = Mathf.Clamp(elevation + pitch, -73, 79);
            Quaternion turn = Quaternion.Euler(0, yaw, 0);
            Vector3 flat = Vector3.ProjectOnPlane(baseDirection,Vector3.up).normalized;
            if (flat.sqrMagnitude < .001f) flat = Vector3.back;
            if (holdingBearing)
            {
                float hold = recentering ? Mathf.SmoothStep(0,1,Mathf.Clamp01(offset/30)) : 1;
                flat=Vector3.Slerp(flat,heldBearing,hold);
            }
            float radians = up * Mathf.Deg2Rad;
            Vector3 boom = turn * flat * Mathf.Cos(radians) + Vector3.up * Mathf.Sin(radians);
            Vector3 aim = pivot;
            if (walkingCentre.HasValue)
            {
                Vector3 centre = walkingCentre.Value;
                aim = centre + turn * (pivot - centre);
            }
            if(atExhibit)
            {
                // At an instrument the visitor stands on the public side of the table. Lean along
                // that edge to inspect it, then turn in place to see the room behind the visitor.
                float lateralAngle=50f*Mathf.Sin(yaw*Mathf.Deg2Rad);
                Vector3 front=Vector3.ProjectOnPlane(baseDirection,Vector3.up).normalized;
                float reach=Mathf.Min(distance,delta.magnitude+.10f)*Mathf.Cos(elevation*Mathf.Deg2Rad);
                Vector3 stand=pivot+Quaternion.Euler(0,lateralAngle,0)*front*reach;
                stand.y=pivot.y+delta.y;
                lens.transform.SetPositionAndRotation(stand,Quaternion.LookRotation(-boom,Vector3.up));
                return;
            }
            float length = distance;
            int count = Physics.SphereCastNonAlloc(aim, .095f, boom, hits, distance, Physics.AllLayers, QueryTriggerInteraction.Ignore);
            for (int i = 0; i < count; i++)
            {
                if (hits[i].collider.transform.IsChildOf(observer)) continue;
                length = Mathf.Min(length, Mathf.Max(.08f, hits[i].distance - .025f));
            }
            if (!walkingCentre.HasValue)
            {
                // A teaching shot can start against an instrument or a book. Leave its composed
                // close-up intact and introduce obstruction handling as the player leaves that angle.
                // Retain the verified recommended shot when the player's offset is zero.
                length = Mathf.Lerp(distance,length,Mathf.SmoothStep(0,1,offset / 12f));
            }
            var eye = aim + boom * length;
            lens.transform.SetPositionAndRotation(eye, Quaternion.LookRotation(-boom,Vector3.up));
        }
        public void Release() => SetCaptured(false);
    }
}

