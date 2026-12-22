"""Build the GitHub-only portfolio from catalog.json. No external packages required."""
import argparse, html, json
from pathlib import Path
from urllib.parse import quote

ROOT=Path(__file__).resolve().parents[1]
def url(path):return quote(str(path),safe='/.-')
def clock(value):
    value=int(value)
    return f'{value//60:02d}:{value%60:02d}'
def filesize(value):return f'{value/1048576:.1f} MiB'
def cell(text):return str(text).replace('|','\\|').replace('\n','<br>')
def safe_folder(value):
    folder=(ROOT/value).resolve()
    if not folder.is_relative_to(ROOT):raise ValueError('Folder escapes repository: '+value)
    return folder
def foldout(preview,title,seconds=4):
    return f'<details>\n<summary>展开 {seconds:g} 秒动态预览（静音）</summary>\n\n<img src="{url(preview)}" width="480" alt="{html.escape(title)}的静音动态预览">\n\n</details>\n'
def image(file,title,width=720,href=None):
    tag=f'<img src="{url(file)}" width="{width}" alt="{html.escape(title)}封面">'
    if href:tag=f'<a href="{url(href)}">{tag}</a>'
    return tag+'\n'
def download(clip,prefix=''):
    return f'[下载完整视频 · {clock(clip["duration_seconds"])} · {filesize(clip["bytes"])}]({url(prefix+clip["file"])}?raw=1)'

def render(data):
    works=data['works'];by_id={w['id']:w for w in works};result={}
    head='<!-- Generated from catalog.json. Run python scripts/build_readmes.py after editing the catalog. -->\n\n'
    home=head+'# 视频作品与创作记录\n\nAIGC 视频作品，按创作时间从早到晚排列。\n\n'
    home+=f'**{len(works)} 次创作 · {sum(len(w["clips"]) for w in works)} 段视频 · 2026 年 9 月起**\n\n'
    months=list(dict.fromkeys((w['date']['year'],w['date']['month']) for w in works))
    home+=' · '.join(f'[{year}.{month:02d}](#{year}-年-{month}-月)' for year,month in months)
    latest=works[-1];home+=f' · [最近作品：{latest["title"]}]({url(latest["folder"])}/README.md)\n\n'
    home+='点击封面查看介绍与制作记录；动态预览为短片段静音动图，完整视频可下载。历史日期为回溯估计。\n'
    for year,month in months:
        home+=f'\n## {year} 年 {month} 月\n'
        for w in works:
            if (w['date']['year'],w['date']['month'])!=(year,month):continue
            folder=w['folder'];clips=w['clips'];first=clips[0]
            home+=f'\n### [{w["title"]}]({url(folder)}/README.md)\n\n'
            home+=f'**约 {w["date"]["label"]}** · `{w["category"]}`'
            home+=f' · {clock(first["duration_seconds"])}\n\n' if len(clips)==1 else ' · 1 段开场 + 4 段章节／结尾 CG\n\n'
            home+=image(folder+'/'+w['cover'],w['title'],href=folder+'/README.md')+'\n'
            home+=w['description']+'\n\n'
            home+='**创作记录**：'+w['milestone']+'。\n\n'
            if len(clips)==1:
                home+=f'[介绍与记录]({url(folder)}/README.md) · [动态预览（静音）]({url(folder+"/"+first["preview"])}) · '+download(first,folder+'/')+'\n'
            else:
                home+=f'[查看 5 段 CG 的封面、预览与下载]({url(folder)}/README.md) · [游戏项目]({w["project_url"]})\n'
    home+='\n---\n\n[新增作品与维护](维护说明.md) · [归档检查与参考](docs/归档检查与参考.md)\n'
    result[ROOT/'README.md']=home
    for w in works:
        folder=safe_folder(w['folder']);clips=w['clips']
        text=head+f'# {w["title"]}\n\n**约 {w["date"]["year"]} 年 · {w["date"]["label"]}** · `{w["category"]}`\n\n'
        text+=image(w['cover'],w['title'])+'\n## 作品介绍\n\n'+w['description']+'\n\n'
        if len(clips)==1:
            text+=download(clips[0])+'\n\n'+foldout(clips[0]['preview'],w['title'],clips[0].get('preview_seconds',4))+'\n'
        else:
            text+='**1 段开场、3 段章节 CG 和 1 段结尾 CG，均为成品。**\n\n'
            text+='[开场](#开场-cg) · [第一章](#第一章-cg) · [第二章](#第二章-cg) · [第三章](#第三章-cg) · [结尾](#结尾-cg)\n\n'
        text+='## 创作记录\n\n'+w['note']+'\n'
        if w.get('facts'):
            text+='\n| 制作信息 | 记录 |\n|---|---|\n'
            text+=''.join(f'| {cell(k)} | {cell(v)} |\n' for k,v in w['facts'])
        if w.get('related'):
            other=by_id[w['related']]
            text+=f'\n{w["related_label"]}：[《{other["title"]}》](../{url(Path(other["folder"]).name)}/README.md)。\n'
        if w.get('project_url'):text+=f'\n相关项目：[《爨境共生》]({w["project_url"]})。\n'
        if len(clips)>1:
            for clip in clips:
                text+=f'\n## {clip["label"]}\n\n'+image(clip['poster'],clip['label'])+'\n'
                if clip.get('description'):text+=clip['description']+'\n\n'
                text+=f'原文件：`{Path(clip["file"]).name}`\n\n'+download(clip)+'\n\n'+foldout(clip['preview'],clip['label'],clip.get('preview_seconds',4))
        text+='\n---\n\n日期为回溯估计；仓库存放压缩存档版。\n\n[← 返回创作时间线](../../README.md)\n'
        result[folder/'README.md']=text
    return result

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--check',action='store_true');a=p.parse_args()
    generated=render(json.loads((ROOT/'catalog.json').read_text(encoding='utf-8')))
    mismatches=[]
    for path,content in generated.items():
        if a.check:
            if not path.is_file() or path.read_text(encoding='utf-8')!=content:mismatches.append(path.relative_to(ROOT).as_posix())
        else:path.parent.mkdir(parents=True,exist_ok=True);path.write_text(content,encoding='utf-8')
    if mismatches:raise SystemExit('README content differs from catalog.json: '+', '.join(mismatches))
    print(f'{"Checked" if a.check else "Generated"} {len(generated)} Markdown pages.')
if __name__=='__main__':main()
