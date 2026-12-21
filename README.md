# Bellweather

Double-click **Bellweather.app** to walk through the village on this Mac. The app is self-contained. Open **Bellweather.blend** to work with the model in Blender. Use Rendered shading in camera view to preview the lighting.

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

Follow the cobblestones around the Christmas tree. Walk up to a wreath on any of the seven front doors and it will swing open. Explore the chapel, Holly Inn, bath house, fire station, school, florist and bakery. The rooms are on the ground floor. The towers and upper façades are decorative.

Follow the south road to the mountains to bring up the exit prompt. Choose **Quit game** to close Bellweather or **Keep exploring** to stay. Esc also keeps you in the village. Walk back up the road and return to its end to bring up the prompt again.

The instrumental arrangement of “Silent Night” fades in automatically. The music softens as you walk and as you approach a fireplace. You can leave the wind, footsteps and crackling fires on while the music is paused.

## Source

- Blender 5.3 holds the editable village, lighting rig and postcard camera. Building parts are grouped by collection. Each front door has a separate mesh with its origin at the hinge.
- Open `game/project.godot` in Godot 4.7.2 and run the main scene for the interactive sky, snow, chimney smoke, sound, lighting and movement. The game uses the exported `game/village.glb` and `game/layout.json`. The map uses Blender's X and Y axes in metres. Godot maps those to X and negative Z.
- To regenerate the original artwork on this Mac, run the commands below from this folder. The Blender command replaces the scene, exported geometry and layout. Back up manual edits first. The generation script uses Georgia Bold from macOS and converts the signage to meshes.

```sh
/Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup --python-exit-code 1 --python model/village.py
python3 model/sound.py
/Applications/Blender.app/Contents/Resources/5.3/python/bin/python3.13 model/carol.py
/Applications/Godot.app/Contents/MacOS/Godot --path game --headless --import
/Applications/Godot.app/Contents/MacOS/Godot --path game --headless -- --check
/Applications/Godot.app/Contents/MacOS/Godot --path game --headless --export-release macOS "$PWD/Bellweather.app"
```

The macOS preset uses local ad hoc signing. The app is intended for local use and has not been notarized for distribution.
