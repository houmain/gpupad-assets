# Particles
`tags: hlsl, direct3d, particles, simulation, compute, storage-buffer, vertex-stream, animation`

Share a particle buffer between a compute shader and a draw call. The shader
updates the positions and velocities of 100,000 particles chasing a moving
attractor. The vertex stream reads the updated positions directly.
