"""
Generate a realistic landscape image: mountains, ocean, sky, birds, and Godzilla.
Uses procedural generation with Pillow — digital painting style.
"""
import math
import random
from PIL import Image, ImageDraw, ImageFilter, ImageColor
import numpy as np

# ===================== Configuration =====================
WIDTH = 1920
HEIGHT = 1080
OUTPUT_PATH = r"D:\轮滑\landscape_godzilla.png"

# ===================== Helper Functions =====================

def lerp(a, b, t):
    return a + (b - a) * t

def clamp(v, lo, hi):
    return max(lo, min(hi, v))

# Simple 2D value noise
def noise2d(x, y, seed=42):
    """Simple hash-based noise function."""
    n = int(x * 157 + y * 631 + seed * 997) & 0x7fffffff
    n = (n >> 13) ^ n
    n = (n * (n * n * 60493 + 19990303) + 1376312589) & 0x7fffffff
    return (n % 10000) / 10000.0

def smooth_noise(x, y, scale=1.0, octaves=4, seed=42):
    """Multi-octave smooth noise for terrain generation."""
    value = 0
    amplitude = 1.0
    frequency = 1.0
    max_value = 0
    for i in range(octaves):
        sx = x * frequency / scale
        sy = y * frequency / scale
        # Bilinear interpolation
        ix, iy = int(sx), int(sy)
        fx, fy = sx - ix, sy - iy
        # Smoothstep
        fx = fx * fx * (3 - 2 * fx)
        fy = fy * fy * (3 - 2 * fy)
        n00 = noise2d(ix, iy, seed + i * 131)
        n10 = noise2d(ix + 1, iy, seed + i * 131)
        n01 = noise2d(ix, iy + 1, seed + i * 131)
        n11 = noise2d(ix + 1, iy + 1, seed + i * 131)
        nx0 = lerp(n00, n10, fx)
        nx1 = lerp(n01, n11, fx)
        value += lerp(nx0, nx1, fy) * amplitude
        max_value += amplitude
        amplitude *= 0.5
        frequency *= 2.0
    return value / max_value

# ===================== Create Image =====================
img = Image.new('RGB', (WIDTH, HEIGHT), '#000000')
pixels = img.load()

# Precompute sky and terrain
print("Generating sky...")
SKY_TOP = (25, 30, 70)       # Deep blue
SKY_MID = (70, 130, 200)     # Medium blue
SKY_HORIZON = (200, 160, 120)  # Warm near horizon
SEA_COLOR = (30, 80, 140)
SEA_SHALLOW = (40, 120, 170)
HORIZON_Y = int(HEIGHT * 0.45)

# Mountain colors
MOUNTAIN_FAR = (100, 120, 150)
MOUNTAIN_MID = (75, 90, 115)
MOUNTAIN_NEAR = (55, 70, 90)
SNOW = (240, 245, 255)
GRASS = (50, 100, 40)
BEACH = (210, 190, 150)

# Generate sky gradient
for y in range(HORIZON_Y):
    t = y / HORIZON_Y
    if t < 0.3:
        r = lerp(SKY_TOP[0], SKY_MID[0], t / 0.3)
        g = lerp(SKY_TOP[1], SKY_MID[1], t / 0.3)
        b = lerp(SKY_TOP[2], SKY_MID[2], t / 0.3)
    else:
        tt = (t - 0.3) / 0.7
        r = lerp(SKY_MID[0], SKY_HORIZON[0], tt)
        g = lerp(SKY_MID[1], SKY_HORIZON[1], tt)
        b = lerp(SKY_MID[2], SKY_HORIZON[2], tt)
    for x in range(WIDTH):
        pixels[x, y] = (int(r), int(g), int(b))

# Generate terrain profile using noise
print("Generating mountains...")
terrain = []
for x in range(WIDTH):
    # Use layered noise for mountain profile
    nx = x / WIDTH * 4
    h = smooth_noise(nx, 0, scale=1.0, octaves=6, seed=123)
    # Add some peakiness
    h2 = smooth_noise(nx, 0, scale=0.3, octaves=4, seed=456)
    h = h * 0.7 + h2 * 0.3
    # Map to height
    mountain_height = HORIZON_Y - int(h * HORIZON_Y * 1.1)
    terrain.append(mountain_height)

