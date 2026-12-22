"""Check the real catalog, local links, media inventory and generated README pages."""
import json, re, subprocess, sys
from pathlib import Path
from urllib.parse import unquote, urlsplit
from build_readmes import render, safe_folder

ROOT=Path(__file__).resolve().parents[1]
def main():
    data=json.loads((ROOT/'catalog.json').read_text(encoding='utf-8'));works=data['works']
    ids=[w['id'] for w in works]
    assert len(ids)==len(set(ids)), 'Duplicate work IDs.'
    dates=[(w['date']['year'],w['date']['month']) for w in works]
    assert dates==sorted(dates), 'Catalog must follow chronological order.'
    indexed=set();previews=[]
    for w in works:
        assert isinstance(w.get('description'),str) and w['description'].strip(), 'Missing work introduction.'
        assert isinstance(w.get('note'),str) and w['note'].strip(), 'Missing creation record.'
        if len(w['clips'])>1:assert all(c.get('description','').strip() for c in w['clips']), 'Missing clip introduction.'
        folder=safe_folder(w['folder'])
        assert folder.is_dir() and (folder/w['cover']).is_file(), w['id']
        if w.get('related'):assert w['related'] in ids
        for c in w['clips']:
            for field in ['file','poster','preview']:
                p=(folder/c[field]).resolve()
                assert p.is_relative_to(ROOT) and p.is_file(), str(p)
            video=folder/c['file'];assert video.stat().st_size==c['bytes'], str(video)
            assert video.stat().st_size<95*1048576, 'Video exceeds the archive file budget.'
            assert (folder/c['preview']).stat().st_size<5*1048576
            assert (folder/c['preview']).read_bytes()[:6] in (b'GIF87a',b'GIF89a')
            indexed.add(video.resolve());previews.append(folder/c['preview'])
    assert indexed=={p.resolve() for p in ROOT.rglob('*.mp4')}, 'Unindexed or missing video.'
    for md in ROOT.rglob('*.md'):
        if '.git' in md.parts:continue
        text=md.read_text(encoding='utf-8')
        targets=re.findall(r'\]\(([^)]+)\)',text)+re.findall(r'(?:src|href)="([^"]+)"',text)
        for target in targets:
            parsed=urlsplit(target)
            if parsed.scheme or parsed.netloc or not parsed.path:continue
            target_path=(md.parent/unquote(parsed.path)).resolve()
            assert target_path.is_relative_to(ROOT) and target_path.is_file(), (md,target)
        assert 'file:///' not in text and 'C:\\Users' not in text
    for p,expected in render(data).items():assert p.read_text(encoding='utf-8')==expected, str(p)
    for w in works:
        cg=w['clips']
        if w['id']=='animation-cg':assert [c['id'] for c in cg]==['opening','chapter-1','chapter-2','chapter-3','ending']
    print(json.dumps({'works':len(works),'videos':len(indexed),'previews':len(previews),'local_links':'ok','readmes':'in sync','video_MiB':round(sum(p.stat().st_size for p in indexed)/1048576,2),'preview_MiB':round(sum(p.stat().st_size for p in previews)/1048576,2)},ensure_ascii=False))
if __name__=='__main__':main()
