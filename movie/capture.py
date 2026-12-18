# Scripted capture of the Chladni Plate Animator page for the walkthrough movie.
#
# A headless Chrome browser opens ../ChladniPlateAnimator.html. For each scene of
# narration_script.md a function operates the page (pointer moves, clicks, drags, typing).
# After every step the browser window is photographed, and one frame of the movie is composed:
#   left   the whole page, with the pointer, the click mark and the highlight frame drawn on it
#   right  a panel with the name of the scene and one or two magnified parts of the page
# Each frame has a hold length in video frames, so a still picture is one file held for a time.
# The length of a scene is set by the length of its narration (audio/durations.json).
#
# Output, relative to this file:
#   frames/sNN_kkkk.jpg   composed frames, 1920 by 1080
#   shots.json            for each scene: list of [file, hold in frames]; start frame of each scene; frame rate
#   tone.json             times (s) and frequencies (Hz) of the tone in the sound scene
# Usage: python3 capture.py            capture every scene
#        python3 capture.py probe      save test frames in frames_probe/ and print the layout
#        python3 capture.py 7 8        capture only the listed scenes, into frames_partial/,
#                                      shots_partial.json and tone_partial.json; view the result
#                                      with: python3 assemble.py partial
# A probe or a partial capture does not change frames/, shots.json or tone.json.
# Requires: pip install playwright pillow, and a Chrome or Chromium program on the search path
# (or its path in the environment variable CHROME_PATH, or the browser from `playwright install chromium`).
# The panel text uses the font file named by the environment variable PANEL_FONT, if set.
import io, json, math, os, pathlib, shutil, sys
from PIL import Image, ImageDraw, ImageFont
from playwright.sync_api import sync_playwright

# Parameters of the capture.
P = {
    "browser_names": ["google-chrome", "chromium", "chromium-browser", "chrome"],   # program names tried on the search path
    "browser_variable": "CHROME_PATH",  # environment variable that may hold the path of the Chrome program
    "font_variable": "PANEL_FONT",      # environment variable that may hold the path of a font file for the panel text
    "view_w": 1212, "view_h": 1040,   # browser viewport in CSS pixels; the page is 1180 wide plus its gutters
    "scale": 2,                        # device pixels per CSS pixel in the photographs
    "out_w": 1920, "out_h": 1080,      # pixels of a movie frame
    "fps": 30,                         # frame rate of the movie
    "motion_hold": 2,                  # video frames held for each captured frame of a motion
    "jpeg_quality": 92,
    "lead": 0.4, "tail": 0.8,          # seconds of picture before and after the narration of a scene
    "panel_pad": 20,                   # pixels between the panel edge and a magnified view
    "panel_top": 104,                  # pixels from the top of the frame to the first magnified view
    "panel_gap": 22,                   # pixels between two magnified views
    "zoom_max": 2.6, "zoom_min": 1.0,  # largest magnification; a view that would be smaller than zoom_min is left out
    "zoom_pad": 14,                    # CSS pixels added around a magnified element
    "ring_pad": 5,                     # CSS pixels between an element and its highlight frame
    "accent": (194, 65, 12),           # color of the highlight frame and the click mark
    "panel_bg": (232, 235, 240), "panel_ink": (27, 34, 48), "panel_line": (200, 206, 216),
    "card_bg": (244, 245, 247), "card_muted": (93, 104, 120),
    "plate_margin": 14,                # CSS pixels around the plate image (plateMargin in the page)
    "freq_min": 20, "freq_max": 1500,  # Hz, range of the frequency slider
    "resp_left": 58, "resp_right": 24, # CSS pixels, margins of the response plot inside its canvas
    "slider_inset": 8,                 # CSS pixels from the end of the slider to the center of its thumb
    "spin_inset": 9,                   # CSS pixels from the right edge of a number box to its arrows
}
here = pathlib.Path(__file__).parent
# Folder of the composed frames. main() changes it for a probe or a partial capture.
frames_dir = here / "frames"

# Outline of the pointer arrow in CSS pixels, with its tip at (0, 0).
ARROW = [(0, 0), (0, 21), (5.6, 15.8), (9.3, 24.2), (12.8, 22.6), (9.2, 14.5), (16.8, 14.5)]


def find_browser():
    """Return the path of a Chrome or Chromium program, or None to use the browser that playwright installed.
    The environment variable CHROME_PATH is tried first, then the program names on the search path."""
    named = os.environ.get(P["browser_variable"])
    if named:
        return named
    for name in P["browser_names"]:
        found = shutil.which(name)
        if found:
            return found
    return None