# Smooth terrain slightly
for _ in range(2):
    smoothed = terrain[:]
    for i in range(1, WIDTH - 1):
        smoothed[i] = (terrain[i-1] + terrain[i] + terrain[i+1]) // 3
    terrain = smoothed

# Draw background mountains (far)
print("Drawing far mountains...")
far_mountain_y = [HORIZON_Y - int(abs(math.sin(x / WIDTH * 5 + math.sin(x / WIDTH * 12) * 0.5)) * 200 + 50) for x in range(WIDTH)]
# Smooth
for _ in range(3):
    smoothed = far_mountain_y[:]
    for i in range(1, WIDTH - 1):
        smoothed[i] = (far_mountain_y[i-1] + far_mountain_y[i] + far_mountain_y[i+1]) // 3
    far_mountain_y = smoothed

for x in range(WIDTH):
    for y in range(far_mountain_y[x], HORIZON_Y):
        # Atmospheric haze - far mountains are lighter
        dist_from_top = (y - far_mountain_y[x]) / max(1, HORIZON_Y - far_mountain_y[x])
        base = lerp(0.4, 0.1, dist_from_top)
        r = int(MOUNTAIN_FAR[0] + base * 40 + random.randint(-3, 3))
        g = int(MOUNTAIN_FAR[1] + base * 30 + random.randint(-3, 3))
        b = int(MOUNTAIN_FAR[2] + base * 20 + random.randint(-3, 3))
        pixels[x, y] = (clamp(r, 0, 255), clamp(g, 0, 255), clamp(b, 0, 255))

# Snow on far peaks
for x in range(WIDTH):
    y = far_mountain_y[x]
    # Check if it's a local peak
    left = far_mountain_y[max(0, x - 5)]
    right = far_mountain_y[min(WIDTH - 1, x + 5)]
    if y < left - 8 and y < right - 8:
        snow_depth = int(abs(y - max(left, right)) * 0.6)
        for dy in range(min(snow_depth, 30)):
            ny = y + dy
            if ny < HORIZON_Y:
                # Jagged snow edge
                if dy < 3 or (noise2d(x * 0.1, dy) > 0.3):
                    alpha = 1.0 - dy / max(1, snow_depth)
                    orig = pixels[x, ny]
                    pixels[x, ny] = (
                        clamp(int(orig[0] + (SNOW[0] - orig[0]) * alpha), 0, 255),
                        clamp(int(orig[1] + (SNOW[1] - orig[1]) * alpha), 0, 255),
                        clamp(int(orig[2] + (SNOW[2] - orig[2]) * alpha), 0, 255),
                    )

# Draw main mountains
print("Drawing main mountains...")
for x in range(WIDTH):
    for y in range(terrain[x], HORIZON_Y):
        dist_from_top = (y - terrain[x]) / max(1, HORIZON_Y - terrain[x])
        t = dist_from_top
        # Textured mountain color
        noise_val = noise2d(x * 0.05, y * 0.05) * 0.3
        base_bright = lerp(0.35, 0.05, t) + noise_val
        r = int(MOUNTAIN_NEAR[0] + base_bright * 50)
        g = int(MOUNTAIN_NEAR[1] + base_bright * 40)
        b = int(MOUNTAIN_NEAR[2] + base_bright * 30)
        pixels[x, y] = (clamp(r, 0, 255), clamp(g, 0, 255), clamp(b, 0, 255))

# Snow on main peaks
for x in range(WIDTH):
    y = terrain[x]
    left = terrain[max(0, x - 5)]
    right = terrain[min(WIDTH - 1, x + 5)]
    if y < left - 10 and y < right - 10:
        snow_depth = int(abs(y - max(left, right)) * 0.5)
        for dy in range(min(snow_depth, 40)):
            ny = y + dy
            if ny < HORIZON_Y:
                if noise2d(x * 0.15, dy) > 0.25:
                    alpha = 1.0 - dy / max(1, snow_depth)
                    orig = pixels[x, ny]
                    pixels[x, ny] = (
                        clamp(int(orig[0] + (SNOW[0] - orig[0]) * alpha), 0, 255),
                        clamp(int(orig[1] + (SNOW[1] - orig[1]) * alpha), 0, 255),
                        clamp(int(orig[2] + (SNOW[2] - orig[2]) * alpha), 0, 255),
                    )

