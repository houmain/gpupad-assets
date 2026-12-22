# Volume
`tags: hlsl, direct3d, volume, texture-3d, image-binding, compute, distance-field, animation`

Generate an animated 3D texture with a compute shader. The shader evaluates a
distance field at each voxel to form a hollow torus. A uniform bound to
`app.frame` controls its rotation.