def font(size):
    """Return the panel font at a pixel size: the font file named by the environment variable
    PANEL_FONT if it is set and readable, otherwise the default font of Pillow."""
    try:
        return ImageFont.truetype(os.environ[P["font_variable"]], size)
    except (KeyError, OSError):
        return ImageFont.load_default(size)


class Recorder:
    """Operate the page and compose the frames of the movie."""

    def __init__(self, page, scenes):
        self.page, self.scenes = page, scenes
        self.durations = [s["seconds"] for s in scenes]
        self.shots, self.tone, self.scene_start = [], [], {}
        self.cx, self.cy = 600.0, 500.0      # pointer position in CSS pixels
        self.down = False                    # whether the click mark is drawn
        self.ring_box = None                 # highlight frame, CSS pixels [x, y, w, h]
        self.zooms = []                      # magnified views: fixed boxes [x, y, w, h] or ("follow", w, h)
        self.pointer = True                  # whether the pointer is drawn
        self.clock = 0                       # video frames recorded so far, all scenes
        # The page fills the height of the frame at the left; the panel has the rest of the width.
        self.app_w = round(P["view_w"] * P["out_h"] / P["view_h"])
        self.panel_w = P["out_w"] - self.app_w

    # ---- geometry of the page
    def box(self, selector):
        """Return the bounding box of the first visible element that matches, or None."""
        loc = self.page.locator(selector).first
        return loc.bounding_box() if loc.is_visible() else None

    def union(self, selectors, pad=0.0):
        """Return [x, y, w, h] of the smallest box around the visible elements, with padding."""
        bs = [b for b in (self.box(s) for s in selectors) if b]
        x0, y0 = min(b["x"] for b in bs) - pad, min(b["y"] for b in bs) - pad
        x1, y1 = max(b["x"] + b["width"] for b in bs) + pad, max(b["y"] + b["height"] for b in bs) + pad
        return [x0, y0, x1 - x0, y1 - y0]

    def center(self, selector):
        b = self.box(selector)
        return b["x"] + b["width"] / 2, b["y"] + b["height"] / 2

    def plate_xy(self, x, y):
        """Convert plate coordinates (units of a) to CSS pixels in the viewport."""
        b, m = self.box("#plate"), P["plate_margin"]
        return b["x"] + m + (x + 1) / 2 * (b["width"] - 2 * m), b["y"] + m + (1 - y) / 2 * (b["height"] - 2 * m)

    def slider_xy(self, f):
        """Position of the slider thumb for the frequency f."""
        b, inset = self.box("#freqSlider"), P["slider_inset"]
        u = (f - P["freq_min"]) / (P["freq_max"] - P["freq_min"])
        return b["x"] + inset + u * (b["width"] - 2 * inset), b["y"] + b["height"] / 2

    def response_x(self, f):
        """Horizontal position of the frequency f on the response plot."""
        b = self.box("#response")
        u = (f - P["freq_min"]) / (P["freq_max"] - P["freq_min"])
        return b["x"] + P["resp_left"] + u * (b["width"] - P["resp_left"] - P["resp_right"])

    # ---- what is drawn on a frame
    def ring(self, *selectors):
        """Set the highlight frame around one or more elements, or remove it."""
        self.ring_box = self.union(selectors, P["ring_pad"]) if selectors else None

    def zoom(self, *targets):
        """Set the magnified views of the panel. A target is a selector, a tuple of selectors
        (their union), or ("follow", width, height) for a view that follows the pointer."""
        self.zooms = []
        for t in targets:
            if isinstance(t, tuple) and t[0] == "follow":
                self.zooms.append(t)
            else:
                self.zooms.append(self.union(t if isinstance(t, tuple) else (t,), P["zoom_pad"]))

    # ---- composing and recording
    def compose(self):
        """Photograph the browser window and return one movie frame as an image."""
        k = P["scale"]
        shot = Image.open(io.BytesIO(self.page.screenshot(type="jpeg", quality=96))).convert("RGB")
        d = ImageDraw.Draw(shot)
        # Draw the highlight frame, the click mark and the pointer on the photograph.
        if self.ring_box:
            x, y, w, h = self.ring_box
            d.rounded_rectangle([x * k, y * k, (x + w) * k, (y + h) * k], radius=8 * k, outline=P["accent"], width=3 * k)
        if self.pointer:
            if self.down:
                r = 15 * k
                d.ellipse([self.cx * k - r, self.cy * k - r, self.cx * k + r, self.cy * k + r], outline=P["accent"], width=3 * k)
            pts = [((self.cx + ax * 1.15) * k, (self.cy + ay * 1.15) * k) for ax, ay in ARROW]
            d.polygon(pts, fill=(17, 17, 17))
            d.line(pts + [pts[0]], fill=(255, 255, 255), width=round(1.5 * k), joint="curve")
        frame = Image.new("RGB", (P["out_w"], P["out_h"]), P["panel_bg"])
        frame.paste(shot.resize((self.app_w, P["out_h"]), Image.LANCZOS), (0, 0))
        fd = ImageDraw.Draw(frame)
        fd.line([(self.app_w, 0), (self.app_w, P["out_h"])], fill=P["panel_line"], width=2)
        # Panel: the name of the scene, then the magnified views, each scaled to fit its share of the panel.
        fd.text((self.app_w + P["panel_pad"], 34), self.scenes[self.scene - 1]["title"].split(". ", 1)[1], font=font(38), fill=P["panel_ink"])
        if self.zooms:
            avail_w = self.panel_w - 2 * P["panel_pad"]
            avail_h = P["out_h"] - P["panel_top"] - P["panel_pad"] - P["panel_gap"] * (len(self.zooms) - 1)
            boxes = []
            for z in self.zooms:
                if z[0] == "follow":
                    w, h = z[1], z[2]
                    x = min(max(0, self.cx - w / 2), P["view_w"] - w)
                    y = min(max(0, self.cy - h / 2), P["view_h"] - h)
                    boxes.append([x, y, w, h])
                else:
                    boxes.append(z)
            # Give every view the full width; shrink all by one factor if the heights do not fit.
            mags = [min(P["zoom_max"], avail_w / b[2]) for b in boxes]
            total = sum(m * b[3] for m, b in zip(mags, boxes))
            shrink = min(1.0, avail_h / total)
            ytop = P["panel_top"]
            for m, b in zip(mags, boxes):
                m *= shrink
                if m < P["zoom_min"]:
                    continue
                x0, y0 = max(0, b[0]), max(0, b[1])
                x1, y1 = min(P["view_w"], b[0] + b[2]), min(P["view_h"], b[1] + b[3])
                crop = shot.crop((round(x0 * k), round(y0 * k), round(x1 * k), round(y1 * k)))
                crop = crop.resize((max(1, round((x1 - x0) * m)), max(1, round((y1 - y0) * m))), Image.LANCZOS)
                px = self.app_w + P["panel_pad"]
                frame.paste(crop, (px, round(ytop)))
                fd.rectangle([px - 1, round(ytop) - 1, px + crop.width, round(ytop) + crop.height], outline=P["panel_line"], width=2)
                ytop += crop.height + P["panel_gap"]
        return frame

    def save(self, image, hold):
        hold = max(1, int(round(hold)))
        name = f"s{self.scene:02d}_{len(self.shot):04d}.jpg"
        image.save(frames_dir / name, quality=P["jpeg_quality"])
        self.shot.append([name, hold])
        self.scene_frames += hold
        self.clock += hold

    def frame(self, hold):
        """Compose one frame of the page and hold it for `hold` video frames."""
        self.save(self.compose(), hold)

    def card(self, title, line, seconds):
        """Record a title card that fills the frame."""
        img = Image.new("RGB", (P["out_w"], P["out_h"]), P["card_bg"])
        d = ImageDraw.Draw(img)
        for text, size, y, color in ((title, 96, 440, P["panel_ink"]), (line, 40, 580, P["card_muted"])):
            f = font(size)
            d.text(((P["out_w"] - d.textlength(text, font=f)) / 2, y), text, font=f, fill=color)
        self.save(img, seconds * P["fps"])

    def begin_scene(self, n):
        self.scene, self.scene_frames, self.shot = n, 0, []
        self.shots.append({"scene": n, "frames": self.shot})
        self.scene_start[n] = self.clock
        self.ring_box, self.zooms, self.down, self.pointer = None, [], False, True
        print(f"scene {n:02d} start at {self.clock / P['fps']:.1f} s", flush=True)

    def rest(self, seconds):
        """Hold the present picture for a time."""
        if seconds > 0.02:
            self.frame(seconds * P["fps"])

    def scene_time(self):
        return self.scene_frames / P["fps"]

    def scene_length(self):
        """Seconds that the scene must last to contain its narration."""
        return self.durations[self.scene - 1] + P["lead"] + P["tail"]

    def end_scene(self):
        """Hold the last picture until the narration of the scene has ended."""
        self.rest(self.scene_length() - self.scene_time())
        print(f"   scene {self.scene:02d}: picture {self.scene_time():.1f} s, narration {self.durations[self.scene - 1]:.1f} s", flush=True)

    def share(self, parts, actions=0.0):
        """Seconds for each of `parts` equal rests, so that the scene ends with its narration."""
        return max(0.5, (self.scene_length() - self.scene_time() - actions) / parts)

    def until(self, fraction):
        """Rest until the given fraction of the scene length has passed."""
        self.rest(fraction * self.scene_length() - self.scene_time())

    # ---- pointer
    def move(self, x, y, seconds=0.7, real=True):
        """Move the pointer to (x, y) with easing, recording the motion."""
        n = max(2, int(seconds * P["fps"] / P["motion_hold"]))
        x0, y0 = self.cx, self.cy
        for i in range(1, n + 1):
            u = i / n
            s = u * u * (3 - 2 * u)
            self.cx, self.cy = x0 + (x - x0) * s, y0 + (y - y0) * s
            if real:
                self.page.mouse.move(self.cx, self.cy)
            self.frame(P["motion_hold"])

    def press_at(self, x, y):
        """Click the mouse at (x, y) and record the click mark."""
        self.down = True
        self.page.mouse.click(x, y)
        self.page.wait_for_timeout(60)
        self.frame(5)
        self.down = False
        self.frame(2)

    def click(self, selector, seconds=0.7):
        """Move the pointer to an element and click it."""
        x, y = self.center(selector)
        self.move(x, y, seconds)
        self.press_at(x, y)

    # ---- page operations
    def wait_modes(self):
        """Wait until the page has recomputed the modes."""
        self.page.wait_for_timeout(80)
        self.page.wait_for_function("document.getElementById('timing').textContent.startsWith('Computed')")
        self.page.wait_for_timeout(60)

    def choose(self, select, value, seconds=0.7):
        """Point at a menu, mark the click, and choose a value. A headless browser does not draw the open list of a menu."""
        x, y = self.center(select)
        self.move(x, y, seconds)
        self.down = True
        self.frame(5)
        self.down = False
        self.page.select_option(select, value)
        self.wait_modes()
        self.frame(2)

    def type_into(self, selector, text, recompute=False):
        """Click a number box, replace its content one character at a time, and press Enter."""
        self.click(selector, 0.7)
        # Move the pointer below the box, so that it does not hide the typed value.
        self.move(self.cx + 12, self.cy + 30, 0.25)
        # Select the old content: Control+A on Linux and Windows, Command+A on a Mac.
        self.page.keyboard.press("ControlOrMeta+A")
        for ch in text:
            self.page.keyboard.type(ch)
            self.frame(9)
        self.rest(0.4)
        self.page.keyboard.press("Enter")
        self.wait_modes() if recompute else self.page.wait_for_timeout(80)
        self.frame(4)

    def spin(self, selector, direction, times, pause):
        """Click the upper (+1) or lower (-1) arrow at the right of a number box several times."""
        b = self.box(selector)
        x = b["x"] + b["width"] - P["spin_inset"]
        y = b["y"] + b["height"] * (0.3 if direction > 0 else 0.7)
        self.move(x, y, 0.6)
        for _ in range(times):
            self.down = True
            self.page.mouse.click(x, y)
            self.wait_modes()
            self.frame(5)
            self.down = False
            self.rest(pause)

    def drag_drive(self, points, seconds):
        """Drag the drive point through a list of plate positions, recording the motion."""
        x, y = self.plate_xy(*points[0])
        self.move(x, y, 0.6)
        self.page.mouse.down()
        self.down = True
        n = max(2, int(seconds * P["fps"] / P["motion_hold"]))
        for i in range(1, n + 1):
            u = i / n * (len(points) - 1)
            j = min(int(u), len(points) - 2)
            t = u - j
            px = points[j][0] + (points[j + 1][0] - points[j][0]) * t
            py = points[j][1] + (points[j + 1][1] - points[j][1]) * t
            self.cx, self.cy = self.plate_xy(px, py)
            self.page.mouse.move(self.cx, self.cy)
            self.page.wait_for_timeout(25)
            self.frame(P["motion_hold"])
        self.page.mouse.up()
        self.down = False
        self.frame(2)

    def sweep(self, f0, f1, seconds, tone=False):
        """Move the slider from f0 to f1 with the pointer on its thumb, recording the motion.
        The page function setFrequency is called at each step, which also moves the thumb."""
        self.move(*self.slider_xy(f0), 0.6)
        self.down = True
        n = max(2, int(seconds * P["fps"] / P["motion_hold"]))
        for i in range(0, n + 1):
            f = f0 + (f1 - f0) * i / n
            self.page.evaluate("f => setFrequency(f)", f)
            self.cx, self.cy = self.slider_xy(f)
            if tone:
                self.tone.append([self.clock / P["fps"], f])
            self.frame(P["motion_hold"])
        self.down = False
        self.frame(2)

    def freq(self):
        return float(self.page.evaluate("state.f"))

    def setup(self, shape="square", edge="free", x=1.0, y=1.0, f=445.6, show="nodes", aspect=0.6, sides=6):
        """Put the page in a given state without recording."""
        self.page.evaluate("""([shape, edge, aspect, sides, show]) => {
            state.shape = shape; state.edge = edge; state.aspect = aspect; state.sides = sides; state.show = show;
            document.getElementById('shapeSel').value = shape; document.getElementById('edgeSel').value = edge;
            document.getElementById('aspectNum').value = aspect; document.getElementById('sidesNum').value = sides;
            document.getElementById({nodes: 'showNodes', antinodes: 'showAntinodes', both: 'showBoth'}[show]).checked = true;
            setup();
        }""", [shape, edge, aspect, sides, show])
        self.page.evaluate("([x, y, f]) => { setDrive(x, y); setFrequency(f); }", [x, y, f])
        self.page.wait_for_timeout(120)

    def natural(self):
        """Natural frequencies of the elastic modes with a flag for motion at the drive point."""
        info = self.page.evaluate("({nat: natural, mv: movesAtDrive, rc: modes.rigidCount})")
        return list(zip(info["nat"], info["mv"]))[info["rc"]:]


