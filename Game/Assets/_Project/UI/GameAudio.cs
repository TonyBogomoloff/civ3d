using System;
using System.Collections.Generic;
using UnityEngine;

namespace Civ3D.UI
{
    public sealed class GameAudio:MonoBehaviour
    {
        public float Gain {get;private set;}
        AudioSource effects,ambient;readonly Dictionary<string,AudioClip> clips=new Dictionary<string,AudioClip>();
        void Awake()
        {
            Gain=PlayerPrefs.GetFloat("sound",.45f);effects=gameObject.AddComponent<AudioSource>();effects.playOnAwake=false;
            ambient=gameObject.AddComponent<AudioSource>();ambient.loop=true;ambient.playOnAwake=false;
            clips["click"]=Tone("Click",.07f,new[]{620f});clips["turn"]=Tone("New turn",.22f,new[]{392f,523.25f});
            clips["milestone"]=Tone("Settlement",.72f,new[]{392f,493.88f,587.33f,783.99f});
            var noise=new float[22050*6];var rng=new System.Random(1991);float value=0;
            for(int i=0;i<noise.Length;i++){value=(value+(float)(rng.NextDouble()*2-1)*.025f)/1.025f;noise[i]=value*Mathf.Sin(Mathf.PI*i/(noise.Length-1));}
            var bed=AudioClip.Create("Island wind",noise.Length,1,22050,false);bed.SetData(noise,0);clips["ambient"]=bed;ambient.clip=bed;SetGain(Gain);ambient.Play();
        }
        AudioClip Tone(string name,float seconds,float[] notes)
        {
            const int rate=22050;var samples=new float[(int)(rate*seconds)];
            for(int i=0;i<samples.Length;i++)
            {
                float t=(float)i/rate;int n=Mathf.Min(notes.Length-1,(int)(t/seconds*notes.Length));float local=t-n*seconds/notes.Length;
                float edge=Mathf.Min(1,local/.005f)*Mathf.Min(1,(seconds-t)/.008f);
                samples[i]=(Mathf.Sin(t*notes[n]*2*Mathf.PI)+.18f*Mathf.Sin(t*notes[n]*4*Mathf.PI))*.2f*Mathf.Exp(-local*10)*edge;
            }
            var clip=AudioClip.Create(name,samples.Length,1,rate,false);clip.SetData(samples,0);return clip;
        }
        public void SetGain(float value){Gain=Mathf.Clamp01(value);if(effects!=null)effects.volume=Gain;if(ambient!=null)ambient.volume=Gain*.12f;PlayerPrefs.SetFloat("sound",Gain);}
        public void Play(string id){if(effects!=null&&clips.TryGetValue(id,out var clip))effects.PlayOneShot(clip);}
        void OnDestroy(){foreach(var clip in clips.Values)Destroy(clip);}
    }
}