# ===================== Ocean =====================
print("Drawing ocean...")
for y in range(HORIZON_Y, HEIGHT):
    t = (y - HORIZON_Y) / (HEIGHT - HORIZON_Y)
    # Ocean gradient: lighter near horizon, darker near bottom
    for x in range(WIDTH):
        # Wave pattern
        wave = math.sin(x * 0.02 + y * 0.03) * 0.5 + math.sin(x * 0.05 - y * 0.02) * 0.3 + math.sin(x * 0.1 + y * 0.01) * 0.2
        wave_val = wave * 0.15
        r = lerp(SEA_SHALLOW[0], 15, t) + wave_val * 30
        g = lerp(SEA_SHALLOW[1], 40, t) + wave_val * 20
        b = lerp(SEA_SHALLOW[2], 100, t) + wave_val * 15
        pixels[x, y] = (clamp(int(r), 0, 255), clamp(int(g), 0, 255), clamp(int(b), 0, 255))

# Sun reflection on water
print("Adding sun reflection...")
sun_x = WIDTH * 3 // 4
for y in range(HORIZON_Y, min(HORIZON_Y + 300, HEIGHT)):
    dy = y - HORIZON_Y
    spread = dy * 2.5
    for x in range(max(0, sun_x - int(spread)), min(WIDTH, sun_x + int(spread))):
        dist = abs(x - sun_x) / max(1, spread)
        if dist < 1.0:
            alpha = (1.0 - dist) * (1.0 - dy / 300) * 0.6
            alpha *= 0.5 + 0.5 * math.sin(dy * 0.1 + dist * 5)
            orig = pixels[x, y]
            pixels[x, y] = (
                clamp(int(orig[0] + 200 * alpha), 0, 255),
                clamp(int(orig[1] + 160 * alpha), 0, 255),
                clamp(int(orig[2] + 80 * alpha), 0, 255),
            )

# ===================== Foreground =====================
# Beach/shore
print("Adding shoreline...")
BEACH_Y = min(terrain)
beach_start = HORIZON_Y - 10
for x in range(WIDTH):
    beach_y = terrain[x] + int(noise2d(x * 0.1, 0) * 15)
    for y in range(beach_y, min(beach_y + 20, HORIZON_Y)):
        t = (y - beach_y) / 20
        r = lerp(GRASS[0], BEACH[0], t)
        g = lerp(GRASS[1], BEACH[1], t)
        b = lerp(GRASS[2], BEACH[2], t)
        pixels[x, y] = (int(r), int(g), int(b))

