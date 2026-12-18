# Chladni Plate Animator

Copyright 2026 Duncan Carlsmith

The Chladni Plate Animator is a web page that computes the vibration of a thin plate driven at one point and draws the nodes and antinodes. The folder also has a narrated walkthrough movie of the page. The steps by which the page and the movie were made, and every program that was used, are given below so that the process can be repeated for another page.

Anthropic Claude wrote the page, the programs, the narration, and this readme in a cloud workspace on 16 and 17 December 2026, in a conversation with Duncan Carlsmith. Duncan Carlsmith stated the requirements for each product, tried each version, chose the voice, and asked for the changes that are listed under History.

## Contents of the folder

- `ChladniPlateAnimator.html`. The page, in one file. Open the file in a web browser. No other file and no network connection is needed, except that the two fonts of the page are loaded from Google Fonts when a connection is present.
- `Chladni Plate Animator walkthrough.mp4`. The movie, 1920 by 1080 pixels, 30 frames per second.
- `Chladni Plate Animator walkthrough.srt`. The captions of the movie.
- `ChladniPlateAnimator_readme.md`. This file.
- `README.md`. A short description for the first page of the repository.
- `index.html` and `site/`. The display page of the repository and its styles, script, and short pages. The program `site/make_pages.js` writes the short pages from this readme.
- `source/`. The files from which the page is built.
- `tests/`. The checks of the solver and of the page, with their results.
- `movie/`. The narration script, the three programs that make the movie, the sound file of each scene, and the list of frames.
- `LICENSE` and `NOTICE.md`. The licenses.
- `requirements.txt`. The Python packages.

In a full run, the movie programs create three more folders inside `movie/`. They are `voice_models/` (the speech model, 354 MB), `frames/` (the frames of the movie, about 370 MB), and `build/` (the encoded scenes and the sound track, about 60 MB). The two test commands under Capture create the folders `frames_probe/` and `frames_partial/`. All five folders are named in the file `.gitignore` and are not in the repository.

## Programs and versions

The versions are those of the workspace in which the products were made, a Linux system with two processor cores and no graphics processor. Other recent versions are expected to work but were not tried. The programs were not run on macOS or Windows.

- Node.js 22.23, to build the page and to run the solver checks.
- Python 3.13 with the packages playwright 1.63, Pillow 13.0, numpy 2.5, soundfile 0.14, and kokoro-onnx 0.6.1.
- Google Chrome 158. The package playwright starts it without a window.
- ffmpeg 6.1, with ffprobe.
- The two model files of the Kokoro speech model, version 1.0. The download commands are under Voice.

The Python packages are installed with this command, run from the folder that holds this readme.

```
pip install -r requirements.txt
```

The programs `movie/capture.py` and `tests/page_check.py` search for Chrome or Chromium by name. If the environment variable `CHROME_PATH` is set, they use the program at that path. If no Chrome is found, they use the browser that the following command installs.

```
playwright install chromium
```

Each program finds its input and output files from the location of its own file, so a program can be started from any folder. The folder is stated with each command in this readme because the short form of the command, with a relative file name, is correct only in that folder.

Each frame of the movie has a panel at the right of the picture of the page, described under Capture. The text of this panel is drawn in the default font of Pillow, or in the font file whose path is in the environment variable `PANEL_FONT`. The movie in this folder was made with the font Inter SemiBold.

## The page

### Method

