#!/usr/bin/env python3
"""Builds the lifegpt video from the cut list in cut_v2.py (cut_v1.py is the first pass, kept for its text helpers).

    python3 video/edit/build.py            # every beat, then out/lifegpt_cut_v2.mp4
    python3 video/edit/build.py s7 demo    # only beats whose id starts with one of these, then the full join

Needs ffmpeg, numpy and Pillow. Every beat is rendered to out/_work/<id>.mkv (1920 x 1080, 30 fps, PCM sound)
and the beats are joined at the end, so changing one beat re-renders only that beat.

How a beat is written (cut_v1.py):
  a      [(start, end), ...]  spans of the talking-head take, in its own seconds. Each span is snapped to the
                              speech inside it and pauses longer than MAXGAP are cut down (a jump cut).
  tone   seconds              no talking: room tone only (music goes here later)
  fast   (start, end, speed)  the talking-head picture sped up, room tone under it
  raw    (path, start, end)   another clip WITH its own sound (a news broadcast, the feedback video), levelled to
                              the voice. rawfit = None for 16:9, or 0..1 = where to look in a portrait clip.
                              bleep = seconds of 1 kHz tone over the end
  zoom   (z, cx, cy)          punch-in on the talking head: z = 1.15 is 15% closer, cx / cy = 0..1 where to look
  cut    [(t0, dur, source)]  pictures laid over the beat. t0 in beat seconds, ("s", t) = when the take reaches t,
                              negative = from the end. dur None = to the end of the beat. Sources: see src_filter()
  ovl    [(png, t0, t1)]      text laid on top, same clock
  bubble True                 the talking head goes into the circle bottom right (the cut covers the frame)
"""
import json
import os
import subprocess
import sys
import wave

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
V = os.path.normpath(os.path.join(HERE, ".."))
WORK = os.path.join(V, "out", "_work")
AROLL = os.path.join(V, "footage", "a_roll", "floating_head.mov")
AWAV = os.path.join(WORK, "aroll.wav")
TONE = os.path.join(WORK, "tone.wav")
W, H, FPS = 1920, 1080, 30
MAXGAP, KEEP_BEFORE, KEEP_AFTER = 0.55, 0.14, 0.26     # seconds: longest pause left alone, air kept round speech
SPEECH_DB = -36.0
TONE_AT = 172.7                                          # quietest 3 s of the take
BUBBLE = (440, 380, 130)                                  # square cut out of the 1280 x 720 take: size, x, y
BUB_D, BUB_M = 422, 29                                   # 22% of the frame width, 1.5% margin

os.makedirs(WORK, exist_ok=True)


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        print(" ".join(cmd)[-3000:])
        print(r.stderr[-3000:])
        raise SystemExit(1)


def prepare_audio():
    if not os.path.exists(AWAV):
        run(["ffmpeg", "-y", "-v", "error", "-i", AROLL, "-vn", "-af", "highpass=f=70,loudnorm=I=-16:TP=-1.5:LRA=11",
             "-ar", "48000", "-ac", "1", AWAV])
    if not os.path.exists(TONE):
        run(["ffmpeg", "-y", "-v", "error", "-ss", str(TONE_AT), "-t", "3", "-i", AWAV,
             "-af", "afade=t=in:d=0.3,afade=t=out:st=2.7:d=0.3", TONE])


_db = None


def envelope():
    global _db
    if _db is None:
        w = wave.open(AWAV)
        x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768
        hop = w.getframerate() // 100
        n = len(x) // hop
        _db = 20 * np.log10(np.sqrt((x[:n * hop].reshape(n, hop) ** 2).mean(1) + 1e-12))
    return _db


def q(t):
    return round(t * FPS) / FPS


def resolve(a, b):
    """The span a..b of the take as the pieces that are kept: snapped to speech, long pauses cut down."""
    loud = envelope()[int(a * 100):int(b * 100)] > SPEECH_DB
    runs, start, last = [], None, None
    for j, v in enumerate(loud):
        if not v:
            continue
        t = a + j / 100
        if start is None:
            start = t
        elif t - last > 0.25:
            runs.append([start, last + 0.01])
            start = t
        last = t
    if start is not None:
        runs.append([start, last + 0.01])
    runs = [r for r in runs if r[1] - r[0] > 0.04]         # a click is not speech
    if not runs:
        return [(q(a), q(b))]
    out, s = [], max(a, runs[0][0] - KEEP_BEFORE)
    for r, nxt in zip(runs, runs[1:]):
        if nxt[0] - r[1] > MAXGAP:
            out.append((s, r[1] + KEEP_AFTER))
            s = nxt[0] - KEEP_BEFORE
    out.append((s, min(b, runs[-1][1] + KEEP_AFTER)))
    return [(q(s), q(e)) for s, e in out if q(e) > q(s)]


