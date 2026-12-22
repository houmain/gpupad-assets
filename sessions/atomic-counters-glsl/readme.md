# Atomic Counters
`tags: glsl, opengl, atomic-counters, compute, storage-buffer, image-store, texture-buffer`

Compare OpenGL atomic counters with atomic additions in a shader storage buffer.
A compute shader uses the value returned by `atomicAdd` to choose where each
invocation writes in a texture buffer.
