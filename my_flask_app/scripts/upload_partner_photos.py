"""
Put partners' photos in Supabase Storage (see app/game/partners.py) and note their codes in partners.json.

    PYTHONPATH=. ../.venv/bin/python scripts/upload_partner_photos.py FOLDER [--upload] [key ...]

FOLDER holds <key>-profile, <key>-1, <key>-2 and <key>-3 (.png or .jpg), already free of brand names. crops.json in
it gives each profile photo's square round the face: {"amani": [left, top, size]}. Without --upload it only
writes the resized copies to FOLDER/out, to look at first. People who already have photos are skipped unless named.
Players see them once the server is deployed with the new partners.json.
"""
import json
import secrets
import sys
from io import BytesIO
from pathlib import Path

from PIL import Image

LIST = Path(__file__).parent.parent / 'app' / 'game' / 'partners.json'
SHOTS = ['profile', '1', '2', '3']
FULL, SMALL, SMALL_FACE = (864, 1152), (420, 560), (288, 288)


def jpeg(im, size, quality):
    im = im.copy()
    im.thumbnail(size, Image.LANCZOS)   # never enlarged; saving afresh also drops anything hidden in the file
    out = BytesIO()
    im.save(out, 'JPEG', quality=quality, optimize=True, progressive=True)
    return out.getvalue()


def copies(folder, key, crops):
    """[(shot, full, small)], or None when a photo is missing."""
    found = [next((p for ext in ('png', 'jpg') if (p := folder / f'{key}-{s}.{ext}').exists()), None) for s in SHOTS]
    if None in found:
        return None
    out = []
    for shot, path in zip(SHOTS, found):
        im = Image.open(path).convert('RGB')
        if shot == 'profile':
            left, top, side = crops[key]
            im = im.crop((left, top, left + side, top + side))
        out.append((shot, jpeg(im, FULL, 86), jpeg(im, SMALL_FACE if shot == 'profile' else SMALL, 82)))
    return out


def main():
    args = [a for a in sys.argv[1:] if a != '--upload']
    upload, folder, named = '--upload' in sys.argv, Path(args[0]), args[1:]
    people = json.loads(LIST.read_text(encoding='utf-8'))
    crops = json.loads((folder / 'crops.json').read_text())
    if upload:
        from app import create_app, supabase as _  # noqa: F401
        create_app()
        from app import supabase
        bucket = supabase.storage.from_('avatars')
    for p in people:
        key = p['key']
        if named and key not in named or not named and p.get('photos'):
            continue
        made = copies(folder, key, crops)
        if not made:
            if named:
                print(f'{key}: a photo is missing')
            continue
        codes = [secrets.token_hex(8) for _ in SHOTS]
        for (shot, full, small), code in zip(made, codes):
            for body, end in ((full, ''), (small, '-sm')):
                if upload:
                    bucket.upload(f'partners/{key}-{shot}-{code}{end}.jpg', body,
                                  {'content-type': 'image/jpeg', 'cache-control': '31536000', 'upsert': 'false'})
                else:
                    (folder / 'out').mkdir(exist_ok=True)
                    (folder / 'out' / f'{key}-{shot}{end}.jpg').write_bytes(body)
        if upload:
            p['photos'] = codes   # saved after each person, so a failure halfway loses nobody
            LIST.write_text(json.dumps(people, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
        print(f"{key}: {'uploaded' if upload else 'ready'}, {sum(len(f) + len(s) for _, f, s in made) // 1024} KB")


if __name__ == '__main__':
    main()
