const { OrbitCamera, perspective } = app.loadLibrary("orbit-camera")
this.camera = new OrbitCamera({ radius: 50 })
this.perspective = perspective
