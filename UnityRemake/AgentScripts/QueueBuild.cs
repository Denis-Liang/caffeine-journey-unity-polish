public static class QueueBuild {
    public static string Go() { string ticket=@"C:\Users\16776\Documents\ChatGPT\CaffeineJourney-UnityPolish\build-ticket.txt";
        System.IO.File.Delete(ticket);
        UnityEditor.EditorApplication.delayCall += () => {
            try { CaffeineJourney.Production.JourneyProduction.BuildWindows(); System.IO.File.WriteAllText(ticket, "ok"); }
            catch (System.Exception e) { System.IO.File.WriteAllText(ticket, e.ToString()); UnityEngine.Debug.LogException(e); }
        };
        return "queued";
    }
}

