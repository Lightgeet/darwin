# How the replay works

Start with a generation winner from the [training API](api.md). A 15-second trial at 20 recorded poses per second produces 301 frames, including the starting pose. A browser at 60 Hz needs roughly three times as many frames to keep motion smooth.

The [scene renderer](../web/src/scene.js) uses the replay clock to choose two adjacent frames and interpolate their positions and angles. For example, 0.125 seconds × 20 frames per second is frame 2.5. The pose is halfway between frames 2 and 3. The contact flags stay at their most recent recorded value. Scrubbing and changing playback speed leave training results untouched.

## Drawing the robot

Pymunk uses positive y upward, while Canvas draws positive y downward. The renderer flips the y displacement and negates the torso rotation. It attaches each leg at its hip, 0.38 units to either side of the center and 0.18 units below it. Each recorded leg angle is absolute. To rotate a leg in the already rotated torso coordinate system, apply the torso angle minus the leg angle.

The visible shell, antenna, lights and joints are decorative. The physics engine uses a box and two capsules. The drawing assumes the hip pivots stay connected, so it omits tiny solver errors and brief movement between recorded poses.

## Following the course

The camera tracks the torso horizontally. Its height follows the ground underneath the robot. On the uphill course, subtracting 0.06 × horizontal position from torso height keeps the ground in frame as the robot climbs. The ruler labels measure horizontal displacement in simulation units. The flag marks zero.

The mountains and trees move more slowly than the foreground to create depth. They are cached in separate offscreen canvases and rebuilt on resize. Neither layer enters the robot's sensors.

Run `npm --prefix web test` to check frame boundaries, interpolation, high-density displays, slope labels and joint angles.
