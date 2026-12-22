# Order-independent transparency
`tags: hlsl, direct3d, order-independent-transparency, blending, multipass, linked-list, storage-buffer, instancing, orbit-camera, mouse`
`dependencies: libs/orbit-camera`

Render translucent cubes in any order. One pass collects fragments per pixel.
Another sorts and blends them by depth.

[Shaders from KDGpu (MIT)](https://github.com/KDAB/KDGpu/tree/main/assets/shaders/examples/compute_oit_transparency)
