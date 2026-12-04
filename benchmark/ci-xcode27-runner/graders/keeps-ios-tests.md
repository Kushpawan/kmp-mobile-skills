---
# The iOS job still links and runs the simulator tests.
type: regex
target:
  source: file
  path: .github/workflows/ci.yml
pattern: 'iosSimulatorArm64Test'
---
