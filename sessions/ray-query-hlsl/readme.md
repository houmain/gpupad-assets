# Ray Query
`tags: hlsl, direct3d, ray-tracing, ray-query, inline, compute, acceleration-structure`

Trace rays directly inside a compute shader with an inline ray query. A script
supplies a triangle for the acceleration structure. The shader casts one ray per
pixel and colors hits orange.
