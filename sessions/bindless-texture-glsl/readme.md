# Bindless Texture
`tags: glsl, opengl, bindless-texture, device-handle, storage-buffer, sampler, javascript`

Sample multiple textures through bindless OpenGL handles in one draw. A script
writes the handles to a storage buffer, and the fragment shader selects a
texture for each half of the image.