# ---- scenes -----------------------------------------------------------------------------
PLATE, RESPONSE, BARS = "#plate", "#response", "#bars"
RESP_CARD, BARS_CARD = ".right .card:nth-child(1)", ".right .card:nth-child(2)"


def scene_01(r):
    r.setup()
    r.card("Chladni Plate Animator", "A walkthrough", 2.6)
    r.cx, r.cy = r.plate_xy(-0.3, -0.5)
    r.zoom(PLATE)
    r.end_scene()


def scene_02(r):
    r.setup()
    r.zoom(PLATE)
    r.cx, r.cy = r.plate_xy(-0.3, -0.5)
    r.until(0.42)
    # Trace one nodal line, the diagonal from the upper left to the lower right.
    r.move(*r.plate_xy(-0.85, 0.85), 1.0, real=False)
    r.move(*r.plate_xy(0.85, -0.85), 3.0, real=False)
    r.end_scene()


def scene_03(r):
    r.setup(f=100)
    r.zoom(RESPONSE, PLATE)
    r.cx, r.cy = r.center("#prevRes")
    r.rest(1.2)
    r.ring("#nextRes")
    for k in range(5):
        r.click("#nextRes", 0.5 if k == 0 else 0.15)
        r.rest(r.share(5 - k) - 0.3)
    r.ring()
    r.end_scene()


