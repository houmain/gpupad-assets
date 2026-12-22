# Ray Tracing
`tags: hlsl, direct3d, ray-tracing, path-tracing, acceleration-structure, shader-table, custom-actions, accumulation`
`dependencies: actions/generate-mesh, libs/gl-matrix`

Render a mesh with progressive ray tracing. A script runs Generate Mesh to build
a trefoil knot and adds its triangles to an acceleration structure. Successive
TraceRays calls accumulate samples to reduce noise.
