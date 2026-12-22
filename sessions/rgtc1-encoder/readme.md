# RGTC1 Encoder
`tags: glsl, opengl, rgtc1-encoder, texture-compression, bc4, compute, copy-texture`

Encode a texture in the single-channel RGTC1 format on the GPU. A compute shader
packs each 4×4 block of grayscale values into two 32-bit words. CopyTexture
transfers the blocks to the compressed texture.
