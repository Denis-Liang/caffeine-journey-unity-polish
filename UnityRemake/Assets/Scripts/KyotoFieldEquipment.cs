using UnityEngine;

namespace CaffeineJourney.World
{
    // The eaves and roadside choices use the same portable boiling and storage equipment.
    public sealed class KyotoFieldEquipment : MonoBehaviour
    {
        [SerializeField] Transform equipment;
        [SerializeField] Transform clearance;
        [SerializeField] Transform service;

        public void Configure(Transform model, Transform physicalBounds)
        {
            equipment = model;
            clearance = physicalBounds;
        }

        public void BindService(Transform station)
        {
            service = station;
#if UNITY_EDITOR
            if (!Application.isPlaying)
                UnityEditor.PrefabUtility.RecordPrefabInstancePropertyModifications(this);
#endif
        }

        void LateUpdate()
        {
            if (!service || !equipment || !clearance) return;
            equipment.position = service.position;
            clearance.position = service.position;
        }
    }
}