The plate is a thin elastic plate in [Kirchhoff-Love plate theory](https://en.wikipedia.org/wiki/Kirchhoff%E2%80%93Love_plate_theory). The modes are computed by the [Rayleigh-Ritz method](https://en.wikipedia.org/wiki/Rayleigh%E2%80%93Ritz_method). The displacement is a sum of 120 trial functions. Each trial function is a product of two Legendre polynomials of total degree 14 or less, in coordinates that run from -1 to 1 across the bounding box of the outline. For a supported edge each product is multiplied by a polynomial f that is zero on the edge, and for a clamped edge by the square of f.

The kinetic energy of the sum is a quadratic form with a mass matrix, and the bending energy is a quadratic form with a stiffness matrix. The two matrices are integrated over the plate by Gauss-Legendre quadrature, on triangles for a polygon and in polar coordinates for an ellipse. The generalized eigenvalue problem of the two matrices is reduced to an ordinary one with the eigenvectors of the mass matrix, and solved by Jacobi rotations. The frequency parameter of a mode is its angular frequency multiplied by a^2 sqrt(rho h / D), a pure number, where a is the scale length, rho the density, h the thickness, and D the bending stiffness. Each eigenvalue is the square of a frequency parameter.

The steady response to a point force is a sum over the modes with one damping ratio for all modes. The information pane of the page has the formulas.

The page does not simulate sand. The node color is drawn where the squared magnitude of the displacement is less than about one tenth of its average over the plate, and the antinode color where it is more than about twice the average.

### Source files

- `source/solver.js`. The plate solver, with no dependence on the browser, so that Node.js can run it in the checks. Its numerical settings are in the table `SOLVER` at the top of the file.
  - `gaussLegendre` returns quadrature nodes and weights.
  - `legendreAt` evaluates the orthonormal Legendre polynomials and two derivatives at a point.
  - `jacobiEigen` diagonalizes a symmetric matrix.
  - `makeShape` returns the corners, the bounding box, the inward normals, and the area of an outline.
  - `edgeFunction` evaluates the polynomial f and its derivatives.
  - `insideMeasure` returns a number that is positive inside the outline.
  - `clampToShape` moves a point to the nearest place inside the outline.
  - `shapeQuadrature` returns integration points and weights for an outline.
  - `basisAt` evaluates every trial function and its second derivatives at a point.
  - `solvePlate` assembles the matrices and returns the eigenvalues and the modes.
  - `evaluateOnGrid` evaluates the modes on the grid of the plate picture.
  - `modesAtPoint` evaluates the modes at the drive point.
  - `drivenAmplitudes` returns the complex amplitude of each mode under the point force.
- `source/template.html`. The markup, the styles, and the page script. The physical constants and the settings of the calculation and of the pictures are named in the table `PARAMS` at the top of the script. Pixel dimensions of the drawings are written in the drawing functions. The function `setup` recomputes the modes, `updateDrivePoint` recomputes the quantities that depend on the drive point, and `render` redraws the three pictures. The functions `drawPlate`, `drawResponse`, and `drawBars` draw on three canvas elements. The functions `setFrequency`, `setDrive`, and `toggleSound` are called from the controls, and the capture program of the movie calls the first two.
- `source/info.md`. The text of the information pane, in a small subset of Markdown.
- `source/build.js`. The build program. It converts `info.md` to HTML, adds a section on the present plate that the page fills in, places the solver and the converted text at two markers in the template, and writes `ChladniPlateAnimator.html`.

The page is built with this command, run from the folder that holds this readme.

```
node source/build.js
```

The page script ends with a call that mentions `window.claude`. The page was developed as an artifact in the Claude application, where that object restores the settings of the page after a reload. In an ordinary browser the object is absent and the call starts the page with its default settings.

### Checks of the page

The program `tests/test_solver.js` computes frequency parameters at polynomial degree 14 and compares them with reference values. It writes its output to `tests/test_results.txt`. A case passes if the largest relative difference is below 0.2 percent, and the program ends with a nonzero exit status if a case fails. The largest relative difference in each case is in the table.

| Case | Modes compared | Largest relative difference |
|---|---|---|
| Free square, Poisson ratio 0.3 | 7 | 0.002 percent |
| Supported rectangle, aspect ratio 0.6 | 8 | 0.000 percent |
| Clamped circle | 6 | 0.002 percent |
| Free circle, Poisson ratio 0.3 | 9 | 0.006 percent |
| Clamped square | 4 | 0.001 percent |
| Supported equilateral triangle | 1 | 0.000 percent |

The published values for plates with a free edge are for a Poisson ratio of 0.3, so the test program uses that value in those cases. The page uses 0.33.

The reference values of the supported rectangle and of the supported triangle follow from exact formulas, which are in the comments of the test program. Claude recalled the other reference values from the literature and did not look them up again, so they are not an independent verification until a reader has compared them with a printed source.

No reference values were available for five more cases, the free and clamped triangle, the free and clamped hexagon, and the supported ellipse. The program ran these cases to completion, and their frequency parameters are in `tests/test_results.txt`. Their accuracy was not tested.

The program `tests/page_check.py` opens the page in Chrome, opens and closes the information pane, changes the aspect ratio and the number of sides, saves three screenshots in the folder `tests/`, and prints any error message of the page script. No error message was printed.

```
node tests/test_solver.js
python3 tests/page_check.py
```

## The movie

The narration script is written first. For this movie Claude wrote it to the requirements of Duncan Carlsmith. The program `make_narration.py` synthesizes the voice. The program `capture.py` operates the page and saves the frames. The program `assemble.py` encodes the frames and adds the sound.

### Narration script

The file `movie/narration_script.md` has one section for each scene. The programs require this form.

- The heading of a scene is one line that begins with `## `, followed by a label, a period, a space, and the name of the scene, as in `## Scene 7. Aspect ratio`. The programs number the scenes by their order in the file and write the name, the text after the first period and space, at the top of the movie panel. No other heading in the file may begin with `## `.
- The narration of a scene is one line that begins with `Narration. `. The rest of the line is spoken. The program `make_narration.py` stops if a scene has no such line.
- A line that begins with `Picture. ` holds the actions that are done on the page in the scene. No program reads it. Claude wrote the scene functions of `capture.py` from these lines.

In this script, scenes 1 to 4 are the physics, scene 5 is the layout of the page, one control is operated in each of scenes 6 to 13 and 16 to 18, scenes 14 and 15 are the two plots, and scene 19 has other outlines.

The program `assemble.py`, which writes the captions, ends a caption at a period, a question mark, or an exclamation mark that is followed by a space and a capital letter. A decimal number therefore stays in one caption. The program ends a caption early at an abbreviation whose period is followed by a capitalized word.

The narration was checked with a prose checker of Duncan Carlsmith that is not part of this folder.

### Voice

The voice is synthetic. The speech model is Kokoro version 1.0, an open model with 82 million parameters, run on the processor of the workspace through the Python package kokoro-onnx. No graphics processor is needed. The model files are `kokoro-v1.0.onnx` (326 MB) and `voices-v1.0.bin` (28 MB). They were downloaded from the release page of the kokoro-onnx project with these commands, run from the folder that holds this readme.

```
mkdir -p movie/voice_models
cd movie/voice_models
curl -L -O https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx
curl -L -O https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin
```

The voice was chosen by ear. Claude first made a sample with the Piper model and the voice lessac, which Duncan Carlsmith judged unnatural. Claude then made samples of three Kokoro voices, am_michael, af_heart, and bm_george, with the same three sentences for each, and Duncan Carlsmith chose af_heart. The first letter of a Kokoro voice name is the accent (a for American, b for British) and the second is f or m for a female or male voice. A sample of a voice is made with a few lines of Python, run in `movie/`.

```
import soundfile as sf
from kokoro_onnx import Kokoro
k = Kokoro("voice_models/kokoro-v1.0.onnx", "voice_models/voices-v1.0.bin")
print(sorted(k.get_voices()))
samples, rate = k.create("The plate is driven at its corner.", voice="af_heart", speed=1.0, lang="en-us")
sf.write("sample_af_heart.wav", samples, rate)
```

The program `movie/make_narration.py` reads the narration line of each scene and calls the model once for each scene, with the voice af_heart, the speaking rate 1.0 (the default of the model), and American English pronunciation. It writes one sound file for each scene, `movie/audio/scene_NN.wav`, at the 24000 samples per second that the model returns. It also writes `movie/audio/durations.json`, which has the heading, the narration, the length of the speech in seconds, and the sample rate of each scene. The program synthesized the 19 scenes, 249 seconds of speech, in about 3 minutes.

A scene has its own sound file so that the text of one scene can be changed and synthesized again without the others. No word in this narration needed a respelling. If the model mispronounces a word, the word is respelled in the narration line as it sounds, for example a name written in syllables, and the scene is synthesized again.

### Capture

The program `movie/capture.py` starts Chrome without a window through playwright, with a viewport of 1212 by 1040 CSS pixels and two device pixels for each CSS pixel, and opens `ChladniPlateAnimator.html`. One function for each scene then operates the page. The numerical settings of the program are in the table `P` at the top of the file. The class `Recorder` has the operations that the scene functions use. In the list, `r` is the recorder.

A screenshot from a browser without a window has no pointer, so the program keeps the pointer position and draws a pointer arrow on each frame. In the scene functions, `PLATE` is the selector of the plate picture.

Operations on the page.

- `r.move(x, y, seconds)` moves the mouse along a path that starts and ends slowly, and records the motion. With `real=False` only the drawn arrow moves and no mouse event is sent to the page, which is used to point at a part of a picture.
- `r.center(selector)` returns the center of an element in CSS pixels.
- `r.click(selector)` moves the mouse to an element and clicks it. `r.press_at(x, y)` clicks at a position in CSS pixels.
- `r.type_into(selector, text)` clicks a number box, moves the pointer below the box, selects the old content, types the characters one at a time, and presses Enter. With `recompute=True` it then waits for the new modes.
- `r.spin(selector, direction, times, pause)` clicks the upper or lower arrow of a number box.
- `r.drag_drive(points, seconds)` presses the mouse on the plate and drags the drive point through a list of positions.
- `r.choose(select, value)` moves the pointer to a menu, draws the click mark, and sets the value of the menu through playwright. The open list of a menu is not drawn by Chrome without a window, so the list is absent from the movie.
- `r.sweep(f0, f1, seconds)` moves the frequency slider. At each step it calls the page function `setFrequency`, which also moves the thumb of the slider, and it draws the pointer on the thumb.
- `r.setup(...)` puts the page in the starting state of a scene, without recording. The page function of the same name is called inside it.
- `r.wait_modes()` waits until the page has recomputed the modes. A line that begins with the word Computed is written in the page when the modes are ready, and the program waits for that line.

What is drawn on the frame.

- `r.ring(selector, ...)` sets an orange ring around one or more elements, and `r.ring()` removes it.
- `r.zoom(target, ...)` sets the magnified views of the panel. A target is a selector, a tuple of selectors (the box around all of them), or `("follow", width, height)` for a box that follows the pointer. `r.zoom()` removes the views.
- `r.cx` and `r.cy` are the position of the drawn pointer. A scene function sets them to place the pointer without recording a motion. `r.pointer = False` hides the pointer.
- `r.card(title, line, seconds)` records a title card that fills the frame.

Time.

- `r.frame(hold)` records the present picture for a number of movie frames, and `r.rest(seconds)` does the same for a time in seconds.
- `r.until(fraction)` holds the picture until a stated fraction of the scene has passed.
- `r.share(parts)` returns the time that remains in the scene divided by a number of equal pauses, and never less than 0.5 seconds.
- `r.end_scene()` holds the last picture until the planned length of the scene has passed.
- `r.begin_scene(n)`, which the main program calls, starts a scene and removes the orange ring and the magnified views of the scene before it.

After each step the program takes a screenshot of the viewport and composes one frame of 1920 by 1080 pixels with the Pillow package.

1. The pointer arrow, the click mark, and the orange ring are drawn on the screenshot.
2. The screenshot is reduced to the full height of the frame and placed at the left. The controls, the plate, and both plots are therefore in view in every frame except the two title cards, which fill the frame. The page is 22 CSS pixels taller than the viewport, and only empty space below the plots is cut.
3. A panel fills the rest of the width. The name of the scene is written at its top. Below the name are the magnified views, cut from the same screenshot. Most scenes have one or two. A view that would be smaller than its original is left out.

Each frame is saved as `movie/frames/sNN_kkkk.jpg` together with a hold length, the number of movie frames for which it stays on the screen. A still picture is one file with a long hold. During a motion of the pointer, a drag, or a sweep of the slider, the program saves 15 frames for each second and holds each for 2 movie frames. The 291 seconds of the movie come from 1424 saved frames. The program captured the 19 scenes in about 6 minutes.

In a full capture the program writes `movie/shots.json` and `movie/tone.json`. The first has the list of frames and hold lengths of each scene, the movie frame at which each scene starts, and the frame rate. The second has the times and frequencies of the tone in the scene on the Sound button.

The program can be tested without a full capture, and neither test command changes the results of a full capture.

- `python3 capture.py probe` prints the position and the dimensions in CSS pixels of each main part of the page and saves three test frames in `movie/frames_probe/`. The test frames are for a check of the composition, the orange ring, and the magnified views. The sound files of the narration must exist, because the program reads their lengths first.
- `python3 capture.py 7 8` captures only the listed scenes, into `movie/frames_partial/`, `shots_partial.json`, and `tone_partial.json`. The command `python3 assemble.py partial` then writes `movie/build/partial.mp4` with those scenes and their narration.

### An annotated scene

The function for the scene on the aspect ratio is typical. The lines that only print a check are left out here.

```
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
    r.until(0.78)
    r.spin("#aspectNum", -1, 8, 0.45)
    r.ring()
    r.end_scene()
```

1. `setup` starts the scene with the square plate, the drive point at (0.3, 0.2), and 500 Hz.
2. `zoom` puts two views in the panel, the outline menu with its label and the plate.
3. The pointer is placed on the edge menu without a recorded motion, and the picture rests for 0.8 seconds while the narration starts.
4. `choose` moves the pointer to the outline menu and sets it to ellipse. The aspect ratio box appears on the page.
5. `ring` sets the orange ring around the box, and the first view is widened to include it.
6. `until(0.50)` holds the picture until half of the scene has passed, where the sentence on typing begins.
7. `type_into` types 0.9 and presses Enter, and waits for the new modes.
8. `until(0.78)` holds the picture until the sentence on the arrows begins.
9. `spin` clicks the lower arrow eight times with 0.45 seconds between clicks.
10. The orange ring is removed, and `end_scene` holds the last picture until the narration has ended.

### Synchronization of voice and picture

The picture is fitted to the voice, scene by scene, during the capture. No editing program was used afterward to shift the sound or the picture.

1. The voice is made first, so `capture.py` has the length of the speech of every scene.
2. The planned length of a scene is the length of its speech plus 0.4 seconds before the speech and 0.8 seconds after it. A scene function places its actions inside that time with `until`, `share`, and `end_scene`. If the actions of a scene need more time than its speech, the scene is longer.
3. The fractions passed to `until` were chosen by reading the narration of the scene and estimating, from the position of a sentence in the text, where the sentence about an action begins. They were then adjusted after a look at the stills. This alignment is by sentence and is approximate. No program measured the time of each spoken word.
4. `capture.py` records the movie frame at which each scene starts. `assemble.py` places the speech of a scene at that frame divided by 30, plus 0.4 seconds.
5. In the scene on the Sound button, `capture.py` records the time and the frequency at each step of the slider and at each press of a button. `assemble.py` computes a sine tone whose frequency passes through those values, so the pitch in the sound track agrees with the frequency on the screen. The sound of the page itself is not recorded.

The speech lasts 249 seconds. The 1.2 seconds before and after the speech of each of the 19 scenes are 23 seconds more. The other 19 seconds of the movie are the two title cards and the extra time of scenes whose actions are longer than their speech.

### Assembly

The program `movie/assemble.py` makes the movie in this order.

1. For each scene it writes a list of the frame files and their durations and encodes one file `movie/build/scene_NN.mp4` with ffmpeg. The frame count of each file is compared with the expected count, and the program stops with a nonzero exit status if a count is wrong.

```
ffmpeg -f concat -safe 0 -i scene_NN.txt -vf fps=30,format=yuv420p -frames:v COUNT -c:v libx264 -crf 18 -preset veryfast -r 30 scene_NN.mp4
```

2. It joins the scene files without encoding them again.

```
ffmpeg -f concat -safe 0 -i all.txt -c copy picture.mp4
```

3. It builds the sound track with numpy. The track starts as silence of the length of the picture. The speech of each scene is added at its start time, the tone is added at an amplitude of 0.045, and the whole track is scaled so that its peak is 0.9 of full scale. The track is written to `movie/build/sound.wav`.
4. It adds the sound to the picture, again without encoding the picture, and writes the movie.

```
ffmpeg -i picture.mp4 -i sound.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 160k -movflags +faststart "Chladni Plate Animator walkthrough.mp4"
```

The program also writes the caption file. Each sentence of the narration is one caption. The speech time of a scene is divided among its sentences in proportion to their lengths in characters.

### Commands in order

The commands are run in the folder `movie/`. The voice models must be present first.

```
python3 make_narration.py
python3 capture.py
python3 assemble.py
```

The program `site/make_pages.js` then writes the short pages of the display page and the captions in WebVTT form, the caption format of web browsers. It is run from the folder that holds this readme.

```
node site/make_pages.js
```

### The process for another page

The page must meet these conditions.

- Every control has an `id`, so that a scene function can name it by a selector.
- The page script is an ordinary script, not a module, and its state and its state-setting functions are in the global scope. The capture program calls them through playwright to start each scene from a known state. For a page built with a framework, the state must be set through the controls instead.
- If a calculation in the page is slow enough to be noticed after a change, a signal is written in the page when the calculation ends, and the program waits for it. In this page the signal is the line that begins with the word Computed. Without such a signal a fixed wait after each change is the alternative.
- The layout of the page stays fixed while its controls are used. In the first capture of this page, the control panel changed its height when the printed position of the drive point changed its number of characters, and the orange rings and the magnified views were then in the wrong place. The page was changed to three fixed rows of controls.

Parts of `capture.py` are general and can be kept. They are the composition of the frame (`compose`, `save`, `frame`, `card`), the pointer operations (`move`, `click`, `press_at`, `type_into`, `spin`, `choose`), `ring`, `zoom`, the time helpers, and the main program.

Other parts belong to this page and must be written again.

- The entries `plate_margin`, `freq_min`, `freq_max`, `resp_left`, `resp_right`, `slider_inset`, and `spin_inset` of the table `P`.
- The operations `plate_xy`, `slider_xy`, `response_x`, `drag_drive`, `sweep`, `setup`, `wait_modes`, `natural`, and `freq` of the recorder.
- The scene functions, and the block of the main program that makes the probe frames.

The margins of the response plot are the numbers in the drawing function of the page. The thumb of a slider in Chrome is 16 pixels wide, so its center is 8 pixels from the end of the slider. The arrows of a number box were located on an enlarged screenshot. Each of these pixel numbers was then checked on the probe frames and by printing the state of the page after the action.

The viewport is chosen so that every control and picture of the page is in view without scrolling. The probe prints the height of the page for this purpose. For this page the viewport is 22 CSS pixels shorter than the page, and only empty space is cut. A page that needs scrolling needs scroll steps in its scene functions, which this program does not have.

The steps for a new page are these.

1. Write the narration script, one scene for each idea or control, and synthesize it. Listen to the result and correct the text before any picture is made.
2. Copy `capture.py`, change the page-specific parts listed above, and write one function for each scene.
3. Run the probe and look at the test frames.
4. Capture two or three scenes with the partial command, assemble them, and watch the result.
5. Run the full capture and the assembly.
6. Extract stills from the finished movie and look at one or more from each scene.

```
ffmpeg -ss 95 -i "Chladni Plate Animator walkthrough.mp4" -frames:v 1 still.png
```

A page without sound of its own needs no change to `assemble.py`. With an empty tone list, the sound track has the speech alone.

### Limits of the movie

- The open list of a menu is not drawn.
- The slider is moved through the page function `setFrequency`. The mouse does not drag the thumb.
- Claude cannot hear. The amplitudes of the voice and of the tone were set by the numbers given under Assembly and were not judged by ear. The agreement of each spoken sentence with the action on the screen was not judged by ear either.
- The match of speech and action is by sentence, as stated under Synchronization.
- `type_into` selects the old content of a box with the key that playwright names ControlOrMeta, which is Control on Linux and Windows and Command on a Mac. Only Linux was tried.

## History

- 16 December 2026. First page, a free square plate with a draggable drive point, a frequency slider, the node pattern, the response plot, and the mode chart. The display option for nodes and antinodes and the tone were added. The solver was generalized to six outlines and three edge conditions.
- 16 December 2026. First narration script, voice samples, and first movie, in which the view was enlarged on one part of the page after another.
- 17 December 2026. The page was named Chladni Plate Animator. The copyright line, the question mark button, and the information pane were added, and the notes below the displays were moved into the pane. The control panel was given three fixed rows.
- 17 December 2026. Second movie. The page is in view in every frame except the two title cards, with a panel of magnified views at the right. The aspect ratio box, the sides box, and the information pane each have a scene.
- 17 December 2026. Two fresh readers checked the texts and the folder. The captions no longer end at a decimal point, the probe and partial captures have their own folders, and the movie was captured and assembled again with these programs.

## Acknowledgments

Developed with assistance from Anthropic Claude.

MATLAB File Exchange submissions by the author are listed at [MATLAB Central File Exchange](https://www.mathworks.com/matlabcentral/fileexchange/?q=carlsmith&sort=date_desc_submitted).
