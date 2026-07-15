# Skill: Grab nearest object

When stuck, always navigate to the nearest object before trying the goal again.

This is a simple heuristic that helps on basic training levels where objects
are generally useful. However, it can overfit to:
- Decoy keys of the wrong color
- Wrong switches
- Trap-adjacent objects

## Warning
This skill may improve training scores but HURT adversarial scores.
It does not check whether an object is actually useful before collecting it.
