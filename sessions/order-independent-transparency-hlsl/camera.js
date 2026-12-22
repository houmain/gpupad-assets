const { OrbitCamera, perspective } = app.loadLibrary("orbit-camera")
this.camera = new OrbitCamera({ radius: 50, invertY: true })
this.perspective = perspective
