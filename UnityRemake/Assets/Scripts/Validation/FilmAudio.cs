using System;
using System.IO;
using System.Text;
using System.Diagnostics;
using UnityEngine;

namespace CaffeineJourney.Remake.Validation
{
    // On an AudioListener this filter receives only the player's own post-mix signal.
    public sealed class FilmAudio:MonoBehaviour
    {
        readonly object gate=new object();
        readonly MemoryStream pcm=new MemoryStream();
        Stopwatch clock;
        int rate,channels;
        bool armed;
        byte[] block;
        public void Begin()
        {
            lock(gate){rate=AudioSettings.outputSampleRate;clock=Stopwatch.StartNew();armed=true;}
        }
        void OnAudioFilterRead(float[] data,int channelCount)
        {
            lock(gate){
                if(!armed||channelCount<=0||rate<=0)return;
                if(channels==0){
                    channels=channelCount;
                    int pad=Math.Max(0,(int)(clock.Elapsed.TotalSeconds*rate)-data.Length/channels);
                    if(pad>0)pcm.SetLength(2L*pad*channels);
                    pcm.Position=pcm.Length;
                }
                if(block==null||block.Length!=data.Length*2)block=new byte[data.Length*2];
                for(int i=0;i<data.Length;i++){
                    int value=(int)(Math.Min(1,Math.Max(-1,data[i]))*32767f);
                    block[2*i]=(byte)value;block[2*i+1]=(byte)(value>>8);
                }
                pcm.Write(block,0,block.Length);
            }
        }
        public void Finish(string path)
        {
            lock(gate){
                armed=false;
                if(channels==0||pcm.Length==0)return;
                using(var file=File.Create(path))
                using(var wav=new BinaryWriter(file,Encoding.ASCII)){
                    wav.Write(Encoding.ASCII.GetBytes("RIFF"));wav.Write((int)pcm.Length+36);wav.Write(Encoding.ASCII.GetBytes("WAVEfmt "));
                    wav.Write(16);wav.Write((short)1);wav.Write((short)channels);wav.Write(rate);wav.Write(rate*channels*2);
                    wav.Write((short)(channels*2));wav.Write((short)16);wav.Write(Encoding.ASCII.GetBytes("data"));
                    wav.Write((int)pcm.Length);pcm.Position=0;pcm.CopyTo(file);
                }
                pcm.Dispose();
            }
        }
    }
}

