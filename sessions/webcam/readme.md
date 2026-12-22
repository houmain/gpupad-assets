# Camera
`tags: glsl, opengl, media, camera, webcam, streaming, texture, edge-detection, derivatives, video`

Use a live camera feed as a texture. A fragment shader detects edges by
measuring brightness changes between neighboring pixels with `dFdx` and `dFdy`.
