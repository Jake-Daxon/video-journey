"""Prepare a local archival copy, cover and silent preview. Does not publish or modify the source."""
import argparse, json, os, shutil, subprocess, sys
from pathlib import Path
from prepare_media import find_ffmpeg, prepare

def main():
    if hasattr(sys.stdout,'reconfigure'):sys.stdout.reconfigure(encoding='utf-8')
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('source',type=Path);p.add_argument('directory',type=Path)
    p.add_argument('--poster-at',type=float,default=1);p.add_argument('--preview-at',type=float,default=1)
    p.add_argument('--ffmpeg');p.add_argument('--ffprobe')
    a=p.parse_args();ff=find_ffmpeg(a.ffmpeg)
    fp=a.ffprobe or shutil.which('ffprobe') or str(Path(ff).with_name('ffprobe.exe' if os.name=='nt' else 'ffprobe'))
    source=a.source.resolve();folder=a.directory.resolve();output=folder/'video.mp4';pending=folder/'.video.pending.mp4'
    if not source.is_file():raise FileNotFoundError(source)
    if output.exists() or pending.exists():raise FileExistsError('Choose a new directory; an existing archival copy will not be replaced.')
    if source in (output,pending):raise ValueError('Output must differ from the source.')
    before=source.stat()
    def probe(path):return json.loads(subprocess.check_output([fp,'-v','error','-show_streams','-show_format','-of','json',str(path)]))
    original=probe(source);video=next(s for s in original['streams'] if s['codec_type']=='video')
    duration=float(original['format']['duration']);budget=95*1048576
    if not 0<=a.poster_at<duration or not 0<=a.preview_at<duration:raise ValueError('Preview and cover times must be inside the video.')
    maxrate=min(4500 if duration<75 else 3000,int((budget*8/duration/1000-128)*.94))
    if maxrate<500:raise ValueError('The video is too long for the current single-file budget; review the archival strategy.')
    first,second=video['avg_frame_rate'].split('/');fps=float(first)/float(second)
    vf="scale=w='min(1280,iw)':h='min(720,ih)':force_original_aspect_ratio=decrease:force_divisible_by=2:flags=lanczos"
    if fps>30.01:vf+=',fps=30'
    folder.mkdir(parents=True,exist_ok=True)
    subprocess.run([ff,'-hide_banner','-v','error','-nostdin','-n','-i',str(source),'-map','0:v:0','-map','0:a:0?',
      '-vf',vf,'-c:v','libx264','-preset','slow','-crf','19','-maxrate',str(maxrate)+'k','-bufsize',str(maxrate*2)+'k',
      '-pix_fmt','yuv420p','-c:a','aac','-b:a','128k','-map_metadata','-1','-map_chapters','-1','-movflags','+faststart','-threads','6',str(pending)],check=True)
    metadata=probe(pending);outvideo=next(s for s in metadata['streams'] if s['codec_type']=='video')
    if pending.stat().st_size>=budget or abs(float(metadata['format']['duration'])-duration)>.35:
        raise RuntimeError('The prepared copy did not pass size or duration verification.')
    if any(s['codec_type']=='audio' for s in original['streams']) and not any(s['codec_type']=='audio' for s in metadata['streams']):
        raise RuntimeError('Audio track missing.')
    seconds=min(4,duration-a.preview_at)
    prepare(ff,pending,folder/'cover.jpg',folder/'preview.gif',a.poster_at,a.preview_at,seconds)
    if source.stat().st_size!=before.st_size or source.stat().st_mtime_ns!=before.st_mtime_ns:
        raise RuntimeError('The original file changed during preparation.')
    os.replace(pending,output)
    clip={'id':'main','label':'完整视频','file':'video.mp4','poster':'cover.jpg','preview':'preview.gif','poster_at':a.poster_at,
      'preview_at':a.preview_at,'preview_seconds':seconds,'duration_seconds':float(metadata['format']['duration']),
      'bytes':output.stat().st_size,'width':outvideo['width'],'height':outvideo['height'],'fps':outvideo['avg_frame_rate']}
    print(json.dumps(clip,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
