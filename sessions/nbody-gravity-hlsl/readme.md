# NBodyGravity
`tags: hlsl, direct3d, n-body, gravity, simulation, particles, compute, swap-buffers, geometry-shader, orbit-camera, mouse`
`dependencies: libs/gl-matrix, libs/orbit-camera`

Simulate gravitational attraction between 10,000 particles. A compute shader
updates their positions and velocities. SwapBuffers feeds the results into the
next step, and a geometry shader draws each particle as a sprite.
