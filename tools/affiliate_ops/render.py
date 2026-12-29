"""Render original review cards and silent video. Never submitted as UGC."""
import hashlib
import json
import subprocess
import textwrap
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

def render(result, output, video=True):
    root=Path(output);root.mkdir(parents=True,exist_ok=True)
    assets=[]
    font='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
    for draft in result['drafts']:
        folder=root/draft['campaign_id'];folder.mkdir(exist_ok=True)
        cards=[('RESEARCH DRAFT',draft['name']),('WHO IT IS FOR',result['audience']),
               ('BEFORE YOU BUY','Compare costs, suitability and seller terms. No personal results claimed.'),
               ('REVIEW REQUIRED','Ad / affiliate link: I may earn a commission. '+('Link and account checks pending.' if draft['blockers'] else 'Owner publication approval pending.'))]
        for i,(title,body) in enumerate(cards,1):
            im=Image.new('RGB',(720,1280),'#132533');d=ImageDraw.Draw(im)
            d.text((45,110),title,font=ImageFont.truetype(font,30),fill='#70dfc0')
            d.multiline_text((45,270),'\n'.join(textwrap.wrap(body,23)),font=ImageFont.truetype(font,42),fill='white',spacing=18)
            d.text((45,1160),'DRAFT — NOT PUBLISHED',font=ImageFont.truetype(font,25),fill='#70dfc0')
            path=folder/f'card-{i:02}.png';im.save(path)
            assets.append({'file':str(path.relative_to(root)),'sha256':hashlib.sha256(path.read_bytes()).hexdigest()})
        if video:
            target=folder/'review.mp4'
            subprocess.run(['ffmpeg','-y','-framerate','1/3','-i',str(folder/'card-%02d.png'),'-vf','fps=25,format=yuv420p','-c:v','libx264','-movflags','+faststart',str(target)],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,timeout=90)
            assets.append({'file':str(target.relative_to(root)),'sha256':hashlib.sha256(target.read_bytes()).hexdigest()})
    (root/'assets.json').write_text(json.dumps(assets,indent=2)+'\n')
    return assets