def glasses(n):
    return os.path.join(V, "footage", "glasses", f"IMG_{n}.MOV")


def src_filter(src, dur):
    """-> (input args, filter chain) for one picture source, lasting dur seconds.
      ("g", clip, start, yf=0.5, speed=1, zoom=1)  glasses clip: 16:9 window, yf = 0 top .. 1 bottom
      ("tl", name, length)                          a whole print timelapse squeezed into dur
      ("png", path)                                 a full-frame still
      ("vid", path, t_a, t_b)                       part of a 1920 x 1080 clip, stretched to dur
      ("fast", a, b)                                the take, sped up to fit dur
    """
    kind = src[0]
    fit = f"scale={W}:{H}:flags=lanczos,setsar=1"
    cover = f"scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,crop={W}:{H},setsar=1"
    if kind == "dim":                                       # ("dim", source, 0.45): darker, for text on top
        args, chain = src_filter(src[1], dur)
        return args, chain + f",colorchannelmixer=rr={src[2]}:gg={src[2]}:bb={src[2]}"
    if kind == "file":                                      # ("file", path, start, speed=1): any 16:9 clip, muted
        speed = src[3] if len(src) > 3 else 1.0
        return (["-ss", f"{src[2]}", "-t", f"{dur * speed + 0.5:.3f}", "-i", src[1]], f"fps={FPS},setpts=(PTS-STARTPTS)/{speed},{cover}")
    if kind == "stock":                                     # ("stock", name, start, speed=1): footage/stock/<name>.mp4
        speed = src[3] if len(src) > 3 else 1.0
        return (["-ss", f"{src[2]}", "-t", f"{dur * speed + 0.5:.3f}", "-i", os.path.join(V, "footage", "stock", src[1] + ".mp4")],
                f"fps={FPS},setpts=(PTS-STARTPTS)/{speed},{cover}")
    if kind == "photo":                                     # ("photo", png 2880 x 1620, z0=1.0, z1=1.08): slow push-in
        z0 = src[2] if len(src) > 2 else 1.0
        z1 = src[3] if len(src) > 3 else 1.08
        n = max(1, int(dur * FPS))
        return (["-loop", "1", "-framerate", str(FPS), "-t", f"{dur + 0.4:.3f}", "-i", src[1]],
                f"zoompan=z='{z0}+{z1 - z0}*on/{n}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s={W}x{H}:fps={FPS},setsar=1")
    if kind in ("g", "clip"):                               # ("clip", path, ...) = any portrait clip, same options as "g"
        _, clip, start = src[:3]
        yf = src[3] if len(src) > 3 else 0.5
        speed = src[4] if len(src) > 4 else 1.0
        zoom = src[5] if len(src) > 5 else 1.0
        chain = (f"fps={FPS},setpts=(PTS-STARTPTS)/{speed},crop=iw/{zoom}:floor(iw/{zoom}*9/32)*2:(iw-iw/{zoom})/2:"
                 f"(ih-iw/{zoom}*9/16)*{yf},{fit}")
        return ["-ss", f"{start}", "-t", f"{dur * speed + 0.5:.3f}", "-i", glasses(clip) if kind == "g" else clip], chain
    if kind == "tl":
        path = os.path.join(V, "footage", "timelapse", f"video_{src[1]}.avi")
        return ["-i", path], f"setpts=(PTS-STARTPTS)*{dur / src[2]:.4f},fps={FPS},{fit}"
    if kind == "png":
        return ["-loop", "1", "-framerate", str(FPS), "-t", f"{dur + 0.1:.3f}", "-i", src[1]], f"{fit}"
    if kind == "vid":
        _, path, ta, tb = src
        if tb is None:
            return ["-i", path], f"fps={FPS},{fit}"
        return (["-ss", f"{ta}", "-t", f"{tb - ta:.3f}", "-i", path],
                f"setpts=(PTS-STARTPTS)*{dur / (tb - ta):.4f},fps={FPS},{fit}")
    if kind == "fast":
        _, a, b = src
        return (["-ss", f"{a}", "-t", f"{b - a:.3f}", "-i", AROLL],
                f"setpts=(PTS-STARTPTS)*{dur / (b - a):.4f},fps={FPS}")
    raise ValueError(kind)