def scene_04(r):
    r.setup()
    r.zoom(PLATE, RESPONSE)
    r.cx, r.cy = r.plate_xy(0.6, 0.2)
    r.rest(2.2)
    r.drag_drive([(1, 1), (0, 0)], 3.2)
    r.rest(3.0)
    r.drag_drive([(0, 0), (0.55, 0.25)], 2.0)
    r.end_scene()


def scene_05(r):
    r.setup(x=0.55, y=0.25, f=445.6)
    r.pointer = False
    r.until(0.30)
    parts = (".controls", ".main > .card", RESP_CARD, BARS_CARD)
    for k, sel in enumerate(parts):
        r.ring(sel)
        r.zoom(sel)
        r.rest(r.share(len(parts) - k))
    r.ring()
    r.end_scene()


def scene_06(r):
    r.setup(x=0.3, y=0.2, f=500)
    r.ring("#shapeSel")
    r.zoom(("label[for=shapeSel]", "#shapeSel"), PLATE)
    r.cx, r.cy = r.center("#edgeSel")
    r.rest(1.0)
    order = ["circle", "ellipse", "square", "rectangle", "triangle", "polygon"]
    for k, shape in enumerate(order):
        r.choose("#shapeSel", shape, 0.6 if k == 0 else 0.2)
        r.rest(max(1.3, r.share(len(order) - k) - 0.3))
    r.ring()
    r.end_scene()


