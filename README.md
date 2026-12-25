# Carolton

Double-click **Carolton.app** to walk through the village on this Mac. The app is self-contained. Open **Carolton.blend** to work with the model in Blender. Use Rendered shading in camera view to preview the lighting.

![The square at twilight](previews/postcard.png)

## Walking

| Control | Action |
| --- | --- |
| W A S D | Walk |
| Mouse or arrow keys | Look around |
| Shift | Walk faster |
| Esc | Release the mouse and pause walking |
| Click | Resume walking |
| F11 | Toggle full screen |
| M | Toggle all sound |
| N | Pause or resume just the music |
| + / − | Raise or lower the music by 2 dB for this session |
| R | Return to the starting view |
| Command + Q | Quit |

Follow the cobblestones around the Christmas tree. Walk up to any entrance and the doors will swing open. Explore the twin-tower chapel, Punch & Judy Puppet Theater, Allsop’s Brew House, Carolton Village Fire Station, Carolton Elementary, Netties Nursery and Wickets Inn. The fire station has two entrances, the small front door and the red engine bay. Inside Netties Nursery, turn left through the arch to visit the greenhouse. The rooms are on the ground floor. The towers and upper façades are decorative.

Open the [building gallery](previews/buildings/index.html) to see the seven buildings and gazebo modeled from close-up photographs.

Follow the south road toward the mountains. Take the short path on the right and climb the gazebo steps for a view back toward the Christmas tree.

Continue to the end of the south road to bring up the exit prompt. Choose **Quit game** to close Carolton or **Keep exploring** to stay. Esc also keeps you in the village. Walk back up the road and return to its end to bring up the prompt again.

The instrumental arrangement of “Silent Night” fades in automatically. The music softens as you walk and as you approach a fireplace. You can leave the wind, footsteps and crackling fires on while the music is paused.

## Rendering

Carolton uses Godot Forward+ and a scene-linear, 2048 × 1024 OpenEXR sky. The sky lights the village and supplies the distant reflections. Screen-space reflections pick up moving detail. Local cubemaps fill in reflections outside the camera view, with box projection inside each building. These are real-time approximations, so offscreen reflections can differ from the live scene.

`model/finish.py` builds the HDR panorama, projects the surface coordinates in metres and generates ten sets of seamless normal and roughness maps. The Blender file packs its images. The glTF export embeds the surface maps, including a separate occlusion map baked from the static geometry around the snowfield. `game/surfaces.gd` builds filtered mip levels when Godot imports the scene.

`game/lighting.gd` sets up the sky, shadowed moon, local probes, atmospheric scattering, screen-space lighting, AgX tone mapping and bloom. Nearby street lamps also cast shadows. Temporal anti-aliasing and the depth-aware shutter pass use motion vectors from the renderer. The shutter operates on the HDR image before UI composition. Large windows scale the 3D view to target about 1.44 million pixels while the interface stays at display resolution.

To check material coverage and measure the walk into the square, run the following command with the game window visible. It warms up for 120 frames and measures the next 240 with vertical sync off.

```sh
/Applications/Godot.app/Contents/MacOS/Godot --path game --windowed --resolution 1440x900 --disable-vsync --audio-driver Dummy --script "$PWD/tests/render_walk.gd"
```

Godot 4.7.2 on Metal reports seven unreleased texture handles at shutdown when reflection probes are enabled. This occurred with one probe and with all ten, including runs with the motion compositor disabled.

## Source

- Blender 5.3 holds the editable village, lighting rig and postcard camera. Building parts are grouped by collection. Each front door has a separate mesh with its origin at the hinge.
- Open `game/project.godot` in Godot 4.7.2 and run the main scene for the interactive sky, snow, chimney smoke, sound, lighting and movement. The game uses the exported `game/village.glb` and `game/layout.json`. The map uses Blender's X and Y axes in metres. Godot maps those to X and negative Z.
- To regenerate the original artwork on this Mac, run the commands below from this folder. The Blender command replaces the scene, exported geometry and layout. Back up manual edits first. The generation script uses Georgia Bold from macOS and converts the signage to meshes.

```sh
/Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup --python-exit-code 1 --python model/village.py
/Applications/Blender.app/Contents/MacOS/Blender --background Carolton.blend --python-exit-code 1 --python model/portraits.py
python3 model/sound.py
/Applications/Blender.app/Contents/Resources/5.3/python/bin/python3.13 model/carol.py
/Applications/Godot.app/Contents/MacOS/Godot --path game --headless --import
/Applications/Godot.app/Contents/MacOS/Godot --path game --headless -- --check
/Applications/Godot.app/Contents/MacOS/Godot --path game --headless --export-release macOS "$PWD/Carolton.app"
```

The macOS preset uses local ad hoc signing. The app is intended for local use and has not been notarized for distribution.
