"""Stage: render -> per-scene clips (Ken Burns motion) -> chapter mp4s -> final.mp4 + captions.srt."""
from pipeline.core import CONFIG, ROOT, Video, sh, duration

W, H = CONFIG["video"]["resolution"]
FPS = CONFIG["video"]["fps"]
RC = CONFIG["render"]


def _enc():
    return ["-c:v", RC["encoder"], "-b:v", RC["bitrate"], "-pix_fmt", "yuv420p", "-r", str(FPS)]


def _motion(kind: str, frames: int) -> str:
    c = "x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
    return {
        "zoom_in": f"z='1+0.12*on/{frames}':{c}",
        "zoom_out": f"z='1.12-0.12*on/{frames}':{c}",
        "pan_left": f"z=1.12:x='(iw-iw/zoom)*(1-on/{frames})':y='ih/2-(ih/zoom/2)'",
        "pan_right": f"z=1.12:x='(iw-iw/zoom)*on/{frames}':y='ih/2-(ih/zoom/2)'",
    }.get(kind, f"z='1+0.12*on/{frames}':{c}")


def _scene_clip(img, out, dur, motion):
    frames = max(1, round(dur * FPS))
    vf = (f"scale={W*2}:{H*2}:force_original_aspect_ratio=increase,crop={W*2}:{H*2},"
          f"zoompan={_motion(motion, frames)}:d={frames}:s={W}x{H}:fps={FPS}")
    sh(["ffmpeg", "-y", "-loop", "1", "-i", str(img), "-vf", vf, "-frames:v", str(frames), *_enc(), str(out)])


def _srt_time(t):
    h, m, s = int(t // 3600), int(t % 3600 // 60), t % 60
    return f"{h:02d}:{m:02d}:{s:06.3f}".replace(".", ",")


def render(v: Video):
    chapter_files, srt, offset, n = [], [], 0.0, 1
    for f in sorted(v.path("scenes").glob("ch*.json")):
        scenes = v.read_json(f"scenes/{f.name}")
        ch_out = v.path("render", f.stem + ".mp4")
        if not ch_out.exists():
            clips = []
            for s in scenes:
                c = v.path("render", "clips", s["id"] + ".mp4")
                if not c.exists():
                    _scene_clip(v.path("assets", s["id"] + ".jpg"), c, s["dur"], s.get("motion", "zoom_in"))
                clips.append(c)
            lst = v.path("render", "clips", f.stem + ".txt")
            lst.write_text("".join(f"file '{c.name}'\n" for c in clips))
            sh(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(lst),
                "-i", str(v.path("audio", f.stem + ".wav")),
                "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                "-shortest", str(ch_out)])
            v.log(f"rendered {f.stem}")
        for s in scenes:  # sidecar captions, approximate timing per scene
            srt.append(f"{n}\n{_srt_time(offset + s['start'])} --> {_srt_time(offset + s['start'] + s['dur'])}\n{s['text']}\n")
            n += 1
        chapter_files.append(ch_out)
        v.state.setdefault("chapter_starts", {})[f.stem] = round(offset, 2)
        offset += duration(ch_out)
    v.path("captions.srt").write_text("\n".join(srt))

    # join chapters, then mix music + loudness-normalize
    lst = v.path("render", "chapters.txt")
    lst.write_text("".join(f"file '{c.name}'\n" for c in chapter_files))
    joined = v.path("render", "joined.mp4")
    sh(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(joined)])

    music = sorted(p for p in (ROOT / "assets/music").iterdir() if p.suffix in (".mp3", ".wav", ".m4a"))
    final = v.path("final.mp4")
    if music:
        af = (f"[1:a]volume={RC['music_volume']}[m];[0:a][m]amix=inputs=2:duration=first:dropout_transition=0,"
              f"loudnorm=I=-14:TP=-1.5:LRA=11[a]")
        sh(["ffmpeg", "-y", "-i", str(joined), "-stream_loop", "-1", "-i", str(music[0]),
            "-filter_complex", af, "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
            str(final)])
    else:
        sh(["ffmpeg", "-y", "-i", str(joined), "-af", "loudnorm=I=-14:TP=-1.5:LRA=11",
            "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", str(final)])
    v.log(f"final.mp4 ready ({duration(final)/60:.1f} min)")
