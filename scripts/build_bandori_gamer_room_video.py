#!/usr/bin/env python3
"""Build a BandoriPet gamer-room showcase video with multi-voice dialogue."""
from __future__ import annotations

import json
import math
import os
import shutil
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[1]
DROP = Path('/opt/data/drops/bandori_pet_rev')
AUDIO = DROP / 'audio'
FRAMES = Path('/tmp/bandori_pet_rev_frames')
OUT = DROP / 'bandori_pet_rev_gamer_room_multivoice_720p.mp4'
SILENT = DROP / 'bandori_pet_rev_gamer_room_silent.mp4'
MIXED = DROP / 'bandori_pet_rev_gamer_room_mix.wav'
MANIFEST = DROP / 'bandori_pet_rev_gamer_room_manifest.json'
W, H, FPS, DURATION = 1280, 720, 24, 36

PALETTE = {
    'bg': (5, 7, 18),
    'panel': (16, 20, 45),
    'cyan': (0, 245, 255),
    'pink': (255, 60, 180),
    'gold': (255, 210, 80),
    'green': (50, 255, 150),
    'white': (235, 245, 255),
    'dim': (135, 150, 185),
}


def font(size: int, bold: bool = False):
    candidates = [
        '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf' if bold else '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',
        '/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf' if bold else '/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf',
    ]
    for p in candidates:
        if Path(p).exists():
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()

F_TITLE = font(44, True)
F_BIG = font(32, True)
F_MED = font(24, True)
F_SMALL = font(18)
F_TINY = font(14)


def latest_host_wav() -> Path:
    dirs = sorted(Path('/opt/data/drops').glob('mindexpander_qwen3_phone_node_smoke_*'), key=lambda p: p.stat().st_mtime, reverse=True)
    for d in dirs:
        wav = d / 'mindexpander_qwen3_phone_node_smoke.wav'
        if wav.exists():
            return wav
    raise FileNotFoundError('No MindExpander Qwen3 host wav found')