def scene_07(r):
    r.setup(shape="square", x=0.3, y=0.2, f=500)
    r.zoom(("label[for=shapeSel]", "#shapeSel"), PLATE)
    r.cx, r.cy = r.center("#edgeSel")
    r.rest(0.8)
    r.choose("#shapeSel", "ellipse")
    r.ring("#aspectBox")
    r.zoom(("label[for=shapeSel]", "#shapeSel", "#aspectBox"), PLATE)
    r.until(0.50)
    r.type_into("#aspectNum", "0.9", recompute=True)
    print("   aspect ratio after typing:", r.page.evaluate("state.aspect"), flush=True)
    r.until(0.78)
    r.spin("#aspectNum", -1, 8, 0.45)
    print("   aspect ratio after eight clicks of the lower arrow:", r.page.evaluate("state.aspect"), flush=True)
    r.ring()
    r.end_scene()


def scene_08(r):
    r.setup(shape="square", x=0.3, y=0.2, f=500)
    r.zoom(("label[for=shapeSel]", "#shapeSel"), PLATE)
    r.cx, r.cy = r.center("#edgeSel")
    r.rest(0.8)
    r.choose("#shapeSel", "polygon")
    r.ring("#sidesBox")
    r.zoom(("label[for=shapeSel]", "#shapeSel", "#sidesBox"), PLATE)
    r.until(0.38)
    r.type_into("#sidesNum", "5", recompute=True)
    print("   sides after typing:", r.page.evaluate("state.sides"), flush=True)
    r.until(0.74)
    r.spin("#sidesNum", 1, 3, 1.1)
    print("   sides after three clicks of the upper arrow:", r.page.evaluate("state.sides"), flush=True)
    r.ring()
    r.end_scene()


