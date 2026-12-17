# GPUpad assets

This repository contains installable assets for [GPUpad](https://github.com/houmain/gpupad).

Each directory below `sessions`, `actions`, or `libs` contains a `readme.md`
and its installable files. It may additionally provide `preview.png` for display
in GPUpad's Asset Browser.

The release workflow publishes one installable ZIP per asset, a `catalog.zip`
containing every README and preview, and a `catalog.json` containing all
machine-readable metadata and the catalog bundle checksum.

Asset IDs are kebab-case directory names. An action and a library may share
an ID. List dependencies by collection and ID immediately after the tags in
`readme.md`. For example, `actions/generate-mesh/readme.md` starts with

```markdown
# Generate Mesh
`tags: geometry, mesh, procedural`
`dependencies: libs/generate-mesh`
```

Dependencies are optional and comma-separated. A session can declare
`dependencies: actions/generate-mesh, actions/import-obj` to install both
actions and their libraries. Run `python tools/assets.py validate` to check
the dependency graph.

## Native libraries

Put a `CMakeLists.txt` beside `module.cpp` in `libs/<id>/`. The Asset Browser
configures this project with `GPUPAD_INCLUDE_DIR` pointing to the directory
containing GPUpad's `dllreflect.h`. Export functions with
`DLLREFLECT_BEGIN()`, `DLLREFLECT_FUNC(...)` and `DLLREFLECT_END()`.
Keep generated binaries out of the source package.

The Asset Browser uses CMake and a local compiler toolchain to build the
project in Release mode during installation. Each project sets its own
requirements. Build a module named `<id>` with an empty prefix and leave
the output directory to GPUpad. The resulting `<id>.dll` on Windows or
`<id>.so` on Linux sits alongside `module.cpp`. Scripts load it with
`app.loadLibrary("<id>")`.
