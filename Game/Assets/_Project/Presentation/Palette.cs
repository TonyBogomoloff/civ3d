using UnityEngine;
using Civ3D.Core;

namespace Civ3D.Presentation
{
    public static class Palette
    {
        public static Color Hex(string hex) { ColorUtility.TryParseHtmlString(hex,out var c);return c; }
        public static readonly Color Grass=Hex("#709030"), Plains=Hex("#BCB454"), Forest=Hex("#248000"),
            Hill=Hex("#84B854"), Mountain=Hex("#969485"), Water=Hex("#5448A0"), Sand=Hex("#D0D888"),
            Clay=Hex("#BD7851"), Shadow=Hex("#243940"), Accent=Hex("#F2C46E"), Fog=Hex("#24343C"),
            Sky=Hex("#AAC7CB"), Sun=Hex("#FFF0D6"), Equator=Hex("#A3B4B1"), Ink=Hex("#171E24"),
            Text=Hex("#E5E8E3"), Muted=Hex("#A3B4BA");
        public static Color Terrain(TerrainKind t) => t==TerrainKind.Ocean?Sand:t==TerrainKind.Grassland?Grass:
            t==TerrainKind.Plains?Plains:t==TerrainKind.Forest?Forest:t==TerrainKind.Hills?Hill:Mountain;
    }
}
