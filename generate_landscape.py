import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Ellipse, Circle, Wedge, Polygon
from matplotlib.path import Path
import matplotlib.patches as mpatches

fig, ax = plt.subplots(figsize=(16, 9), dpi=150)
ax.set_xlim(0, 16)
ax.set_ylim(0, 9)
ax.set_aspect('equal')
ax.axis('off')

# ===== Sky Gradient =====
for i in range(900):
    y = i / 100
    # dusk sky: deep blue at top → warm orange/pink near horizon
    r = 0.2 + 0.8 * (1 - y/9)
    g = 0.3 + 0.5 * (1 - y/9)
    b = 0.6 + 0.4 * (1 - y/9)
    # Add warm tones near horizon
    if y < 3:
        r += 0.3 * (3 - y) / 3
        g += 0.2 * (3 - y) / 3
    ax.axhspan(y, y + 0.01, color=(min(r, 1), min(g, 1), min(b, 1)), alpha=0.5)

# ===== Sun =====
sun_x, sun_y = 10, 6.5
# Glow effect
for radius in np.linspace(1.5, 0.3, 8):
    circle = Circle((sun_x, sun_y), radius, color='gold', alpha=0.15, zorder=1)
    ax.add_patch(circle)
# Sun body
sun = Circle((sun_x, sun_y), 0.35, color='#FFF8DC', zorder=2)
ax.add_patch(sun)

# ===== Clouds =====
np.random.seed(42)
for cx, cy, scale in [(2, 7.5, 1.0), (7, 7.8, 0.8), (12, 7.0, 0.9), (5, 6.8, 0.6), (14, 7.8, 0.7)]:
    for _ in range(np.random.randint(4, 8)):
        dx = np.random.uniform(-0.5, 0.5) * scale
        dy = np.random.uniform(-0.15, 0.15) * scale
        r = np.random.uniform(0.15, 0.4) * scale
        cloud = Circle((cx + dx, cy + dy), r, color='white', alpha=0.7, zorder=1)
        ax.add_patch(cloud)

# ===== Distant Mountains (background) =====
def draw_mountain(x_vals, y_vals, color, zorder=3):
    verts = list(zip(x_vals, y_vals))
    verts.append((x_vals[-1], 0))
    verts.append((x_vals[0], 0))
    poly = Polygon(verts, closed=True, facecolor=color, edgecolor='none', zorder=zorder)
    ax.add_patch(poly)

# Far mountains (lighter, hazy)
far_mountains = [
    ([0, 2, 3.5, 5, 7, 9, 10, 11.5, 13, 14.5, 16],
     [0, 0, 3.5, 2.8, 4.2, 3.2, 2.5, 3.8, 3.0, 2.2, 0]),
    ([0, 1.5, 3, 4.5, 6, 8, 10, 12, 14, 16],
     [0, 0, 2.8, 2.2, 3.5, 2.5, 2.0, 3.0, 2.4, 0]),
]
for mx, my in far_mountains:
    draw_mountain(mx, my, '#7B8FAA', zorder=3)

# Near mountains (darker, more detail)
near_mountains = [
    ([0, 1.5, 2.5, 4, 5.5, 6.5, 8, 9.5, 11, 12.5, 14, 16],
     [0, 0, 2.0, 3.5, 2.5, 3.8, 3.0, 2.2, 3.2, 2.8, 1.5, 0]),
    ([0, 1, 3, 5, 7, 8.5, 10, 12, 15, 16],
     [0, 0, 1.5, 2.8, 1.8, 3.0, 2.0, 1.2, 1.8, 0]),
]
for mx, my in near_mountains:
    draw_mountain(mx, my, '#5A6F85', zorder=4)

# ===== Snow caps =====
snow_caps = [
    ([3.7, 4.0, 4.3], [3.3, 3.5, 3.3]),
    ([6.2, 6.5, 6.8], [3.6, 3.8, 3.6]),
    ([9.2, 9.5, 9.8], [2.1, 2.3, 2.1]),
    ([12.2, 12.5, 12.8], [3.0, 3.2, 3.0]),
]
for sx, sy in snow_caps:
    poly = Polygon(list(zip(sx, sy)), closed=True, facecolor='white', edgecolor='none', alpha=0.9, zorder=5)
    ax.add_patch(poly)

# ===== Green Hills (foreground) =====
hills = [
    ([0, 2, 4, 6, 8, 10, 12, 14, 16],
     [0, 0, 0.8, 1.2, 0.6, 1.0, 0.7, 0.5, 0]),
    ([0, 3, 5, 7, 9, 11, 13, 16],
     [0, 0, 0.5, 0.9, 0.4, 0.8, 0.5, 0]),
]
hill_colors = ['#3A6B3A', '#4A7C4A']
for (hx, hy), color in zip(hills, hill_colors):
    verts = list(zip(hx, hy))
    verts.append((hx[-1], 0))
    verts.append((hx[0], 0))
    ax.add_patch(Polygon(verts, closed=True, facecolor=color, edgecolor='none', zorder=6))

