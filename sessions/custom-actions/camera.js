const { OrbitCamera, perspective } = app.loadLibrary("orbit-camera")
this.camera = new OrbitCamera({ invertY: true })
this.perspective = perspective
