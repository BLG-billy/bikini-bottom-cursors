"""Action-specific body poses and extra marks for the cursor animation frames."""
from __future__ import annotations

import math
from dataclasses import dataclass
from PIL import Image

@dataclass(frozen=True)
class Pose:
    dx: float = 0
    dy: float = 0
    wide: float = 1
    tall: float = 1
    angle: float = 0
    lean: float = 0
    wave: float = 0


def action_pose(symbol, phase):
    swing = math.sin(phase)
    lift = (1 - math.cos(phase)) / 2
    if symbol == 'help':
        return Pose(dx=-1.0 * lift, dy=-1.7 * lift, angle=9 * lift, lean=-0.11 * lift)
    if symbol == 'background':
        return Pose(dy=-1.7 * lift, angle=4 * swing, wave=0.11 * swing)
    if symbol == 'wait':
        return Pose(dy=-4.7 * lift, wide=1.04 - .12 * lift, tall=.93 + .12 * lift,
                    angle=6 * swing, wave=.10 * lift)
    if symbol == 'crosshair':
        return Pose(dx=-.5 * lift, angle=3.5 * swing, lean=-.15 * lift)
    if symbol == 'text':
        return Pose(dx=-.6 * lift, angle=3.5 * lift, lean=-.22 * lift)
    if symbol == 'pen':
        return Pose(dx=-1.0 * lift, dy=-.6 * swing, lean=-.08 * lift, wave=-.10 * swing)
    if symbol == 'no':
        return Pose(angle=5 * swing, lean=.12 * swing)
    if symbol == 'vertical':
        return Pose(dy=2 * lift, tall=.85 + .17 * lift, wide=1.04 - .13 * lift)
    if symbol == 'horizontal':
        return Pose(dx=2.5 * lift, wide=.81 + .20 * lift, tall=1.02 - .13 * lift)
    if symbol == 'nwse':
        return Pose(dx=1.3 * swing, dy=1.4 * swing, angle=-10 + 6 * swing,
                    wide=.9 + .10 * lift, tall=.89 + .11 * lift, wave=.05 * swing)
    if symbol == 'nesw':
        return Pose(dx=-1.4 * swing, dy=1.4 * swing, angle=9 - 7 * swing,
                    wide=.93 + .07 * lift, tall=.9 + .10 * lift)
    if symbol == 'move':
        return Pose(dx=2.5 * swing, dy=-1.4 * lift, angle=-7 * swing, lean=.07 * swing)
    if symbol == 'up':
        return Pose(dy=-4.2 * lift, wide=.95 - .09 * lift, tall=.9 + .1 * lift)
    if symbol == 'hand':
        return Pose(dx=-.8 * lift, dy=-1.8 * lift, angle=5 * lift, wave=.22 * swing)
    if symbol == 'pin':
        return Pose(dy=1.5 * swing, tall=.99 - .10 * lift, angle=5 * lift, lean=-.08 * lift)
    if symbol == 'person':
        return Pose(dy=-1.4 * lift, angle=5 * swing, lean=.04 * swing)
    return Pose()


def articulate(image, pose):
    """Bend the upper body and lift the outer arm while keeping the feet anchored."""
    if pose.lean == 0 and pose.wave == 0:
        return image

    w, h = image.size
    padding = round(w * .28)
    prepared = Image.new('RGBA', (w + 2 * padding, h))
    prepared.alpha_composite(image, (padding, 0))
    full_width = prepared.width
    grid = 9

    def source_point(x, y):
        u = (x - padding) / w
        v = y / h
        lean = pose.lean * (1 - v) ** 2
        outer_arm = max(0, 1 - abs(u - .87) / .33) * max(0, 1 - abs(v - .37) / .35)
        return x - lean * w, y + pose.wave * h * outer_arm

    mesh = []
    for row in range(grid):
        y0, y1 = [round(number * h / grid) for number in (row, row + 1)]
        for col in range(grid):
            x0, x1 = [round(number * full_width / grid) for number in (col, col + 1)]
            corners = [(x0, y0), (x0, y1), (x1, y1), (x1, y0)]
            quad = tuple(component for corner in corners for component in source_point(*corner))
            mesh.append(((x0, y0, x1, y1), quad))
    adjusted = prepared.transform(prepared.size, Image.Transform.MESH, mesh, Image.Resampling.BICUBIC)
    return adjusted.crop(adjusted.getbbox())