def scene_09(r):
    r.setup(x=0.25, y=0.15, f=200)
    r.ring("#edgeSel")
    r.zoom(("label[for=edgeSel]", "#edgeSel"), PLATE)
    r.cx, r.cy = r.center("#showBoth")
    r.rest(2.5)
    r.click("#nextRes", 0.7)
    r.rest(2.0)
    for k, edge in enumerate(["supported", "clamped"]):
        r.choose("#edgeSel", edge)
        r.rest(1.0)
        r.click("#nextRes", 0.7)
        r.rest(max(1.5, r.share(2 - k) - 0.5))
    r.ring()
    r.end_scene()


def scene_10(r):
    r.setup(x=0.6, y=0.3, f=300)
    r.ring(".freq")
    r.zoom("#freqNumber", PLATE)
    r.cx, r.cy = r.slider_xy(300)
    r.rest(1.0)
    r.sweep(300, 500, 6.0)
    r.rest(0.8)
    r.type_into("#freqNumber", "650")
    r.ring()
    r.end_scene()


def scene_11(r):
    r.setup(x=0.6, y=0.3, f=300)
    r.zoom(("#prevRes", "#nextRes"), RESPONSE)
    r.cx, r.cy = r.center("#freqNumber")
    r.ring("#nextRes")
    r.rest(0.8)
    for k in range(3):
        r.click("#nextRes", 0.6 if k == 0 else 0.15)
        r.rest(1.3)
    r.ring("#prevRes")
    for k in range(2):
        r.click("#prevRes", 0.5 if k == 0 else 0.15)
        r.rest(1.3)
    r.ring()
    r.end_scene()


def scene_12(r):
    r.setup(x=-0.5, y=-0.4, f=445.6)
    r.ring("#plate")
    r.zoom("#driveReadout", PLATE)
    r.cx, r.cy = r.plate_xy(-0.8, 0.6)
    r.rest(0.8)
    r.drag_drive([(-0.5, -0.4), (0.1, 0.5), (0.7, 0.1), (0.3, -0.5)], 5.0)
    r.rest(0.6)
    # Arrow keys: the plate has the keyboard focus after the drag.
    positions = []
    for key in ["ArrowRight"] * 5 + ["ArrowUp"] * 5 + ["ArrowLeft"] * 5 + ["ArrowDown"] * 5:
        r.page.keyboard.press(key)
        r.cx, r.cy = r.plate_xy(*r.page.evaluate("[state.x, state.y]"))
        r.cx += 14
        r.cy += 14
        r.frame(4)
        positions.append(r.page.inner_text("#driveReadout"))
    print("   arrow keys: distinct readouts", len(set(positions)), flush=True)
    r.ring("#driveReadout")
    r.end_scene()