# ===== Lake =====
lake_x = np.linspace(4, 12, 100)
lake_y = 0.6 * np.sin(lake_x * 0.8) + 1.8
lake_path = list(zip(lake_x, lake_y))
lake_path.append((12, 0))
lake_path.append((4, 0))
lake = Polygon(lake_path, closed=True, facecolor='#4A90B8', edgecolor='none', alpha=0.7, zorder=7)
ax.add_patch(lake)

# Lake reflections
for rx in np.linspace(5.5, 10.5, 8):
    reflection = ax.plot([rx, rx], [1.9, 2.1], color='white', alpha=0.15, linewidth=1, zorder=8)[0]

# ===== Trees =====
def draw_tree(x, y, scale=1.0, zorder=9):
    # Trunk
    trunk = Polygon([(x - 0.08*scale, y), (x + 0.08*scale, y),
                     (x + 0.05*scale, y + 0.4*scale), (x - 0.05*scale, y + 0.4*scale)],
                    closed=True, facecolor='#5D4037', edgecolor='none', zorder=zorder)
    ax.add_patch(trunk)
    # Canopy layers
    for i, (cy, cr) in enumerate([(0.5, 0.25), (0.65, 0.2), (0.35, 0.22)]):
        tree_circle = Circle((x, y + cy*scale), cr*scale,
                             color='#2E5E2E' if i % 2 == 0 else '#357A35',
                             edgecolor='none', zorder=zorder)
        ax.add_patch(tree_circle)

tree_positions = [
    (1.5, 1.0, 0.8), (2.5, 0.7, 0.9), (3.5, 0.5, 0.7),
    (13.5, 0.8, 0.85), (14.5, 0.6, 0.75), (15.2, 0.9, 0.65),
    (0.8, 0.5, 0.7), (3.0, 0.3, 0.55), (14.0, 0.4, 0.6),
]
for tx, ty, ts in tree_positions:
    draw_tree(tx, ty, ts, zorder=9)

# ===== Foreground Grass Details =====
for gx in np.linspace(0, 16, 80):
    height = np.random.uniform(0.02, 0.15)
    grass_color = np.random.choice(['#4A8C4A', '#3A7030', '#5A9E5A', '#326A32'])
    ax.plot([gx, gx + np.random.uniform(-0.03, 0.03)], [0, height],
            color=grass_color, alpha=0.7, linewidth=0.5, zorder=10)

# ===== Birds =====
bird_positions = [(8, 6.5), (9, 6.2), (7.5, 5.8), (8.8, 5.5)]
for bx, by in bird_positions:
    ax.plot([bx - 0.15, bx, bx + 0.15], [by, by + 0.08, by],
            color='#333', linewidth=0.8, zorder=5)

# ===== Small cabin =====
cabin_x, cabin_y = 5.0, 1.3
# Walls
cabin_body = Polygon([(cabin_x - 0.3, cabin_y), (cabin_x + 0.3, cabin_y),
                      (cabin_x + 0.3, cabin_y + 0.35), (cabin_x - 0.3, cabin_y + 0.35)],
                     closed=True, facecolor='#8B6914', edgecolor='#5D4037', linewidth=0.8, zorder=9)
ax.add_patch(cabin_body)
# Roof
roof = Polygon([(cabin_x - 0.4, cabin_y + 0.35), (cabin_x + 0.4, cabin_y + 0.35),
                (cabin_x, cabin_y + 0.65)],
               closed=True, facecolor='#8B0000', edgecolor='#5D4037', linewidth=0.8, zorder=9)
ax.add_patch(roof)
# Door
door = Polygon([(cabin_x - 0.08, cabin_y), (cabin_x + 0.08, cabin_y),
                (cabin_x + 0.08, cabin_y + 0.2), (cabin_x - 0.08, cabin_y + 0.2)],
               closed=True, facecolor='#5D4037', edgecolor='#3E2723', linewidth=0.5, zorder=9)
ax.add_patch(door)
# Window
window = Circle((cabin_x + 0.12, cabin_y + 0.22), 0.06,
                facecolor='#FFE082', edgecolor='#5D4037', linewidth=0.5, zorder=9)
ax.add_patch(window)
# Chimney
chimney = Polygon([(cabin_x + 0.15, cabin_y + 0.35), (cabin_x + 0.25, cabin_y + 0.35),
                   (cabin_x + 0.25, cabin_y + 0.55), (cabin_x + 0.15, cabin_y + 0.5)],
                  closed=True, facecolor='#757575', edgecolor='#424242', linewidth=0.5, zorder=9)
ax.add_patch(chimney)

# ===== Title =====
ax.text(8, 8.5, '🏔  Mountain Lake at Sunset  🌅',
        fontsize=18, ha='center', va='center',
        fontfamily='serif', color='white', alpha=0.9,
        bbox=dict(boxstyle='round,pad=0.5', facecolor='black', alpha=0.3, edgecolor='none'))

# Save
output_path = r'D:\轮滑\landscape.png'
fig.savefig(output_path, dpi=150, bbox_inches='tight', facecolor='black', edgecolor='none')
plt.close(fig)

print(f'Landscape image saved to: {output_path}')
print('Done!')
