# Stencil Buffer
`tags: hlsl, direct3d, stencil-buffer, masking, multipass, animation`

Use a stencil buffer to mask a second draw call. A moving circle increments the
stencil values along a spiral path. The second pass fills the marked pixels with
an animated gradient.