def scene_13(r):
    r.setup(x=0.3, y=-0.5, f=445.6)
    r.zoom(("#toCenter", "#toEdge", "#toCorner"), PLATE)
    r.cx, r.cy = r.center("#driveReadout")
    r.rest(0.6)
    for sel in ("#toCenter", "#toEdge", "#toCorner"):
        r.ring(sel)
        r.click(sel, 0.6)
        r.rest(1.3)
    r.ring("#toCenter")
    r.click("#toCenter", 0.6)
    r.until(0.50)
    r.ring("#edgeSel")
    r.choose("#edgeSel", "clamped")
    r.ring("#toCenter")
    r.until(0.66)
    r.ring()
    # Drag toward the right edge: the drive point stops 0.04 a inside it.
    r.drag_drive([(0, 0), (1.0, 0.1)], 2.6)
    print("   drive point after the drag toward the clamped edge:", r.page.inner_text("#driveReadout"), flush=True)
    r.rest(0.8)
    r.drag_drive([(0.96, 0.1), (0.35, 0.2)], 1.4)
    r.end_scene()


def scene_14(r):
    r.setup(x=1, y=0, f=445.6)
    nat = [(f, m) for f, m in r.natural() if 150 < f < 1400]
    # Pick a filled and an open triangle that do not lie on top of a triangle of the other kind.
    apart = lambda f, others: all(abs(f - g) > 25 for g in others)
    filled = next(f for f, m in nat if m and apart(f, [g for g, k in nat if not k]))
    hollow = next(f for f, m in nat if not m and apart(f, [g for g, k in nat if k]))
    peak = [f for f, m in nat if m and f > 600][0]
    b = r.box(RESPONSE)
    r.zoom(("follow", 250, 150), RESPONSE)
    r.cx, r.cy = b["x"] + 300, b["y"] + 150
    r.ring(RESP_CARD)
    r.until(0.28)
    r.ring()
    r.move(r.response_x(filled), b["y"] + 20, 0.9, real=False)
    r.until(0.52)
    r.move(r.response_x(hollow), b["y"] + 20, 0.9, real=False)
    r.until(0.80)
    x, y = r.response_x(peak), b["y"] + 110
    r.move(x, y, 0.9)
    r.press_at(x, y)
    r.end_scene()
    print("   response plot: filled", round(filled, 1), "open", round(hollow, 1), "clicked", round(peak, 1), "->", round(r.freq(), 1), flush=True)


def scene_15(r):
    r.setup(x=1, y=1, f=445.6)
    nat = [f for f, m in r.natural() if m and 300 < f < 1400]
    between = (nat[2] + nat[3]) / 2
    b = r.box(RESPONSE)
    r.zoom(BARS, "#thumbs")
    r.cx, r.cy = r.response_x(445.6) + 40, b["y"] + 170
    r.ring(BARS_CARD)
    r.until(0.55)
    # Click the response plot between two resonances.
    x, y = r.response_x(between), b["y"] + 175
    r.move(x, y, 0.9)
    r.press_at(x, y)
    r.ring()
    r.end_scene()


def scene_16(r):
    r.setup(x=1, y=1, f=445.6)
    r.ring("[role=radiogroup]")
    r.zoom("[role=radiogroup]", PLATE)
    r.cx, r.cy = r.center("#edgeSel")
    r.rest(2.2)
    r.click("#showNodes", 0.7)
    r.rest(2.2)
    r.click("#showAntinodes", 0.4)
    r.rest(4.5)
    r.click("#showBoth", 0.4)
    r.ring()
    r.end_scene()


def scene_17(r):
    r.setup(x=1, y=1, f=300, show="both")
    r.ring("#soundBtn")
    r.zoom("#soundBtn", "#freqNumber", PLATE)
    r.cx, r.cy = r.center("#showBoth")
    r.rest(0.8)
    r.click("#soundBtn", 0.7)
    r.tone.append([r.clock / P["fps"], r.freq()])
    r.rest(1.6)
    r.sweep(300, 620, 4.5, tone=True)
    for k in range(2):
        r.click("#nextRes", 0.6)
        r.tone.append([r.clock / P["fps"], r.freq()])
        r.rest(1.5)
    r.click("#soundBtn", 0.7)
    r.tone.append([r.clock / P["fps"], None])
    r.ring()
    r.end_scene()
    r.page.evaluate("if (audio && audio.on) toggleSound()")


