# Assemble the walkthrough movie from the composed frames, the narration and the tone.
#
# Input, relative to this file: shots.json and tone.json (from capture.py), frames/*.jpg,
# audio/scene_NN.wav and audio/durations.json (from make_narration.py).
# Output: build/scene_NN.mp4 (one encoded file per scene), build/picture.mp4 (the scenes joined),
# build/sound.wav (narration and tone), and in the folder above this one
# "Chladni Plate Animator walkthrough.mp4" and "Chladni Plate Animator walkthrough.srt".
#
# Synchronization: capture.py made each scene at least as long as its narration plus the lead
# and tail times, and recorded the frame at which each scene starts. Here the narration of a
# scene is placed at (start frame / frame rate) + lead seconds. The tone is computed from the
# times and frequencies that capture.py recorded while it operated the slider and the buttons.
# Usage: python3 assemble.py            assemble the movie from a full capture
#        python3 assemble.py partial    assemble build/partial.mp4 from a partial capture
#                                       (frames_partial/, shots_partial.json, tone_partial.json)
# The program stops with a nonzero exit status if a scene file has a wrong number of frames.
# Requires: pip install numpy soundfile, and the program ffmpeg (with ffprobe).
import json, pathlib, re, subprocess, sys
import numpy as np
import soundfile as sf

# Parameters of the assembly.
P = {
    "crf": 18, "preset": "veryfast",
    "lead": 0.4,                    # seconds between the start of a scene and its narration (as in capture.py)
    "tone_level": 0.045,            # amplitude of the tone, full scale 1
    "tone_fade": 0.04,              # seconds of fade at the start and end of the tone
    "jump_gap": 0.2,                # seconds; a longer gap between tone events is a held pitch followed by a jump
    "peak": 0.9,                    # peak of the mixed sound after scaling
    "audio_bitrate": "160k",
    "name": "Chladni Plate Animator walkthrough",
}
here = pathlib.Path(__file__).parent
build = here / "build"
build.mkdir(exist_ok=True)


def run(cmd):
    """Run a command and stop with its message if it fails."""
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise SystemExit("FAILED: " + " ".join(map(str, cmd)) + "\n" + res.stderr[-2000:])
    return res.stdout


# A partial capture has its own frame folder and lists, and its movie stays in build/.
partial = sys.argv[1:] == ["partial"]
tag = "_partial" if partial else ""
data = json.loads((here / f"shots{tag}.json").read_text())
fps = data["fps"]
scenes = json.loads((here / "audio" / "durations.json").read_text())

# Encode one file per scene. Each composed frame is repeated for its hold length.
files, total_frames, mismatches = [], 0, []
for shot in data["shots"]:
    stem = f"scene{tag}_{shot['scene']:02d}"
    lines = ["ffconcat version 1.0"]
    for name, hold in shot["frames"]:
        # Paths in the list are relative to the list file, which is in build/.
        lines += [f"file '../frames{tag}/{name}'", f"duration {hold / fps:.6f}"]
    lines.append(f"file '../frames{tag}/{shot['frames'][-1][0]}'")
    (build / f"{stem}.txt").write_text("\n".join(lines) + "\n")
    expect = sum(h for _, h in shot["frames"])
    tmp, final = build / f"{stem}.tmp.mp4", build / f"{stem}.mp4"
    run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(build / f"{stem}.txt"),
         "-vf", f"fps={fps},format=yuv420p",
         "-frames:v", str(expect), "-c:v", "libx264", "-crf", str(P["crf"]), "-preset", P["preset"], "-r", str(fps), str(tmp)])
    got = int(run(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0", "-show_entries", "stream=nb_read_frames", "-of", "csv=p=0", str(tmp)]).strip())
    tmp.rename(final)
    print(f"{stem}: {got} frames, expected {expect}{'' if got == expect else '  MISMATCH'}", flush=True)
    if got != expect:
        mismatches.append(stem)
    files.append(final)
    total_frames += got

# Join the scenes without encoding again.
if mismatches:
    raise SystemExit("Stopped: wrong number of frames in " + ", ".join(mismatches))
(build / f"all{tag}.txt").write_text("".join(f"file '{f.name}'\n" for f in files))
run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(build / f"all{tag}.txt"), "-c", "copy", str(build / f"picture{tag}.mp4")])
length = total_frames / fps

# Sound: the narration of each scene at the start of its scene, plus the tone.
rate = scenes[0]["rate"]
track = np.zeros(int(length * rate) + rate)
starts = {int(k): v / fps for k, v in data["scene_start"].items()}
for n, s in enumerate(scenes, start=1):
    if n not in starts:
        continue
    voice, _ = sf.read(here / "audio" / f"scene_{n:02d}.wav")
    i0 = int((starts[n] + P["lead"]) * rate)
    track[i0:i0 + len(voice)] += voice
events = json.loads((here / f"tone{tag}.json").read_text())
if events:
    # Build the frequency at every sample from the events, then integrate it to the phase.
    t0, t1 = events[0][0], events[-1][0]
    t = t0 + np.arange(int((t1 - t0) * rate)) / rate
    f = np.zeros_like(t)
    for (ta, fa), (tb, fb) in zip(events[:-1], events[1:]):
        m = (t >= ta) & (t < tb)
        if fb is None or tb - ta > P["jump_gap"]:
            f[m] = fa
        else:
            f[m] = fa + (fb - fa) * (t[m] - ta) / (tb - ta)
    tone = P["tone_level"] * np.sin(2 * np.pi * np.cumsum(f) / rate)
    nf = int(P["tone_fade"] * rate)
    tone[:nf] *= np.linspace(0, 1, nf)
    tone[-nf:] *= np.linspace(1, 0, nf)
    i0 = int(t0 * rate)
    track[i0:i0 + len(tone)] += tone
track = track[:int(length * rate)]
track *= P["peak"] / np.max(np.abs(track))
sf.write(build / f"sound{tag}.wav", track, rate)

# Captions: the sentences of each scene, timed in proportion to their lengths.
def stamp(x):
    ms = int(round(x * 1000))
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"

cues = []
for n, s in enumerate(scenes, start=1):
    if n not in starts:
        continue
    # A sentence ends at a period, question mark or exclamation mark that is followed by a space
    # and a capital letter, so a decimal point does not end a sentence.
    sentences = re.split(r"(?<=[.?!])\s+(?=[A-Z])", s["narration"])
    chars = sum(len(x) for x in sentences)
    t = starts[n] + P["lead"]
    for x in sentences:
        d = s["seconds"] * len(x) / chars
        cues.append((t, t + d, x.strip()))
        t += d
srt = "".join(f"{k}\n{stamp(a)} --> {stamp(b)}\n{x}\n\n" for k, (a, b, x) in enumerate(cues, start=1))
(build / "partial.srt" if partial else here.parent / f"{P['name']}.srt").write_text(srt)

# Add the sound to the picture without encoding the picture again.
out = build / "partial.mp4" if partial else here.parent / f"{P['name']}.mp4"
run(["ffmpeg", "-v", "error", "-y", "-i", str(build / f"picture{tag}.mp4"), "-i", str(build / f"sound{tag}.wav"),
     "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", P["audio_bitrate"], "-movflags", "+faststart", str(out)])
print(f"wrote {out.name}: {length:.1f} s, {out.stat().st_size / 1e6:.1f} MB, {len(cues)} captions")