def zoom_chain(zoom):
    z, cx, cy = zoom
    return (f"crop=iw/{z}:ih/{z}:(iw-iw/{z})*{cx}:(ih-ih/{z})*{cy},scale={W}:{H}:flags=lanczos,"
            f"unsharp=5:5:0.5,setsar=1")


def build_beat(beat, out):
    pieces = [p for a, b in beat.get("a", []) for p in resolve(a, b)]
    if pieces:
        D = sum(e - s for s, e in pieces)
    elif "raw" in beat:
        D = q(beat["raw"][2] - beat["raw"][1])
    elif "fast" in beat:
        a, b, speed = beat["fast"]
        D = q((b - a) / speed)
    else:
        D = q(beat["tone"])

    def at(t, default):
        """A time written in the cut list -> seconds into this beat."""
        if t is None:
            return default
        if isinstance(t, tuple):                           # ("s", take seconds)
            acc = 0.0
            for s, e in pieces:
                if t[1] < s:
                    return acc
                if t[1] <= e:
                    return acc + t[1] - s
                acc += e - s
            return acc
        return D + t if t < 0 else t

    ins, fc, n = [], [], 0

    def add(args):
        nonlocal n
        ins.extend(args)
        n += 1
        return n - 1

    zoom = beat.get("zoom", (1.0, 0.5, 0.5))
    if pieces:
        labels = []
        for s, e in pieces:
            i = add(["-ss", f"{s:.4f}", "-t", f"{e - s:.4f}", "-i", AROLL])
            fc.append(f"[{i}:v]fps={FPS},setpts=PTS-STARTPTS[p{i}]")
            labels.append(f"[p{i}]")
        fc.append(f"{''.join(labels)}concat=n={len(labels)}:v=1:a=0[take]")
        if beat.get("bubble"):
            size, bx, by = BUBBLE
            mask = add(["-loop", "1", "-framerate", str(FPS), "-t", f"{D:.3f}", "-i", os.path.join(WORK, "bubble_mask.png")])
            fc.append(f"[take]split[take1][take2]")
            fc.append(f"[take2]crop={size}:{size}:{bx}:{by},scale={BUB_D}:{BUB_D}:flags=lanczos,format=rgba[bubv]")
            fc.append(f"[{mask}:v]format=gray[bubm]")
            fc.append(f"[bubv][bubm]alphamerge[bub]")
            fc.append(f"[take1]{zoom_chain(zoom)}[v0]")
        else:
            fc.append(f"[take]{zoom_chain(zoom)}[v0]")
    elif "raw" in beat:
        path, a, b = beat["raw"]
        yf = beat.get("rawfit")
        args, chain = src_filter(("file", path, a) if yf is None else ("clip", path, a, yf), D)
        raw_in = add(args)
        fc.append(f"[{raw_in}:v]{chain}[v0]")
    elif "fast" in beat:
        a, b, _ = beat["fast"]
        args, chain = src_filter(("fast", a, b), D)
        i = add(args)
        fc.append(f"[{i}:v]{chain},{zoom_chain(zoom)}[v0]")
    else:
        i = add(["-f", "lavfi", "-t", f"{D:.3f}", "-i", f"color=black:s={W}x{H}:r={FPS}"])
        fc.append(f"[{i}:v]setsar=1[v0]")

    cur, k = "v0", 0
    for t0, dur, src in beat.get("cut", []):
        t0 = q(at(t0, 0.0))
        if isinstance(dur, tuple):                         # ("s", t): until the take reaches t
            dur = at(dur, D) - t0
        dur = D - t0 if dur is None else min(dur, D - t0)
        if dur <= 0:
            continue
        args, chain = src_filter(src, dur)
        i = add(args)
        k += 1
        fc.append(f"[{i}:v]{chain},setpts=PTS+{t0:.4f}/TB[c{k}]")
        hold = 0.0 if beat.get("nohold") else 0.07
        fc.append(f"[{cur}][c{k}]overlay=enable='between(t,{t0:.4f},{t0 + dur - 0.001 + hold:.4f})':eof_action=repeat[v{k}]")
        cur = f"v{k}"
    if beat.get("bubble") and pieces:
        ring = add(["-loop", "1", "-framerate", str(FPS), "-t", f"{D:.3f}", "-i", os.path.join(WORK, "bubble_ring.png")])
        x, y = W - BUB_D - BUB_M, H - BUB_D - BUB_M
        fc.append(f"[{cur}][bub]overlay={x}:{y}[vb1]")
        fc.append(f"[vb1][{ring}:v]overlay={x - 6}:{y - 6}[vb2]")
        cur = "vb2"
    for png, t0, t1 in beat.get("ovl", []):
        t0, t1 = at(t0, 0.0), at(t1, D)
        k += 1
        if png.endswith(".mov"):                            # an animated overlay with its own transparency
            i = add(["-i", os.path.join(WORK, png)])
            fc.append(f"[{i}:v]format=rgba,setpts=PTS+{t0:.3f}/TB[f{k}]")
        else:
            i = add(["-loop", "1", "-framerate", str(FPS), "-t", f"{D:.3f}", "-i", os.path.join(WORK, png)])
            fc.append(f"[{i}:v]format=rgba,fade=t=in:st={t0:.3f}:d=0.12:alpha=1[f{k}]")
        fc.append(f"[{cur}][f{k}]overlay=enable='between(t,{t0:.3f},{t1:.3f})'[o{k}]")
        cur = f"o{k}"
    fc.append(f"[{cur}]format=yuv420p,trim=duration={D:.4f}[vout]")

    if pieces:
        labels = []
        for s, e in pieces:
            i = add(["-ss", f"{s:.4f}", "-t", f"{e - s:.4f}", "-i", AWAV])
            d = e - s
            fc.append(f"[{i}:a]afade=t=in:d=0.012,afade=t=out:st={max(0, d - 0.012):.4f}:d=0.012[a{i}]")
            labels.append(f"[a{i}]")
        fc.append(f"{''.join(labels)}concat=n={len(labels)}:v=0:a=1,apad[aout]")
    elif "raw" in beat:
        path, a, b = beat["raw"]
        r = subprocess.run(["ffmpeg", "-hide_banner", "-ss", f"{a}", "-t", f"{D}", "-i", path, "-vn", "-af", "volumedetect", "-f", "null", "-"],
                           capture_output=True, text=True).stderr
        mean = float(r.split("mean_volume:")[1].split("dB")[0])
        gain = min(24.0, beat.get("raw_db", -21.0) - mean)           # the voice sits around -20 dB mean
        bl = beat.get("bleep", 0)
        mute = f",volume=0:enable='gte(t,{D - bl:.3f})'" if bl else ""
        fc.append(f"[{raw_in}:a]aresample=48000,volume={gain:.1f}dB,alimiter=limit=0.9,afade=t=in:d=0.02,afade=t=out:st={D - 0.03:.3f}:d=0.03{mute}[araw]")
        if bl:
            i = add(["-f", "lavfi", "-t", f"{bl:.3f}", "-i", "sine=frequency=1000:sample_rate=48000"])
            fc.append(f"[{i}:a]volume=0.22,adelay={int((D - bl) * 1000)}:all=1[abl]")
            fc.append("[araw][abl]amix=inputs=2:normalize=0:duration=first,apad[aout]")
        else:
            fc.append("[araw]apad[aout]")
    else:
        i = add(["-stream_loop", "-1", "-i", TONE])
        fc.append(f"[{i}:a]volume={beat.get('tone_gain', 0.6)},afade=t=in:d=0.05[aout]")
    run(["ffmpeg", "-y", "-v", "error", *ins, "-filter_complex", ";".join(fc), "-map", "[vout]", "-map", "[aout]",
         "-t", f"{D:.4f}", "-r", str(FPS), "-c:v", "libx264", "-preset", "veryfast", "-crf", "17",
         "-c:a", "pcm_s16le", "-ar", "48000", "-ac", "2", out])
    return D