def scene_18(r):
    r.setup(x=1, y=1, f=445.6)
    r.ring("#helpBtn")
    r.zoom(("follow", 220, 110))
    r.cx, r.cy = r.center("#soundBtn")
    r.rest(1.6)
    r.click("#helpBtn", 0.9)
    r.ring()
    r.zoom()
    r.page.wait_for_timeout(250)
    r.cx, r.cy = r.center(".helpBody")
    r.until(0.30)
    # Scroll the text of the pane to its end in equal steps.
    span = r.page.evaluate("(() => { const b = document.querySelector('.helpBody'); return b.scrollHeight - b.clientHeight; })()")
    seconds = 0.52 * r.scene_length()
    n = int(seconds * P["fps"] / P["motion_hold"])
    for i in range(1, n + 1):
        r.page.evaluate("y => document.querySelector('.helpBody').scrollTo(0, y)", span * i / n)
        r.frame(P["motion_hold"])
    r.rest(0.6)
    r.ring("#helpClose")
    r.click("#helpClose", 0.8)
    r.ring()
    r.end_scene()


def scene_19(r):
    r.setup(shape="circle", x=0.5, y=0.0, f=60, show="nodes")
    r.zoom(PLATE)
    r.cx, r.cy = r.center("#prevRes")
    r.click("#nextRes", 0.6)
    r.rest(0.6)
    turn = [(0.5 * math.cos(2 * math.pi * k / 48), 0.5 * math.sin(2 * math.pi * k / 48)) for k in range(49)]
    r.drag_drive(turn, 6.0)
    r.rest(0.8)
    for shape in ("triangle", "polygon", "ellipse", "rectangle"):
        r.choose("#shapeSel", shape, 0.5)
        r.zoom(PLATE)
        r.click("#nextRes", 0.5)
        r.click("#nextRes", 0.15)
        r.rest(1.3)
    r.end_scene()
    r.card("Chladni Plate Animator", "Copyright 2026 Duncan Carlsmith", 3.0)


SCENES = [scene_01, scene_02, scene_03, scene_04, scene_05, scene_06, scene_07, scene_08, scene_09, scene_10,
          scene_11, scene_12, scene_13, scene_14, scene_15, scene_16, scene_17, scene_18, scene_19]


def main():
    global frames_dir
    args = sys.argv[1:]
    # Choose the folder of the frames, so that a probe or a partial capture leaves a full capture unchanged.
    if args:
        frames_dir = here / ("frames_probe" if args[0] == "probe" else "frames_partial")
    frames_dir.mkdir(exist_ok=True)
    for old in frames_dir.glob("s*.jpg"):
        old.unlink()
    scenes = json.loads((here / "audio" / "durations.json").read_text())
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=find_browser(), args=["--no-sandbox", "--autoplay-policy=no-user-gesture-required"])
        page = browser.new_page(viewport={"width": P["view_w"], "height": P["view_h"]}, device_scale_factor=P["scale"])
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto((here.parent / "ChladniPlateAnimator.html").as_uri())
        page.wait_for_timeout(1500)
        r = Recorder(page, scenes)
        if args and args[0] == "probe":
            # Print the layout and save test frames.
            for sel in ("header", ".controls", ".main", PLATE, RESPONSE, BARS):
                print(sel, {k: round(v) for k, v in r.box(sel).items()})
            print("page height", page.evaluate("document.documentElement.scrollHeight"), "| app width in the frame", r.app_w, "| panel width", r.panel_w)
            r.begin_scene(7)
            r.setup(shape="ellipse", x=0.3, y=0.2, f=500)
            r.ring("#aspectBox")
            r.zoom(("label[for=shapeSel]", "#shapeSel", "#aspectBox"), PLATE)
            r.cx, r.cy = r.center("#aspectNum")
            r.down = True
            r.frame(1)
            r.begin_scene(14)
            r.setup(x=1, y=0)
            r.zoom(("follow", 250, 150), RESPONSE)
            r.cx, r.cy = r.response_x(500), r.box(RESPONSE)["y"] + 20
            r.frame(1)
            r.begin_scene(1)
            r.card("Chladni Plate Animator", "A walkthrough", 0.1)
        else:
            wanted = [int(a) for a in args] or list(range(1, len(SCENES) + 1))
            for n in wanted:
                r.begin_scene(n)
                SCENES[n - 1](r)
            suffix = "" if not args else "_partial"
            (here / f"shots{suffix}.json").write_text(json.dumps({"shots": r.shots, "scene_start": r.scene_start, "fps": P["fps"]}, indent=1))
            (here / f"tone{suffix}.json").write_text(json.dumps(r.tone))
            print("total picture", round(r.clock / P["fps"], 1), "s,", sum(len(s["frames"]) for s in r.shots), "captured frames")
        print("page errors:", errors)
        browser.close()


if __name__ == "__main__":
    main()
