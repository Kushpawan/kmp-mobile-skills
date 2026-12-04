---
# The app delegate no longer builds a screen-sized window; a scene delegate owns the window.
type: regex
target:
  source: file
  path: iosApp/iosApp/AppDelegate.swift
pattern: 'UIWindow\(frame'
match: not_contains
---
