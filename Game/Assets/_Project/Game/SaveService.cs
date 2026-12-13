using System;
using System.IO;
using System.Security.Cryptography;
using System.Text;
using Civ3D.Core;
using UnityEngine;

namespace Civ3D.Game
{
    [Serializable] public sealed class CameraSnapshot
    {
        public float targetX=204,targetZ=204,distance=175,yaw=32,pitch=52;
        public int unitId=1,cityId,tileX=7,tileY=8;
    }
    [Serializable] public sealed class SaveDocument
    {
        public int schema=1;
        public string build,checksum;
        public GameState state;
        public CameraSnapshot view;
    }
    public sealed class SaveService
    {
        public readonly string Path;
        public string BackupPath => Path+".bak";
        public bool Exists => File.Exists(Path)||File.Exists(BackupPath);
        public SaveService(string directory){Path=System.IO.Path.Combine(directory,"campaign.save.json");}
        static string Digest(SaveDocument doc)
        {
            using(var sha=SHA256.Create())return Convert.ToBase64String(sha.ComputeHash(Encoding.UTF8.GetBytes(JsonUtility.ToJson(doc.state)+JsonUtility.ToJson(doc.view))));
        }
        public static SaveDocument Decode(string json)
        {
            if(string.IsNullOrEmpty(json)||json.Length>4*1024*1024)throw new InvalidDataException("Пустое или слишком большое сохранение.");
            SaveDocument doc;
            try{doc=JsonUtility.FromJson<SaveDocument>(json);}catch(Exception e){throw new InvalidDataException("JSON сохранения повреждён.",e);}
            if(doc==null||doc.schema!=1)throw new InvalidDataException("Эта версия сохранения не поддерживается.");
            string error=Simulation.Validate(doc.state);if(error!=null)throw new InvalidDataException(error);
            var v=doc.view;
            if(v==null||!Finite(v.targetX)||!Finite(v.targetZ)||!Finite(v.yaw)||!Finite(v.pitch)||!Finite(v.distance)
                ||v.distance<35||v.distance>650||v.pitch<25||v.pitch>80||!doc.state.Contains(v.tileX,v.tileY)
                ||v.targetX<0||v.targetX>doc.state.width*24||v.targetZ<0||v.targetZ>doc.state.height*24)
                throw new InvalidDataException("Данные камеры повреждены.");
            if(doc.checksum!=Digest(doc))throw new InvalidDataException("Контрольная сумма сохранения не совпадает.");
            return doc;
        }
        static bool Finite(float f)=>!float.IsNaN(f)&&!float.IsInfinity(f);
        public void Save(GameState state,CameraSnapshot view,string build)
        {
            string error=Simulation.Validate(state);if(error!=null)throw new InvalidDataException(error);
            var doc=new SaveDocument{state=state,view=view,build=build};doc.checksum=Digest(doc);
            string json=JsonUtility.ToJson(doc,true);Decode(json);
            Directory.CreateDirectory(System.IO.Path.GetDirectoryName(Path));
            string temp=Path+".tmp";
            using(var stream=new FileStream(temp,FileMode.Create,FileAccess.Write,FileShare.None))
            {byte[] bytes=Encoding.UTF8.GetBytes(json);stream.Write(bytes,0,bytes.Length);stream.Flush(true);}
            Decode(File.ReadAllText(temp));
            if(File.Exists(Path))
            {
                bool oldValid=true;try{Read(Path);}catch{oldValid=false;}
                if(oldValid)File.Replace(temp,Path,BackupPath,true);
                else{File.Move(Path,Path+".corrupt-"+DateTime.UtcNow.Ticks);File.Move(temp,Path);}
            }
            else File.Move(temp,Path);
        }
        SaveDocument Read(string path)
        {
            if(new FileInfo(path).Length>4*1024*1024)throw new InvalidDataException("Сохранение слишком велико.");
            return Decode(File.ReadAllText(path));
        }
        public SaveDocument Load(out string warning)
        {
            warning=null;
            try{return Read(Path);}
            catch(Exception first)when(first is InvalidDataException||first is IOException||first is ArgumentException||first is UnauthorizedAccessException)
            {
                if(!File.Exists(BackupPath))throw new InvalidDataException("Не удалось загрузить: "+first.Message,first);
                try{var doc=Read(BackupPath);warning="Основной файл повреждён. Загружена резервная копия; исходные файлы сохранены.";return doc;}
                catch(Exception second){throw new InvalidDataException("Основное сохранение и резервная копия недоступны. Файлы не изменены.",second);}
            }
        }
    }
}
