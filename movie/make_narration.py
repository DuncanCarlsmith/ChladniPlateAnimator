# Synthesize the narration of each scene of narration_script.md with the Kokoro voice af_heart.
# Output: audio/scene_NN.wav for each scene and audio/durations.json (seconds of speech per scene).
# Paths are relative to this file. The two model files of Kokoro are expected in voice_models/:
#   kokoro-v1.0.onnx and voices-v1.0.bin, from
#   https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/
# Requires: pip install kokoro-onnx soundfile
import json, pathlib, re, time
import soundfile as sf
from kokoro_onnx import Kokoro

VOICE = "af_heart"      # Kokoro voice name
SPEED = 1.0             # speaking rate, 1 is the model default
here = pathlib.Path(__file__).parent
models = here / "voice_models"
out = here / "audio"
out.mkdir(exist_ok=True)

# Read the scene titles and the narration paragraphs from the script.
text = (here / "narration_script.md").read_text()
scenes = []
for block in re.split(r"^## ", text, flags=re.M)[1:]:
    title = block.splitlines()[0].strip()
    m = re.search(r"^Narration\. (.+)$", block, flags=re.M)
    scenes.append({"title": title, "narration": m.group(1).strip()})

k = Kokoro(str(models / "kokoro-v1.0.onnx"), str(models / "voices-v1.0.bin"))
for n, s in enumerate(scenes, start=1):
    t0 = time.time()
    samples, rate = k.create(s["narration"], voice=VOICE, speed=SPEED, lang="en-us")
    sf.write(out / f"scene_{n:02d}.wav", samples, rate)
    s["seconds"] = len(samples) / rate
    s["rate"] = rate
    print(f"scene {n:02d} of {len(scenes)}: {s['seconds']:.1f} s of speech, made in {time.time() - t0:.1f} s", flush=True)
(out / "durations.json").write_text(json.dumps(scenes, indent=1))
print("total speech", round(sum(s["seconds"] for s in scenes), 1), "s", flush=True)
