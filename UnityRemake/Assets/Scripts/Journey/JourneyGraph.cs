using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using UnityEngine;

namespace CaffeineJourney.Remake
{
    [Serializable] public class Pair { public string en, zh; public string Read(bool chinese) => chinese ? zh : en; }
    [Serializable] public class Clause { public string key, op, value; }
    [Serializable] public class Variant : Pair { public Clause[] when; }
    [Serializable] public class Mark { public string key, value; public Mark(string k, string v) { key=k; value=v; } }
    [Serializable] public class Transition { public Clause[] when; public string to, add; public Mark[] set; }
    [Serializable] public class StoryAction { public string id; public Variant[] label; public Transition[] routes; }
    [Serializable] public class Widget { public string type, key; public Variant[] label; public int step, initial, max; }
    [Serializable] public class Beat { public string id, room, shot; public Variant[] speaker, line, prop; public StoryAction[] actions; public Widget widget; }
    [Serializable] public class RouteStop { public string id; public Variant[] title, question; }
    [Serializable] public class RecordRow : Pair { public string kind, url, art; }
    [Serializable] public class RecordTab { public string id; public Pair title; public RecordRow[] rows; }
    [Serializable] public class Record { public string id, art, defaultTab; public Pair title, kicker; public RecordTab[] tabs; }
    [Serializable] public class Citation { public string id, url; public Pair label, type, why; }
    [Serializable] public class RecordTrigger { public string from, to, record; }
    [Serializable] public class CabinetGate { public Clause[] when; }
    [Serializable] public class ObjectHistory { public string record, source; public CabinetGate[] gates; public Pair date,note; }
    [Serializable] public class CabinetCase
    {
        public string id;
        public Pair group, impact, limit;
        public Variant[] name, account, chemistry;
        public ObjectHistory[] history;
    }
    [Serializable] public class JourneyGraph
    {
        public Beat[] nodes; public RouteStop[] stops; public Pair thesis;
        public Record[] records; public Citation[] sources; public RecordTrigger[] triggers; public CabinetCase[] cabinetCases;
        Dictionary<string, Beat> indexed;
        public void Initialize()
        {
            indexed = nodes.ToDictionary(n => n.id);
            foreach (var node in nodes)
            foreach (var action in node.actions ?? Array.Empty<StoryAction>())
            foreach (var route in action.routes ?? Array.Empty<Transition>())
                if (!indexed.ContainsKey(route.to)) throw new FormatException(node.id + "/" + action.id + " → " + route.to);
        }
        public Beat Find(string id)
        {
            if(id==null || nodes==null)return null;
            // Unity recreates non-serialized indexes when scripts are reloaded during an Editor play session.
            if(indexed==null)Initialize();
            return indexed.TryGetValue(id,out var result)?result:null;
        }
        public Record FindRecord(string id) => Array.Find(records, r => r.id == id);
        public static bool Matches(Clause[] guards, StoryProgress state)
        {
            if (guards == null) return true;
            foreach (var c in guards)
            {
                string v = state.Get(c.key);
                bool truth = v != "" && v != "false" && v != "0";
                bool ok;
                switch (c.op)
                {
                    case "eq": ok = v == c.value; break;
                    case "ne": ok = v != c.value; break;
                    case "truthy": ok = truth; break;
                    case "falsy": ok = !truth; break;
                    case "blank": ok = string.IsNullOrWhiteSpace(v); break;
                    case "nonblank": ok = !string.IsNullOrWhiteSpace(v); break;
                    case "aligned": ok = int.TryParse(v, out var angle) && angle % 360 == 0; break;
                    case "unaligned": ok = !int.TryParse(v, out var a) || a % 360 != 0; break;
                    default: throw new FormatException("Unsupported story condition: " + c.op);
                }
                if (!ok) return false;
            }
            return true;
        }
        public string Read(Variant[] lines, StoryProgress state)
        {
            var line = lines?.FirstOrDefault(v => Matches(v.when, state));
            string text=line?.Read(state.chinese) ?? "";
            return text=="{londonReplyText}" ? state.Get("londonReplyText").Trim() : text;
        }
    }
    [Serializable] public class StoryProgress
    {
        public int version = 1;
        public string viewNode;
        public float lookYaw, lookPitch, lookZoom, lookBearing;
        public bool viewPointer, hasViewBearing;
        public string mode, node, holding = "", pendingRecord = "", preparedJson = "";
        public bool chinese;
        public List<Mark> marks = new List<Mark>();
        public List<string> seen = new List<string>(), evidence = new List<string>(), records = new List<string>();
        public List<string> readRecords = new List<string>();
        public List<WalkBookmark> walk = new List<WalkBookmark>();
        public string Get(string k) => marks.Find(m => m.key == k)?.value ?? "";
        public int Number(string key, int fallback = 0) => int.TryParse(Get(key), NumberStyles.Integer, CultureInfo.InvariantCulture, out int n) ? n : fallback;
        public void Set(string key, string value)
        {
            var item = marks.Find(e => e.key == key);
            if (item == null) marks.Add(new Mark(key, value)); else item.value = value;
        }
        public static StoryProgress Fresh(string mode, bool chinese)
        {
            var s = new StoryProgress { mode=mode, node=mode=="kyoto" ? "kyotoArrival" : "molecule", chinese=chinese };
            s.seen.Add(s.node);
            return s;
        }
        public static void AddOnce(List<string> list,string item)
        {
            if (!string.IsNullOrEmpty(item) && !list.Contains(item)) list.Add(item);
        }
        public bool IsValid(JourneyGraph g, string slot) => version==1 && mode==slot && g.Find(node)!=null &&
            marks != null && marks.All(m=>m!=null && !string.IsNullOrEmpty(m.key)) && seen!=null && evidence!=null && records!=null;
    }
}
