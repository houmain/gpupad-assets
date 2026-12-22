# Nonuniform Indexing
`tags: glsl, vulkan, nonuniform-indexing, descriptor-indexing, sampler-array, texture`

Select textures independently for each fragment with Vulkan descriptor indexing.
The fragment shader uses `nonuniformEXT` to sample a different element of a
sampler array on each half of the screen.
