"""Arrange actual Blender renders beside untouched Civ I reference sprites."""
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT=Path(__file__).resolve().parents[2]
PREVIEW=ROOT/'ArtSource/Previews/Units'
MANIFEST=json.loads((ROOT/'ArtSource/Exports/Units/manifest.json').read_text())
ORDER=['Settlers','Militia','Phalanx','Legion','Cavalry','Chariot','Catapult','Diplomat','Caravan','Trireme']
units={r['name']:r for r in MANIFEST['units']}
FONT='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'


def font(size):return ImageFont.truetype(FONT,size)


def sheet(rear=False):
    width,height=2160,1220
    im=Image.new('RGB',(width,height),'#171e24');d=ImageDraw.Draw(im)
    d.text((32,24),'CIV I  /  РАННИЕ ЮНИТЫ',font=font(34),fill='#e8e7df')
    d.text((33,76),'Вид сзади · геометрия со всех сторон' if rear else 'Оригинальный спрайт → модель Blender · 10 реальных типов юнитов',font=font(18),fill='#a3b4ba')
    for idx,name in enumerate(ORDER):
        record=units[name];x=24+(idx%5)*427;y=124+(idx//5)*532
        d.rounded_rectangle((x,y,x+408,y+514),radius=10,fill='#202a32')
        render=Image.open(PREVIEW/(name+('-rear' if rear else '')+'.png')).convert('RGB')
        render=render.resize((400,400),Image.Resampling.LANCZOS)
        im.paste(render,(x+4,y+4))
        sprite=Image.open(ROOT/record['sprite']).convert('RGB').resize((80,80),Image.Resampling.NEAREST)
        im.paste(sprite,(x+14,y+418))
        d.text((x+108,y+419),record['label_ru'],font=font(23),fill='#e8e7df')
        d.text((x+108,y+454),name,font=font(16),fill='#a3b4ba')
        d.text((x+108,y+480),f"{record['triangles']:,} треуг. · ID {record['civ1_type_id']}",font=font(13),fill='#a3b4ba')
    d.text((32,1190),'Без скелетного рига · отдельные узлы ног, головы, колёс и вёсел · масштаб в метрах',font=font(14),fill='#a3b4ba')
    target=PREVIEW/('contact-sheet-rear.jpg' if rear else 'contact-sheet.jpg')
    im.save(target,quality=94,subsampling=0)
    print(target)


sheet();sheet(True)
