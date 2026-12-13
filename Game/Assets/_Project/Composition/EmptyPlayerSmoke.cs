using System;
using System.Collections;
using System.IO;
using UnityEngine;

namespace Civ3D
{
    // An isolated empty scene proves the installed Linux toolchain before gameplay acceptance.
    public sealed class EmptyPlayerSmoke:MonoBehaviour
    {
        IEnumerator Start()
        {
            if(GameBootstrap.Argument("--verify-poc")!="smoke")yield break;
            string output=GameBootstrap.Argument("--verification-output");Directory.CreateDirectory(output);
            for(int i=0;i<10;i++)yield return null;
            yield return new WaitForEndOfFrame();
            var frame=ScreenCapture.CaptureScreenshotAsTexture();string screenshot=Path.Combine(output,"M0-empty-player.png");
            File.WriteAllBytes(screenshot,frame.EncodeToPNG());Destroy(frame);
            var receipt=new PlayerAcceptance.Receipt{phase="smoke",build="0.1.0",utc=DateTime.UtcNow.ToString("o"),
                cpu=SystemInfo.processorType,gpu=SystemInfo.graphicsDeviceName,resolution=Screen.width+"×"+Screen.height,
                passed=Screen.width==1920&&Screen.height==1080};
            receipt.checks.Add("Empty Linux Player starts and renders at 1920×1080");receipt.screenshots.Add(screenshot);
            File.WriteAllText(Path.Combine(output,"smoke-receipt.json"),JsonUtility.ToJson(receipt,true));
            Application.Quit(receipt.passed?0:1);
        }
    }
}
