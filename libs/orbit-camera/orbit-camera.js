"use strict"

// Based on https://www.mbsoftworks.sk/tutorials/opengl4/026-camera-pt3-orbit-camera/ (MIT license)
const { mat4 } = app.loadLibrary("gl-matrix")

class OrbitCamera {
  constructor({ center = [0, 0, 0], up = [0, 1, 0], radius = 5, minRadius = 3,
                azimuth = 0.5, polar = 0.2, invertY = false } = {}) {
    this.center = center
    this.up = up
    this.radius = radius
    this.minRadius = minRadius
    this.azimuth = azimuth
    this.polar = polar
    this.invertY = invertY
  }

  update() {
    const mouse = app.mouse
    if (mouse.buttons[Qt.LeftButton] == 1) {
      this.azimuth = (this.azimuth + 2 * mouse.delta[0]) % (2 * Math.PI)
      const limit = Math.PI / 2 - 0.001
      const angle = this.polar + (this.invertY ? 2 : -2) * mouse.delta[1]
      this.polar = Math.max(-limit, Math.min(limit, angle))
    }
    if (mouse.buttons[Qt.RightButton] == 1)
      this.radius = Math.max(this.minRadius, this.radius + mouse.delta[1])
    return this.getViewMatrix()
  }

  getEye() {
    const horizontal = this.radius * Math.cos(this.polar)
    return [
      this.center[0] + horizontal * Math.cos(this.azimuth),
      this.center[1] + this.radius * Math.sin(this.polar),
      this.center[2] + horizontal * Math.sin(this.azimuth),
    ]
  }

  getViewMatrix() {
    return mat4.lookAt(mat4.create(), this.getEye(), this.center, this.up)
  }
}

function perspective(fovy, aspect, near, far) {
  return mat4.perspective(mat4.create(), fovy, aspect, near, far)
}

module.exports = { OrbitCamera, perspective }