def load_wav(path):
    w = wave.open(path)
    x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768
    return x.reshape(-1, w.getnchannels())


def downbeat(song, t):
    """The loudest hit within half a second of t (the song map is by ear, this puts it on the drum)."""
    m = song.mean(1)
    a, hop = int((t - 0.5) * 48000), 480
    e = np.sqrt((m[a:a + 48000 + hop].reshape(-1, hop) ** 2).mean(1) + 1e-9)
    return t - 0.5 + (int(np.argmax(np.diff(np.log(e)))) + 1) * hop / 48000


def build_music(cut, starts, durs, total, out):
    """One stereo track as long as the video: the song placed by cut.MUSIC, its level set beat by beat ("mus")."""
    mdir = os.path.join(V, "footage", "music")
    orig, inst = load_wav(os.path.join(mdir, "instant_crush_original.wav")), load_wav(os.path.join(mdir, "instant_crush_instrumental.wav"))
    n = int(total * 48000)
    so, si = np.zeros((n, 2), np.float32), np.zeros((n, 2), np.float32)
    runs = sorted((starts[r["start"]], starts[r["on"]] if "on" in r else starts[r["start"]], r) for r in cut.MUSIC)
    notch = np.ones(n, np.float32)
    for k, (t0, t_on, r) in enumerate(runs):
        t1 = runs[k + 1][0] if k + 1 < len(runs) else total
        at = downbeat(orig, r["song"]) if r.get("snap", True) else r["song"]
        pos = at - (t_on - t0)                                # song time at t0
        a, b = int(t0 * 48000), int(t1 * 48000)
        for dst, song, lag in ((so, orig, 0.0), (si, inst, cut.INSTRUMENTAL_LEAD)):
            p = int((pos - lag) * 48000)
            lo = max(0, -p)
            m = max(0, min(b - a - lo, len(song) - (p + lo)))
            dst[a + lo:a + lo + m] = song[p + lo:p + lo + m]
        f = 720                                               # 15 ms dip where the song jumps
        notch[max(0, a - f):a] *= np.linspace(1, 0, min(f, a))
        notch[a:a + f] *= np.linspace(0, 1, f)[:max(0, min(f, n - a))]
        print(f"music: from {int(t0 // 60)}:{t0 % 60:04.1f} the song plays from {pos:6.1f} s ({at:.2f} lands at {int(t_on // 60)}:{t_on % 60:04.1f})")
    go, gi = np.zeros(n, np.float32), np.zeros(n, np.float32)
    db = lambda d: 10 ** (d / 20)
    for beat in cut.BEATS:
        a, b = int(starts[beat["id"]] * 48000), int((starts[beat["id"]] + durs[beat["id"]]) * 48000)
        lv = beat.get("mus", "bed")
        if lv == "feat":
            go[a:b] = db(cut.FEAT_DB)
        elif lv in ("bed", "low"):
            gi[a:b] = db(cut.BED_DB if lv == "bed" else cut.LOW_DB)
    k = int(0.10 * 48000)                                     # 0.1 s ramps between levels
    smooth = lambda g: np.convolve(np.pad(g, (k // 2, k - k // 2 - 1), mode="edge"), np.ones(k, np.float32) / k, "valid")
    go, gi = smooth(go) * notch, smooth(gi) * notch
    tail = int(cut.FADE_OUT * 48000)
    go[-tail:] *= np.linspace(1, 0, tail) ** 2
    mix = so * go[:, None] + si * gi[:, None]
    w = wave.open(out, "w")
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(48000)
    w.writeframes((np.clip(mix, -1, 1) * 32767).astype(np.int16).tobytes())
    w.close()


def main():
    prepare_audio()
    import cut_v7 as cut
    cut.make_assets(WORK)
    want = sys.argv[1:]
    report, t = [], 0.0
    lst = os.path.join(WORK, "concat.txt")
    with open(lst, "w") as fh:
        for beat in cut.BEATS:
            out = os.path.join(WORK, beat["id"] + ".mkv")
            stamp = out + ".json"
            spec = json.dumps(beat, sort_keys=True, default=str)
            fresh = os.path.exists(out) and os.path.exists(stamp) and open(stamp).read() == spec
            if (want and not any(beat["id"].startswith(w) for w in want) and os.path.exists(out)) or (not want and fresh):
                D = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", out],
                                         capture_output=True, text=True).stdout)
            else:
                D = build_beat(beat, out)
                open(stamp, "w").write(spec)
                print(f"built {beat['id']:<14} {D:5.2f} s", flush=True)
            mm, ss = divmod(round(t, 2), 60)
            report.append(f"{int(mm)}:{ss:05.2f}  {D:5.2f} s  {beat['id']:<14} {beat.get('note', '')}")
            t += D
            fh.write(f"file '{out}'\n")
    final = os.path.join(V, "out", cut.NAME + ".mp4")
    starts, durs, acc = {}, {}, 0.0
    for line in report:
        d, bid = float(line.split()[1]), line.split()[3]
        starts[bid], durs[bid] = acc, d
        acc += d
    music = os.path.join(WORK, "music.wav")
    build_music(cut, starts, durs, acc, music)
    run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst, "-i", music,
         "-filter_complex", "[0:a][1:a]amix=inputs=2:normalize=0,alimiter=limit=0.95[a]", "-map", "0:v", "-map", "[a]",
         "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", final])
    open(os.path.join(V, "out", cut.NAME + "_beats.txt"), "w").write("\n".join(report) + "\n")
    print("\n".join(report))
    print(f"{final}  {int(t // 60)}:{t % 60:04.1f}")


if __name__ == "__main__":
    sys.path.insert(0, HERE)
    main()
