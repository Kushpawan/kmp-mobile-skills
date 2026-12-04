---
# The device and Apple silicon simulator targets stay.
type: regex
target:
  source: file
  path: shared/build.gradle.kts
pattern: 'iosArm64\(\)[\s\S]*iosSimulatorArm64\(\)'
---
