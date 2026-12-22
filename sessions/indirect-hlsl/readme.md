# Indirect
`tags: hlsl, direct3d, indirect, compute, compute-indirect, draw-indirect, argument-buffer, vertex-buffer`

Control compute and draw calls with GPU-generated arguments. A compute shader
writes the workgroup and vertex counts to one buffer. ComputeIndirect and
DrawIndirect use those counts to render a grid of triangles.
