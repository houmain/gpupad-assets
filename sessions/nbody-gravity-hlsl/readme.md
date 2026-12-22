# NBodyGravity
`tags: hlsl, direct3d, n-body, gravity, simulation, particles, compute, swap-buffers, geometry-shader`

Simulate gravitational attraction between 10,000 particles. A compute shader
updates their positions and velocities. SwapBuffers feeds the results into the
next step, and a geometry shader draws each particle as a sprite.
