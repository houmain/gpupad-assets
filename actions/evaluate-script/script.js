"use strict"

if (app.currentEditor?.type !== "Script")
  throw new Error("Open a JavaScript file first.")

app.evaluateScript(app.currentEditor.fileName)
