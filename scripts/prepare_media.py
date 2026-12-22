"""Create a cover and a short silent GIF from a local video; never re-encode the video."""
import argparse, json, shutil, subprocess, os
from pathlib import Path

def find_ffmpeg(explicit=None):
    result=explicit or os.environ.get('FFMPEG_PATH') or shutil.which('ffmpeg')
    if not result:
        raise RuntimeError('FFmpeg is required. Pass --ffmpeg or set FFMPEG_PATH.')
    return str(result)

def prepare(ffmpeg,video,poster,preview,poster_at,preview_at,seconds=4):
    video,poster,preview=map(Path,(video,poster,preview))
    if not video.is_file():
        raise FileNotFoundError(video)
    if video.resolve() in (poster.resolve(),preview.resolve()):
        raise ValueError('A derived asset must not replace the source video.')
    for p in (poster,preview):p.parent.mkdir(parents=True,exist_ok=True)
    base=[ffmpeg,'-hide_banner','-v','error','-nostdin','-y']
    subprocess.run(base+['-ss',str(poster_at),'-i',str(video),'-frames:v','1',
        '-vf','scale=960:540:force_original_aspect_ratio=decrease:flags=lanczos,pad=960:540:(ow-iw)/2:(oh-ih)/2:color=0x101014',
        '-q:v','2',str(poster)],check=True)
    filters='fps=8,scale=480:270:force_original_aspect_ratio=decrease:flags=lanczos,pad=480:270:(ow-iw)/2:(oh-ih)/2:color=0x101014,split[a][b];[a]palettegen=max_colors=96:stats_mode=diff[p];[b][p]paletteuse=dither=sierra2_4a:diff_mode=rectangle'
    subprocess.run(base+['-ss',str(preview_at),'-t',str(seconds),'-i',str(video),'-an','-filter_complex',filters,
        '-loop','0',str(preview)],check=True)
    if preview.stat().st_size>5*1048576:
        raise RuntimeError('The GIF exceeds the 5 MiB preview budget. Shorten it or reduce its width.')

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('video',type=Path);p.add_argument('--poster',type=Path,required=True);p.add_argument('--preview',type=Path,required=True)
    p.add_argument('--poster-at',type=float,default=1);p.add_argument('--preview-at',type=float,default=1)
    p.add_argument('--seconds',type=float,default=4);p.add_argument('--ffmpeg')
    a=p.parse_args();prepare(find_ffmpeg(a.ffmpeg),a.video,a.poster,a.preview,a.poster_at,a.preview_at,a.seconds)
    print(json.dumps({'poster':str(a.poster),'preview':str(a.preview)},ensure_ascii=False))
if __name__=='__main__':main()
