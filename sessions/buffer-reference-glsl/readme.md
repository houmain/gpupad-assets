# Buffer Reference
`tags: glsl, vulkan, buffer-reference, device-address, device-handle, push-constants, javascript`

Access a Vulkan buffer directly by its device address. A script retrieves the
address with `getDeviceHandle()` and passes it to the vertex shader as a push
constant to look up vertex colors.
