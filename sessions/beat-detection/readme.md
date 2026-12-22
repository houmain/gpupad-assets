# Beat Detection
`tags: glsl, opengl, media, audio, audio-spectrum, beat-detection, fft, multipass, swap-textures`

Detect beats in ten frequency bands of an audio track. One draw call compares
the spectrum with a running baseline. A second plots the beat history using
textures that swap after each frame.
