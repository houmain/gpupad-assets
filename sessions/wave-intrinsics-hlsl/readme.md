# Wave Intrinsics
`tags: hlsl, direct3d, wave-intrinsics, compute, reduction, prefix-sum, compaction, storage-buffer`

Use HLSL wave intrinsics for parallel reduction and stream compaction. A compute
shader sums 64 input values and packs the even thread indices into the Results
buffer.
