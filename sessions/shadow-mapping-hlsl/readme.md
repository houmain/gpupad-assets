# Shadow Mapping
`tags: hlsl, direct3d, shadow-mapping, depth-texture, comparison-sampler, multipass, indexed-draw`
`dependencies: libs/gl-matrix`

Use shadow mapping to shade a textured helmet. The first draw records depth from
the light's viewpoint. The second uses a comparison sampler to test which
surfaces are in shadow.
