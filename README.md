# Chladni Plate Animator

Copyright 2026 Duncan Carlsmith

A Chladni figure is the pattern that sand forms on a vibrating plate. The Chladni Plate Animator is a web page that computes the vibration of a thin plate driven at one point and draws the nodes and the antinodes. The outline of the plate, the condition at its edge, the drive point, and the driving frequency can be changed, and the pattern is redrawn at once.

The repository also has a narrated walkthrough movie of the page and a record of how the page and the movie were made, with every program, so that the process can be repeated for another page.

## See it

- The display page of the repository is at https://duncancarlsmith.github.io/ChladniPlateAnimator/ . The Animator, the movie, and the record are all on that page.
- The page itself is the file `ChladniPlateAnimator.html`. Download it and open it in a web browser. No installation and no server is needed.
- The movie is the file `Chladni Plate Animator walkthrough.mp4`, with captions in the `.srt` file of the same name.

## How it was made

The file `ChladniPlateAnimator_readme.md` is the full record. Its two main sections are The page and The movie.

- The page. The method of the calculation, the source files, the build command, and the checks against reference values.
- The movie. The narration script, the synthetic voice, the scripted capture of the page in a browser without a window, and the method by which the capture program fits the picture to the voice. The assembly with ffmpeg and the steps for another page follow.

## Folders

- `source/` has the files from which the page is built.
- `tests/` has the checks of the solver and of the page, with their results.
- `movie/` has the narration script, the three programs that make the movie, the sound file of each scene, and the list of frames.
- `site/` has the styles, the script, and the short pages of the display page `index.html`.

## Licenses

The programs are under the BSD 3-Clause License, file `LICENSE`. The text, the narration, the sound files, the movie, and its captions are under the Creative Commons Attribution 4.0 International license. The file `NOTICE.md` has the details.

## Acknowledgments

Developed with assistance from Anthropic Claude.

MATLAB File Exchange submissions by the author are listed at [MATLAB Central File Exchange](https://www.mathworks.com/matlabcentral/fileexchange/?q=carlsmith&sort=date_desc_submitted).
