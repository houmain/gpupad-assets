const { OrbitCamera, perspective } = app.loadLibrary("orbit-camera")
this.camera = new OrbitCamera({ radius: 1000, minRadius: 500 })
this.perspective = perspective

const { mat4 } = app.loadLibrary("gl-matrix")
this.multiply = (view, projection) => mat4.multiply(mat4.create(), projection, view)
this.invert = matrix => mat4.invert(mat4.create(), matrix)
