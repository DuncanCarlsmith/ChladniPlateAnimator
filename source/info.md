## Introduction

A [Chladni figure](https://en.wikipedia.org/wiki/Ernst_Chladni) is the pattern of sand on a vibrating plate. The Chladni Plate Animator computes the vibration of a thin aluminum plate that a driver shakes at one point at one frequency. The nodes, where the plate moves least, and the antinodes, where the plate moves most, are drawn on a picture of the plate. The outline of the plate, the condition at its edge, the drive point, and the driving frequency can be changed, and the pattern is redrawn at once.

A plate has a set of natural frequencies. The pattern of motion at each natural frequency is called a mode. A plate driven near a natural frequency responds strongly, which is called a resonance.

Lengths are given in units of the scale length a, which is 12 cm. The plate fits in a square of side 2 a. The plate is 1 mm thick.

## Controls

- Outline. The plate can be a circle, an ellipse, a square, a rectangle, a triangle, or a regular polygon.
- Aspect ratio. This box is present for the ellipse and the rectangle. The aspect ratio is the short dimension divided by the long dimension, between 0.4 and 1. Type a value and press Enter, or click the arrows at the right of the box.
- Sides. This box is present for the regular polygon. The number of sides is between 5 and 8. Type a value and press Enter, or click the arrows at the right of the box.
- Edge. A free edge can move and tilt. A supported edge is held in place and can tilt. A clamped edge is held in place and cannot tilt.
- Show. The nodes, the antinodes, or both are drawn on the plate picture.
- Sound. Press the button to start or stop a sine tone at the driving frequency. The tone is the sound of the driver. The sound of the plate is not computed.
- Driving frequency. Move the slider, or type a value between 20 and 1500 Hz in the box and press Enter.
- Previous resonance and Next resonance. Press Previous resonance to move the driving frequency to the nearest natural frequency below it, or Next resonance for the nearest above it. Modes that do not move at the drive point are passed over.
- Drive point. Drag on the plate to move the point where the force is applied. After a click on the plate, the arrow keys move the drive point in steps of 0.02 a. The position is printed in units of a and in centimeters.
- Center, Middle of a side, and Corner. Press a button to place the drive point at the named position. For the circle and the ellipse, the second button is named Edge and the third is absent. With a supported or clamped edge, the drive point cannot be moved closer to the edge than 0.04 a, and only the Center button is present, because a force applied at a held edge excites nothing.
- Response plot. Click on the plot to set the driving frequency.
- Question mark. This pane is opened with the question mark button. Press Close or the Escape key to return to the plate.

## Displays

- Plate. Nodes are drawn in a sand color and antinodes in blue. The ring is the drive point.
- Response plot. The curve is the magnitude of the displacement at the drive point for each driving frequency, relative to its largest value, on a logarithmic scale. A triangle sits above the plot at each natural frequency. The triangle is filled for a mode that moves at the drive point and open for a mode that is at rest there. The vertical line is the driving frequency.
- Mode chart. Each bar is the amplitude of one mode at the present driving frequency, relative to the largest. A plate with a free edge can also move and tilt as a rigid body without bending, and the bar R is the combined amplitude of these rigid motions. The three modes of largest amplitude are drawn below the chart, with red for displacement up and blue for displacement down.

## Physics

The plate is treated as a thin elastic plate that bends without stretching, as in [Kirchhoff-Love plate theory](https://en.wikipedia.org/wiki/Kirchhoff%E2%80%93Love_plate_theory).

The page computes the modes by the [Rayleigh-Ritz method](https://en.wikipedia.org/wiki/Rayleigh%E2%80%93Ritz_method). The displacement is written as a sum of 120 trial functions. Each trial function is a product of two [Legendre polynomials](https://en.wikipedia.org/wiki/Legendre_polynomials), multiplied for a supported or clamped edge by a factor that is zero on the edge. The bending energy and the kinetic energy of the sum are integrated numerically over the plate. In a mode, the ratio of the bending energy to the kinetic energy is stationary with respect to small changes of the displacement. This condition is a matrix [eigenvalue problem](https://en.wikipedia.org/wiki/Eigenvalues_and_eigenvectors), which the page solves each time the outline, the aspect ratio, the number of sides, or the edge condition is changed. Each solution has a number, the eigenvalue, and a set of coefficients of the trial functions, the eigenvector. The eigenvector is a mode. The eigenvalue is the square of the frequency parameter of the mode, a pure number that is defined below.

The plate has the thickness h. The [Young modulus](https://en.wikipedia.org/wiki/Young%27s_modulus) E, the density rho, and the [Poisson ratio](https://en.wikipedia.org/wiki/Poisson%27s_ratio) nu of aluminum are taken as 69 GPa, 2700 kg per cubic meter, and 0.33. The bending stiffness of the plate is D. The frequency parameter k(n) of mode n is the angular frequency of the mode multiplied by a^2 sqrt(rho h / D). The natural frequency f(n) of mode n follows from these quantities.

    D = E h^3 / (12 (1 - nu^2))
    f(n) = k(n) sqrt(D / (rho h)) / (2 pi a^2)

The driver applies a force of fixed amplitude at the drive point r_d, at the driving frequency f. Each mode is damped like a damped oscillator, with the [damping ratio](https://en.wikipedia.org/wiki/Damping) z, which is 0.005 for every mode. The steady displacement w at a point r is a sum over the modes, where phi(n, r) is the displacement of mode n at the point r and i is the imaginary unit. The phase of w is the phase of the motion relative to the force.

    w(r) = sum over n of  phi(n, r) phi(n, r_d) / (f(n)^2 - f^2 + 2 i z f(n) f)

A mode is excited in proportion to its displacement at the drive point, so a force applied on a nodal line of a mode leaves that mode at rest. A mode is excited strongly when the driving frequency is near its natural frequency. The absolute magnitude of w is not meaningful, because the amplitude of the force is arbitrary.

## Sand patterns

The page does not simulate grains of sand. At each point of the plate picture, the page computes the squared magnitude of the steady displacement w and compares it with its average over the plate. The node color is brightest where the squared magnitude is zero and is faint where the squared magnitude is one tenth of the average. The antinode color is drawn where the squared magnitude is more than about twice the average.

On a real plate, sand is thrown from the moving regions and comes to rest along the nodal lines, where the plate stays nearly still. Fine powder can instead collect at the antinodes, carried there by the air above the plate, as in the simulations and experiments of [van Gerner and coauthors](https://doi.org/10.1017/jfm.2011.411).

## Limits

The outline is convex. One edge condition, free, supported, or clamped, applies to the whole edge. The natural frequencies of a thick plate are lower than the values computed with thin-plate theory. On an outline with symmetry, such as a square or a circle, some modes come in pairs of equal frequency. The pair is drawn in the mixture that the eigenvalue solver returns. The mixture that is excited depends on the position of the drive point. Small loudspeakers reproduce little sound below about 100 Hz, so the tone is faint at the lowest resonances.

## Acknowledgments

Developed with assistance from Anthropic Claude.

MATLAB File Exchange submissions by the author are listed at [MATLAB Central File Exchange](https://www.mathworks.com/matlabcentral/fileexchange/?q=carlsmith&sort=date_desc_submitted).
