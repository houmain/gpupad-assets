
// Limit the search to this session's meshes, even when run headlessly.
if (!this.files) {
  const directory = app.sessionFileName.replace(/[^/\\]+$/, "")
  this.files = app.enumerateFiles(directory + "meshes/**/*.obj")
}

const meshTypes = [
  "Cylinder",
  "Icosahedron",
  "Dodecahedron",
  "Octahedron",
  "Tetrahedron",
]

const total = meshTypes.length + this.files.length
const index = app.frame % total

if (index < this.files.length) {
  app.callAction("import-obj", {
    fileName: this.files[index],
    name: "Mesh",
    group: app.session.findItem("Mesh"),
    indexed: true,
    dynamic: true,
    normalize: true,
    center: true,
  })
  console.log(`Wavefront OBJ (${index + 1}/${this.files.length}): '${this.files[index]}'`)
}
else {
  const meshType = meshTypes[index - this.files.length]
  app.callAction("generate-mesh", {
    name: "Mesh",
    group: app.session.findItem("Mesh"),
    indexed: true,
    dynamic: true,
    type: meshType,
    facetted: true,
  })
  console.log(`Generated mesh: ${meshType}`)
}
