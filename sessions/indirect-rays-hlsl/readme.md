# Indirect Rays
`tags: hlsl, direct3d, indirect, ray-tracing, trace-rays-indirect, compute, compute-indirect, argument-buffer`

Compare indirect ray tracing and compute dispatches. A compute shader writes
dimensions to an argument buffer shared by TraceRaysIndirect and
ComputeIndirect. Inspect the result buffers to compare invocation counts.