# ===================== Clouds =====================
print("Drawing clouds...")
cloud_seed = 789
for cx in range(100, WIDTH - 100, random.randint(200, 400)):
    cy = random.randint(60, HORIZON_Y // 2)
    cloud_size = random.randint(30, 80)
    for dx in range(-cloud_size * 3, cloud_size * 3):
        for dy in range(-cloud_size, cloud_size):
            px = cx + dx
            py = cy + dy
            if 0 <= px < WIDTH and 0 <= py < HORIZON_Y:
                dist = math.sqrt(dx * dx * 0.3 + dy * dy) / cloud_size
                edge_noise = noise2d(px * 0.1, py * 0.1, cloud_seed)
                cloud_alpha = max(0, 1.0 - dist - edge_noise * 0.3)
                if cloud_alpha > 0:
                    cloud_alpha = min(cloud_alpha, 0.7) * (0.6 + 0.4 * edge_noise)
                    orig = pixels[px, py]
                    pixels[px, py] = (
                        clamp(int(orig[0] + (255 - orig[0]) * cloud_alpha), 0, 255),
                        clamp(int(orig[1] + (255 - orig[1]) * cloud_alpha), 0, 255),
                        clamp(int(orig[2] + (255 - orig[2]) * cloud_alpha), 0, 255),
                    )

# ===================== Godzilla =====================
print("Drawing Godzilla...")
# Position Godzilla in the ocean, wading through water
gz_x = WIDTH * 2 // 3
gz_y = HORIZON_Y + 80  # Waist-deep in water
scale = 1.5

# Use ImageDraw for Godzilla
draw = ImageDraw.Draw(img)

# Godzilla body color
GZ_BODY = (40, 45, 40)
GZ_BODY_LIGHT = (55, 60, 50)
GZ_SPINE = (70, 75, 65)
GZ_EYE = (255, 200, 50)
GZ_MOUTH = (180, 50, 50)
GZ_TEETH = (240, 240, 230)

def gz_point(x, y):
    """Scale and position Godzilla point."""
    return (gz_x + x * scale, gz_y + y * scale)

def draw_godzilla(draw):
    # Body / torso (emerging from water)
    body_points = [
        (-30, 60), (-20, -80), (-10, -120), (0, -150), (10, -120),
        (25, -80), (35, -50), (40, 0), (38, 30), (30, 60),
        (20, 70), (-20, 70), (-30, 60)
    ]
    draw.polygon([gz_point(x, y) for x, y in body_points], fill=GZ_BODY, outline=(20, 25, 20))

    # Muscular chest texture
    chest_points = [(-15, -60), (5, -60), (10, -30), (-10, -30)]
    draw.polygon([gz_point(x, y) for x, y in chest_points], fill=GZ_BODY_LIGHT)

    # Abs / belly texture
    for i in range(3):
        ay = -20 + i * 25
        draw.line([gz_point(-12, ay), gz_point(12, ay)], fill=GZ_BODY_LIGHT, width=2)

    # Head
    head_points = [
        (-15, -155), (-12, -180), (-5, -195), (5, -195), (12, -180),
        (15, -160), (12, -145), (-12, -145), (-15, -155)
    ]
    draw.polygon([gz_point(x, y) for x, y in head_points], fill=GZ_BODY)

    # Snout
    snout_points = [
        (-8, -175), (0, -200), (8, -175), (6, -165), (-6, -165)
    ]
    draw.polygon([gz_point(x, y) for x, y in snout_points], fill=GZ_BODY_LIGHT)

    # Jaw / mouth
    draw.line([gz_point(-7, -188), gz_point(7, -188)], fill=GZ_MOUTH, width=2)
    # Teeth
    for tx in [-5, -2, 1, 4]:
        draw.polygon([gz_point(tx, -188), gz_point(tx + 2, -188), gz_point(tx + 1, -183)],
                     fill=GZ_TEETH)

    # Eyes
    draw.ellipse([gz_point(-9, -185), gz_point(-5, -178)], fill=GZ_EYE)
    draw.ellipse([gz_point(5, -185), gz_point(9, -178)], fill=GZ_EYE)
    # Pupils
    draw.ellipse([gz_point(-7, -183), gz_point(-6, -181)], fill=(0, 0, 0))
    draw.ellipse([gz_point(6, -183), gz_point(7, -181)], fill=(0, 0, 0))

    # Dorsal spines (back plates)
    spine_positions = [
        (0, -195, 12, 20), (2, -175, 12, 18), (3, -155, 14, 20),
        (5, -130, 15, 22), (10, -110, 14, 20), (15, -90, 12, 18),
        (20, -70, 10, 15), (23, -50, 8, 14), (26, -30, 7, 12),
        (27, -10, 6, 10), (28, 10, 5, 8),
    ]
    for sx, sy, sw, sh in spine_positions:
        points = [
            gz_point(sx - sw//2, sy),
            gz_point(sx + sw//2, sy),
            gz_point(sx, sy - sh)
        ]
        draw.polygon(points, fill=GZ_SPINE, outline=(50, 55, 45))

    # Tail (emerging from water to the right)
    tail_points = [
        (30, 40), (60, 50), (90, 35), (120, 20), (150, 30),
        (140, 40), (100, 55), (60, 60), (30, 60)
    ]
    draw.polygon([gz_point(x, y) for x, y in tail_points], fill=GZ_BODY)
    # Tail spines
    for tx, ty, ts in [(50, 35, 8), (70, 30, 9), (95, 25, 10), (115, 22, 8), (135, 28, 6)]:
        points = [gz_point(tx - ts//2, ty), gz_point(tx + ts//2, ty), gz_point(tx, ty - ts)]
        draw.polygon(points, fill=GZ_SPINE)

    # Left arm
    left_arm = [
        (-28, -80), (-55, -70), (-70, -50), (-75, -25), (-65, -10),
        (-50, -20), (-40, -40), (-30, -60)
    ]
    draw.polygon([gz_point(x, y) for x, y in left_arm], fill=GZ_BODY)
    # Left hand/claws
    for cx, cy in [(-73, -22), (-70, -15), (-65, -12)]:
        draw.line([gz_point(cx, cy), gz_point(cx - 5, cy - 8)], fill=GZ_BODY_LIGHT, width=3)

    # Right arm (raised, roaring pose)
    right_arm = [
        (28, -80), (50, -100), (60, -130), (55, -155), (45, -160),
        (35, -140), (35, -110), (25, -80)
    ]
    draw.polygon([gz_point(x, y) for x, y in right_arm], fill=GZ_BODY)
    # Right hand/claws (open, roaring)
    for cx, cy in [(55, -155), (58, -158), (62, -155)]:
        draw.line([gz_point(cx, cy), gz_point(cx + 3, cy - 12)], fill=GZ_BODY_LIGHT, width=3)

    # Atomic breath glow (subtle)
    for i in range(5):
        alpha = (5 - i) * 0.05
        bx = 0
        by = -200 - i * 30
        draw.ellipse([gz_point(bx - 15 - i*5, by - 10), gz_point(bx + 15 + i*5, by + 10)],
                     fill=(100, 200, 255, int(alpha * 255)), outline=None)

    # Water splashes around Godzilla
    water_line = 70
    for sx in range(-40, 50, 8):
        splash_h = random.randint(3, 15)
        splash_x = sx + random.randint(-4, 4)
        for sy in range(splash_h):
            alpha_color = (180, 210, 240)
            px = gz_x + splash_x * scale
            py = gz_y + (water_line - sy) * scale
            if 0 <= int(px) < WIDTH and 0 <= int(py) < HEIGHT:
                draw.ellipse([px - 3, py - 2, px + 3, py + 2],
                           fill=(200, 230, 255, 150), outline=None)

draw_godzilla(draw)

# ===================== Birds =====================
print("Drawing birds...")
bird_groups = [
    [(800, 180, 1.0), (815, 170, 0.9), (830, 175, 0.85), (845, 165, 0.9), (860, 172, 0.8)],
    [(500, 220, 0.7), (510, 215, 0.65), (520, 222, 0.6)],
    [(1100, 150, 0.8), (1115, 145, 0.75), (1130, 148, 0.7), (1145, 140, 0.75)],
    [(1450, 200, 0.9), (1465, 195, 0.85), (1480, 198, 0.8)],
    [(300, 250, 0.6), (312, 245, 0.55)],
    [(1600, 170, 0.75), (1615, 165, 0.7), (1630, 172, 0.65), (1645, 168, 0.7)],
]

for group in bird_groups:
    for bx, by, bscale in group:
        wing_span = int(10 * bscale)
        # V-shape wings
        draw.line([(bx - wing_span, by + 3), (bx, by), (bx + wing_span, by + 3)],
                  fill=(20, 20, 25), width=max(1, int(2 * bscale)))
        # Body
        draw.line([(bx, by), (bx, by + int(3 * bscale))], fill=(20, 20, 25), width=1)

# ===================== Sun =====================
print("Adding sun...")
sun_radius = 60
for dx in range(-sun_radius * 2, sun_radius * 2):
    for dy in range(-sun_radius * 2, sun_radius * 2):
        px = sun_x + dx
        py = HORIZON_Y - 40 + dy
        if 0 <= px < WIDTH and 0 <= py < HORIZON_Y:
            dist = math.sqrt(dx * dx + dy * dy)
            if dist < sun_radius * 2:
                alpha = max(0, 1.0 - dist / (sun_radius * 2))
                alpha = alpha * alpha * 0.4  # Soft glow
                orig = pixels[px, py]
                pixels[px, py] = (
                    clamp(int(orig[0] + (255 - orig[0]) * alpha), 0, 255),
                    clamp(int(orig[1] + (230 - orig[1]) * alpha), 0, 255),
                    clamp(int(orig[2] + (150 - orig[2]) * alpha), 0, 255),
                )

# Sun disc
for dx in range(-sun_radius, sun_radius):
    for dy in range(-sun_radius, sun_radius):
        px = sun_x + dx
        py = HORIZON_Y - 40 + dy
        if 0 <= px < WIDTH and 0 <= py < HORIZON_Y:
            if dx * dx + dy * dy < sun_radius * sun_radius:
                pixels[px, py] = (255, 245, 220)

# ===================== Rays/God rays =====================
print("Adding god rays...")
for i in range(8):
    angle = -math.pi * 0.3 + i * math.pi * 0.1
    ray_length = random.randint(200, 500)
    ray_width = random.randint(2, 5)
    for r in range(10, ray_length):
        rx = sun_x + int(r * math.cos(angle))
        ry = HORIZON_Y - 40 + int(r * math.sin(angle))
        dw = int(ray_width * r / ray_length)
        for w in range(-dw, dw + 1):
            px = rx + w
            py = ry
            if 0 <= px < WIDTH and 0 <= py < HORIZON_Y:
                alpha = 0.04 * (1.0 - r / ray_length)
                orig = pixels[px, py]
                pixels[px, py] = (
                    clamp(int(orig[0] + 255 * alpha), 0, 255),
                    clamp(int(orig[1] + 240 * alpha), 0, 255),
                    clamp(int(orig[2] + 200 * alpha), 0, 255),
                )

# ===================== Foreground vegetation =====================
print("Adding foreground details...")
# Grass tufts on mountain slopes
for i in range(500):
    gx = random.randint(0, WIDTH - 1)
    mount_y = terrain[gx] if gx < len(terrain) else HORIZON_Y
    gy = random.randint(mount_y - 5, mount_y + 25)
    if gy >= HORIZON_Y:
        continue
    gh = random.randint(3, 10)
    sway = random.randint(-2, 2)
    color_variation = random.randint(-10, 10)
    grass_color = (clamp(50 + color_variation, 30, 80),
                   clamp(100 + color_variation, 70, 140),
                   clamp(40 + color_variation, 20, 60))
    draw.line([(gx, gy), (gx + sway, gy - gh)], fill=grass_color, width=1)

# Rocks on beach
for i in range(30):
    rx = random.randint(0, WIDTH - 1)
    ry = terrain[rx] + random.randint(5, 25)
    if ry >= HORIZON_Y:
        continue
    rr = random.randint(3, 12)
    rock_color = (random.randint(100, 140), random.randint(95, 130), random.randint(90, 120))
    draw.ellipse([rx - rr//2, ry - rr//3, rx + rr//2, ry + rr//3], fill=rock_color)

# ===================== Final Touches =====================
# Apply very subtle blur to soften
print("Applying final processing...")
img = img.filter(ImageFilter.GaussianBlur(radius=0.3))

# Add subtle vignette
pixels = img.load()
for x in range(WIDTH):
    for y in range(HEIGHT):
        dx = (x - WIDTH / 2) / (WIDTH / 2)
        dy = (y - HEIGHT / 2) / (HEIGHT / 2)
        vignette = 1.0 - (dx * dx + dy * dy) * 0.3
        vignette = clamp(vignette, 0.5, 1.0)
        orig = pixels[x, y]
        pixels[x, y] = (
            clamp(int(orig[0] * vignette), 0, 255),
            clamp(int(orig[1] * vignette), 0, 255),
            clamp(int(orig[2] * vignette), 0, 255),
        )

# Save
print(f"Saving to {OUTPUT_PATH}...")
img.save(OUTPUT_PATH, 'PNG', quality=95)
print("Done! Image saved successfully.")
print(f"File: {OUTPUT_PATH}")
print(f"Size: {WIDTH}x{HEIGHT}")
