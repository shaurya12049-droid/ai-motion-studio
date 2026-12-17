"""Local motion production CLI. Python 3.10+, Blender and FFmpeg required for render."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parent


def load_project(path):
    data = json.loads(Path(path).read_text(encoding='utf-8'))
    return validate_data(data)


def validate_data(data):
    if not isinstance(data.get('name'), str) or not data['name'].strip():
        raise ValueError('name must be a nonempty string')
    for key, low, high in [('fps', 1, 60), ('width', 16, 3840), ('height', 16, 2160), ('frames', 2, 3600)]:
        v = data.get(key)
        if type(v) is not int or not low <= v <= high:
            raise ValueError(f'{key} must be an integer from {low} to {high}')
    if data['width'] % 2 or data['height'] % 2:
        raise ValueError('width and height must be even for H.264')
    if not isinstance(data.get('objects'), list) or not data['objects']:
        raise ValueError('objects must be a nonempty list')
    names = set()
    for obj in data['objects']:
        if not isinstance(obj.get('name'), str) or obj['name'] in names:
            raise ValueError('object names must be unique strings')
        names.add(obj['name'])
        if obj.get('shape') not in ('cube', 'sphere', 'torus', 'cylinder'):
            raise ValueError('unsupported shape')
        color = obj.get('color')
        if not isinstance(color, list) or len(color) != 3 or any(type(c) not in (int, float) or not 0 <= c <= 1 for c in color):
            raise ValueError('color must contain three values from 0 to 1')
        keys = obj.get('keys')
        if not isinstance(keys, list) or len(keys) < 2:
            raise ValueError('each object needs at least two keyframes')
        previous = 0
        for key in keys:
            f = key.get('frame')
            if type(f) is not int or not previous < f <= data['frames']:
                raise ValueError('keyframes must be increasing and within the film')
            previous = f
            for field, default in [('position', None), ('rotation', [0, 0, 0]), ('scale', [1, 1, 1])]:
                v = key.get(field, default)
                if not isinstance(v, list) or len(v) != 3 or any(type(x) not in (int, float) or not math.isfinite(x) for x in v):
                    raise ValueError(f'{field} must be a three-number vector')
                if field == 'scale' and any(x <= 0 for x in v):
                    raise ValueError('scale must be positive')
    return data


def executable(value, env, fallback):
    candidate = value or os.environ.get(env) or shutil.which(fallback)
    if not candidate or not Path(candidate).is_file():
        raise ValueError(f'{fallback} not found. Set {env} to its executable path.')
    return str(candidate)


def fingerprint(data, mode, device='CPU'):
    h = hashlib.sha256(json.dumps([data, mode, device], sort_keys=True).encode())
    for f in ('studio.py', 'scene.py'):
        h.update((ROOT / f).read_bytes())
    return h.hexdigest()[:16]


def run_command(args):
    subprocess.run([str(x) for x in args], check=True)


def render(project, args):
    data = load_project(project)
    blender = executable(args.blender, 'BLENDER', 'blender')
    ffmpeg = executable(args.ffmpeg, 'FFMPEG', 'ffmpeg')
    out = Path(args.output).resolve() / (Path(project).stem + '-' + fingerprint(data, args.mode, args.device))
    frames = out / 'frames'
    frames.mkdir(parents=True, exist_ok=True)
    config = out / 'project.json'
    config.write_text(json.dumps(data, indent=2), encoding='utf-8')
    missing = [i for i in range(1, data['frames'] + 1) if not valid_png(frames / f'f_{i:04d}.png')]
    if missing:
        run_command([blender, '--factory-startup', '-b', '-t', str(args.threads), '--python-exit-code', '1', '-P', ROOT / 'scene.py', '--', config, frames, args.mode, args.device, ','.join(map(str, missing))])
    if any(not valid_png(frames / f'f_{i:04d}.png') for i in range(1, data['frames'] + 1)):
        raise RuntimeError('Render incomplete. Run again to resume missing frames.')
    dest = out / 'film.mp4'
    temp = out / 'film.partial.mp4'
    run_command([ffmpeg, '-hide_banner', '-loglevel', 'error', '-y', '-framerate', str(data['fps']), '-i', frames / 'f_%04d.png', '-frames:v', str(data['frames']), '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', temp])
    temp.replace(dest)
    print(f'Export: {dest}')
    return dest


def valid_png(path):
    try:
        with path.open('rb') as f:
            if path.stat().st_size <= 32 or f.read(8) != b'\x89PNG\r\n\x1a\n':
                return False
            f.seek(-12, 2)
            return f.read(8) == b'\x00\x00\x00\x00IEND'
    except OSError:
        return False


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest='command', required=True)
    check = subs.add_parser('validate')
    check.add_argument('project')
    p = subs.add_parser('render')
    p.add_argument('project')
    p.add_argument('--mode', choices=['preview', 'final'], default='preview')
    p.add_argument('--output', default=str(ROOT / 'runs'))
    p.add_argument('--blender')
    p.add_argument('--ffmpeg')
    p.add_argument('--threads', type=int, default=4)
    p.add_argument('--device', choices=['CPU', 'CUDA', 'OPTIX', 'HIP', 'ONEAPI', 'METAL'], default='CPU')
    args = parser.parse_args()
    try:
        if args.command == 'validate':
            data = load_project(args.project)
            print(f"Valid: {data['name']} ({data['frames']} frames at {data['fps']} fps)")
        else:
            if args.threads < 1:
                raise ValueError('threads must be positive')
            render(args.project, args)
    except (ValueError, KeyError, TypeError, OSError, RuntimeError, subprocess.CalledProcessError) as e:
        print(f'Error: {e}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
