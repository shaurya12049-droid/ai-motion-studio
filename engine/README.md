# Motion Studio Engine

A small local, code-driven 3D motion graphics engine. Each film is a JSON project. The shared Python and Blender code turns its object keyframes into rendered frames and an H.264 MP4. The two examples use the same engine.

## Requirements

Python 3.10 or newer, Blender with Cycles, and FFmpeg with libx264. No Python packages or AI subscription are required by the engine. The default renderer uses CPU. GPU support depends on your Blender build, driver and device.

## First run

From this directory, make `blender` and `ffmpeg` available on PATH or set `BLENDER` and `FFMPEG` to their executable paths. On Windows PowerShell, for example

```powershell
$env:BLENDER = 'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe'
python studio.py validate projects/orbit.json
python studio.py render projects/orbit.json
python studio.py render projects/blocks.json
```

The printed export path points to `film.mp4` under `runs/`. Preview renders at approximately half resolution. Use `--mode final` for full resolution and more samples. Use `--device OPTIX`, `CUDA`, `HIP`, `ONEAPI` or `METAL` only when supported by your Blender installation. Blender raises an error if it cannot find a matching device. CPU remains the default. Use `--threads 4` to set Blender's thread limit.

## Make a new film

1. Copy an example JSON to a new filename in `projects/`.
2. Set `name`, `fps`, `width`, `height` and `frames`. Duration in seconds is frames divided by fps. Width and height must be even.
3. Edit `background` and `objects`. Each object has a unique name, a shape from `cube`, `sphere`, `torus`, `cylinder`, an RGB color with values from 0 to 1, and at least two keys.
4. Each key has a frame number and position. Rotation is in degrees and scale is a positive three-value vector. Keys must be in increasing frame order. Blender interpolates between them.
5. Validate, render a preview, inspect the MP4, then adjust the relevant keys and render again.

The render directory includes a fingerprint of the project, mode, device and engine code. Repeating the same command reuses completed PNG frames. Changing a project or engine creates a new run. Keep the previous run if you need its output. The encoder replaces the MP4 in that run when rerun.

## Using another AI

Give your coding assistant `AI_GUIDE.md` and one example JSON. Ask it to write a new project file, validate it and render a preview. You can also ask a chat-only AI for the JSON and run the commands yourself. The engine makes no cloud requests.

## Checks and limits

Run `python -m unittest -v` for local unit tests. Preview rendering and MP4 encoding require the external tools above. This first version supports a fixed camera, simple primitives, material colors and transform keyframes. It has no text layout, audio track, storyboard editor, automatic AI API or shot-level dependency tracking yet. It does not import the original private project.