def fit_image(path: Path, size=(660, 358)) -> Image.Image:
    im = Image.open(path).convert('RGB')
    im.thumbnail(size, Image.Resampling.LANCZOS)
    canvas = Image.new('RGB', size, (12, 14, 30))
    canvas.paste(im, ((size[0]-im.width)//2, (size[1]-im.height)//2))
    return canvas


def load_logos():
    logos=[]
    for p in sorted((ROOT/'band_logo').glob('*.png')):
        try:
            im=Image.open(p).convert('RGBA')
            im.thumbnail((140, 56), Image.Resampling.LANCZOS)
            logos.append((p.stem, im.copy()))
        except Exception:
            pass
    return logos

EXAMPLE = fit_image(ROOT/'example.png') if (ROOT/'example.png').exists() else None
LOGOS = load_logos()


def glow_line(draw, xy, fill, width=2):
    draw.line(xy, fill=tuple(min(255, c//2+40) for c in fill), width=width+4)
    draw.line(xy, fill=fill, width=width)


def draw_room(draw: ImageDraw.ImageDraw, t: float, angle_name: str):
    # Neon grid wall/floor
    for y in range(70, H, 44):
        alpha = int(45 + 20*math.sin(t*2 + y*.03))
        draw.line([(0,y),(W,y)], fill=(12, 35, 70+alpha//2), width=1)
    van_x = W//2 + int(40*math.sin(t*.4))
    for x in range(-200, W+220, 70):
        glow_line(draw, [(van_x, 350), (x, H)], PALETTE['cyan'], 1)
    draw.rectangle([0, 590, W, H], fill=(8, 9, 24))
    for x in range(0, W, 60):
        draw.line([(x,590),(x+160,H)], fill=(24,28,70), width=1)
    # LED strip
    col = PALETTE['pink'] if int(t*2)%2 else PALETTE['cyan']
    draw.rounded_rectangle([40,35,W-40,58], radius=10, fill=(16,18,38), outline=col, width=2)
    draw.text((60,34), 'BANDORI PET REV // MODAL SANDBOX // GAMER ROOM CAMERA RIG', fill=PALETTE['white'], font=F_TINY)
    draw.text((W-330,34), angle_name.upper(), fill=PALETTE['gold'], font=F_TINY)


def draw_monitor(base: Image.Image, draw: ImageDraw.ImageDraw, t: float, x: int, y: int, scale: float=1.0):
    mw, mh = int(720*scale), int(420*scale)
    draw.rounded_rectangle([x-18,y-18,x+mw+18,y+mh+24], radius=26, fill=(5,6,18), outline=PALETTE['cyan'], width=3)
    draw.rounded_rectangle([x,y,x+mw,y+mh], radius=18, fill=(0,0,0), outline=(50,70,110), width=2)
    if EXAMPLE:
        im = EXAMPLE.resize((mw-36, mh-60), Image.Resampling.LANCZOS)
        # VHS-ish pulse
        im = ImageEnhance.Color(im).enhance(1.1 + .08*math.sin(t*3))
        base.paste(im, (x+18, y+30))
    for yy in range(y+35, y+mh-20, 6):
        draw.line([(x+18, yy), (x+mw-18, yy)], fill=(0,0,0), width=1)
    draw.text((x+22,y+8), 'LIVE2D DESKTOP PET PREVIEW', fill=PALETTE['green'], font=F_TINY)
    draw.text((x+mw-210,y+8), 'HEADLESS LAYER: PASS', fill=PALETTE['gold'], font=F_TINY)
    # stand
    draw.rectangle([x+mw//2-32,y+mh+24,x+mw//2+32,y+mh+86], fill=(30,34,60))
    draw.rounded_rectangle([x+mw//2-120,y+mh+82,x+mw//2+120,y+mh+104], radius=12, fill=(18,21,45))


def draw_pet(draw, cx, cy, color, name, t, mood='chill'):
    bob = math.sin(t*3 + cx*.01)*7
    cy = cy + bob
    # chibi blob body (not claiming exact copyrighted character art)
    draw.ellipse([cx-44,cy-72,cx+44,cy+26], fill=color, outline=PALETTE['white'], width=2)
    draw.ellipse([cx-32,cy-102,cx+32,cy-42], fill=tuple(min(255,int(c*1.15)) for c in color), outline=PALETTE['white'], width=2)
    draw.polygon([(cx-34,cy-80),(cx-58,cy-122),(cx-12,cy-94)], fill=color, outline=PALETTE['white'])
    draw.polygon([(cx+34,cy-80),(cx+58,cy-122),(cx+12,cy-94)], fill=color, outline=PALETTE['white'])
    draw.ellipse([cx-17,cy-77,cx-9,cy-69], fill=(0,0,0))
    draw.ellipse([cx+9,cy-77,cx+17,cy-69], fill=(0,0,0))
    draw.arc([cx-14,cy-68,cx+14,cy-52], 0, 180, fill=(0,0,0), width=2)
    draw.text((cx-54, cy+30), name, fill=PALETTE['white'], font=F_TINY)
    draw.text((cx-42, cy+48), mood, fill=PALETTE['dim'], font=F_TINY)


def draw_dialogue(draw, t):
    lines = [
        (1.0, 17.2, 'MIND EXPANDER', 'Bandori Pet is in the sandbox. The desktop-pet crew is posted up in the gamer room.', PALETTE['cyan']),
        (18.0, 24.5, 'ARIA CAM', 'Guarding the snack table. Definitely a normal rehearsal.', PALETTE['pink']),
        (25.0, 33.0, 'QUEST VOICE', 'Hydrate the operator. Do not let the pets discover root access.', PALETTE['gold']),
        (33.0, 36.0, 'SYSTEM', 'Modal smoke: PASS. DramaBox LoRA: TRAINED.', PALETTE['green']),
    ]
    active = None
    for a,b,s,text,c in lines:
        if a <= t <= b:
            active=(s,text,c); break
    if active:
        s,text,c=active
        draw.rounded_rectangle([80, 610, 1200, 695], radius=20, fill=(5,7,18), outline=c, width=3)
        draw.text((105, 622), s, fill=c, font=F_MED)
        draw.text((105, 655), text, fill=PALETTE['white'], font=F_SMALL)


def make_frame(i: int):
    t = i / FPS
    # Different gamer angles
    angle_idx = int(t // 6) % 6
    angle_names = ['couch cam', 'monitor cam', 'desk-corner cam', 'wide room cam', 'side quest cam', 'final stream cam']
    img = Image.new('RGB', (W,H), PALETTE['bg'])
    draw = ImageDraw.Draw(img)
    draw_room(draw, t, angle_names[angle_idx])
    # Camera transforms are represented by shifting/zooming key objects
    if angle_idx in (1,5):
        mon_x, mon_y, scale = 250, 118, 1.06
        pet_y=538
    elif angle_idx == 2:
        mon_x, mon_y, scale = 108, 150, .92
        pet_y=548
    elif angle_idx == 3:
        mon_x, mon_y, scale = 300, 150, .78
        pet_y=560
    else:
        mon_x, mon_y, scale = 210, 130, .95
        pet_y=548
    draw_monitor(img, draw, t, mon_x, mon_y, scale)
    # Couch
    draw.rounded_rectangle([90, 500, 1190, 650], radius=36, fill=(24,18,44), outline=(80,50,130), width=3)
    draw.rectangle([140, 545, 1140, 648], fill=(34,23,58))
    # Pets/chilling characters
    draw_pet(draw, 185, pet_y, (246,84,144), 'Kasumi-ish', t, 'spark mode')
    draw_pet(draw, 320, pet_y+8, (105,175,255), 'Yukina-ish', t+0.8, 'cooldown')
    draw_pet(draw, 980, pet_y+4, (185,100,255), 'Moca-ish', t+1.6, 'snack guard')
    draw_pet(draw, 1110, pet_y+12, (255,200,75), 'Quest Bot', t+2.2, 'root? no')
    # Floating band logos on back wall
    for idx,(name,logo) in enumerate(LOGOS[:6]):
        lx = 85 + idx*185
        ly = 82 + int(8*math.sin(t*1.7+idx))
        badge = Image.new('RGBA', (160,70), (0,0,0,0))
        bd = ImageDraw.Draw(badge)
        bd.rounded_rectangle([0,0,159,69], radius=15, fill=(12,15,36,185), outline=(*PALETTE['pink'],255), width=2)
        badge.alpha_composite(logo, ((160-logo.width)//2, (70-logo.height)//2))
        img.paste(badge, (lx,ly), badge)
    # Big title / status overlays
    if t < 5.5:
        draw.text((70,95), 'BANDORI PET REV', fill=PALETTE['white'], font=F_TITLE)
        draw.text((72,145), 'forked • sandboxed • gamer-room video cut', fill=PALETTE['cyan'], font=F_BIG)
    if 8 <= t < 14:
        draw.rounded_rectangle([62, 204, 390, 356], radius=18, fill=(8,10,28), outline=PALETTE['green'], width=2)
        for n,txt in enumerate(['GitHub fork: OK','Modal deps: OK','Offscreen Qt: OK','Live2D models: external gate']):
            draw.text((85, 225+n*30), '✓ ' + txt if n<3 else '• ' + txt, fill=PALETTE['green'] if n<3 else PALETTE['gold'], font=F_SMALL)
    if 28 <= t:
        draw.text((395, 92), 'NEXT: mount model pack for full Live2D runtime', fill=PALETTE['gold'], font=F_MED)
    # camera frame corners
    pulse = int(120 + 80*math.sin(t*4))
    c=(0,pulse,255)
    for x,y,sx,sy in [(24,24,1,1),(W-24,24,-1,1),(24,H-24,1,-1),(W-24,H-24,-1,-1)]:
        draw.line([(x,y),(x+sx*70,y)], fill=c, width=3)
        draw.line([(x,y),(x,y+sy*46)], fill=c, width=3)
    draw_dialogue(draw,t)
    return img


def run(cmd):
    print('+', ' '.join(map(str, cmd)))
    subprocess.run([str(x) for x in cmd], check=True)


def main():
    DROP.mkdir(parents=True, exist_ok=True)
    if FRAMES.exists(): shutil.rmtree(FRAMES)
    FRAMES.mkdir(parents=True)
    host = latest_host_wav()
    aria = AUDIO/'aria_side.mp3'
    chris = AUDIO/'chris_side.mp3'
    if not aria.exists() or not chris.exists():
        raise FileNotFoundError('Side voice MP3s missing')
    total_frames = DURATION*FPS
    for i in range(total_frames):
        make_frame(i).save(FRAMES/f'frame_{i:05d}.jpg', quality=88)
        if i % 120 == 0: print('frame', i, '/', total_frames, flush=True)
    run(['ffmpeg','-y','-hide_banner','-loglevel','warning','-framerate',str(FPS),'-i',str(FRAMES/'frame_%05d.jpg'),'-c:v','libx264','-preset','fast','-crf','24','-pix_fmt','yuv420p',str(SILENT)])
    # Mix host + two side voices + a low synth bed. Delay in ms.
    filter_complex = (
        '[1:a]adelay=1000|1000,volume=1.35[a1];'
        '[2:a]adelay=18200|18200,volume=0.95[a2];'
        '[3:a]adelay=25200|25200,volume=0.95[a3];'
        'sine=frequency=55:duration=36,volume=0.025[bed1];'
        'sine=frequency=110:duration=36,volume=0.015[bed2];'
        '[a1][a2][a3][bed1][bed2]amix=inputs=5:duration=longest:normalize=0,'
        'loudnorm=I=-17:TP=-2.5:LRA=9,alimiter=limit=0.93[mix]'
    )
    run(['ffmpeg','-y','-hide_banner','-loglevel','warning','-i',str(SILENT),'-i',str(host),'-i',str(aria),'-i',str(chris),'-filter_complex',filter_complex,'-map','[mix]','-ar','48000','-ac','2',str(MIXED)])
    run(['ffmpeg','-y','-hide_banner','-loglevel','warning','-i',str(SILENT),'-i',str(MIXED),'-c:v','copy','-c:a','aac','-b:a','128k','-shortest','-movflags','+faststart',str(OUT)])
    manifest = {
        'ok': True,
        'video': str(OUT),
        'silent_video': str(SILENT),
        'mixed_audio': str(MIXED),
        'host_voice': str(host),
        'host_voice_source': 'TheMindExpansionNetwork/qwen3-tts-mindexpander-full-dataset-v2 via Modal qwen3_main_voice_phone_node_smoke.py',
        'side_voices': [str(aria), str(chris)],
        'duration_seconds': DURATION,
        'fps': FPS,
        'resolution': [W,H],
        'repo': 'TheMindExpansionNetwork/BANDORI-PET-REV',
        'style': 'neon gamer room, multiple camera-angle overlays, BandoriPet desktop-pet showcase',
    }
    MANIFEST.write_text(json.dumps(manifest, indent=2), encoding='utf-8')
    print(json.dumps(manifest, indent=2), flush=True)

if __name__ == '__main__':
    main()
