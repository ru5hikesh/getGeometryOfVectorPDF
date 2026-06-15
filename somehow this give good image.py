"""
CAD Wall Counter — PyMuPDF + Matplotlib visualization
"""

import sys
import math
import fitz
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches

MIN_WALL_LENGTH   = 100
MAX_PAIR_SEP      = 10
AXIS_SNAP         = 3

def _angle(x0, y0, x1, y1):
    return math.degrees(math.atan2(y1 - y0, x1 - x0)) % 180

def _orient(angle):
    if angle < 10 or angle > 170: return 'H'
    if 80 < angle < 100:          return 'V'
    return 'D'

def count_walls(pdf_path):
    doc = fitz.open(pdf_path)
    grand_total = 0

    for page_num, page in enumerate(doc, start=1):
        paths = page.get_drawings()
        page_rect = page.rect

        # Step 1 — collect all long straight segments
        segs = []
        for p in paths:
            items = p.get("items", [])
            if len(items) == 1 and items[0][0] == 'l':
                pt0, pt1 = items[0][1], items[0][2]
                length = math.hypot(pt1.x - pt0.x, pt1.y - pt0.y)
                if length < MIN_WALL_LENGTH:
                    continue
                ang = _angle(pt0.x, pt0.y, pt1.x, pt1.y)
                ori = _orient(ang)
                segs.append(dict(x0=pt0.x, y0=pt0.y, x1=pt1.x, y1=pt1.y,
                                 length=length, orient=ori))

        # Step 2 — pair double-line walls
        paired = set()
        walls  = []
        for i, a in enumerate(segs):
            if i in paired:
                continue
            best_j, best_d = None, MAX_PAIR_SEP + 1
            for j, b in enumerate(segs):
                if j <= i or j in paired or a['orient'] != b['orient']:
                    continue
                d = (abs(a['y0'] - b['y0']) if a['orient'] == 'H'
                     else abs(a['x0'] - b['x0']))
                if d <= MAX_PAIR_SEP and d < best_d:
                    best_d, best_j = d, j
            if best_j is not None:
                paired.add(i); paired.add(best_j)
                walls.append(dict(seg_a=segs[i], seg_b=segs[best_j],
                                  orient=a['orient'],
                                  length=(a['length'] + segs[best_j]['length']) / 2,
                                  type='double-line'))
            else:
                walls.append(dict(seg_a=segs[i], seg_b=None,
                                  orient=a['orient'],
                                  length=a['length'],
                                  type='single-line'))

        h = sum(1 for w in walls if w['orient'] == 'H')
        v = sum(1 for w in walls if w['orient'] == 'V')
        d = sum(1 for w in walls if w['orient'] == 'D')
        total = len(walls)
        grand_total += total

        print(f"  Page {page_num}: H={h}  V={v}  D={d}  → {total} walls")

        # ── Matplotlib drawing ────────────────────────────────────────────────
        fig, ax = plt.subplots(figsize=(14, 10))
        ax.set_aspect('equal')
        ax.set_facecolor('#f5f5f0')
        fig.patch.set_facecolor('#ffffff')

        pw = page_rect.width
        ph = page_rect.height

        # Draw all paths (background — thin grey)
        for p in paths:
            for item in p.get("items", []):
                if item[0] == 'l':
                    pt0, pt1 = item[1], item[2]
                    ax.plot([pt0.x, pt1.x], [ph - pt0.y, ph - pt1.y],
                            color='#cccccc', linewidth=0.4, zorder=1)

        # Draw walls on top with colour by orientation
        color_map = {'H': '#e63946', 'V': '#2196f3', 'D': '#ff9800'}
        label_drawn = set()

        for wall_idx, w in enumerate(walls, start=1):
            color = color_map[w['orient']]
            label = {'H': 'Horizontal wall', 'V': 'Vertical wall',
                     'D': 'Diagonal wall'}[w['orient']]

            for seg_key in ('seg_a', 'seg_b'):
                s = w[seg_key]
                if s is None:
                    continue
                lbl = label if label not in label_drawn else None
                ax.plot([s['x0'], s['x1']],
                        [ph - s['y0'], ph - s['y1']],
                        color=color, linewidth=2.5, zorder=3,
                        label=lbl, solid_capstyle='round')
                if lbl:
                    label_drawn.add(label)

            # Label wall number at midpoint of seg_a
            s = w['seg_a']
            mx = (s['x0'] + s['x1']) / 2
            my = ph - (s['y0'] + s['y1']) / 2
            ax.annotate(str(wall_idx), xy=(mx, my),
                        fontsize=7, color='white',
                        ha='center', va='center', zorder=5,
                        bbox=dict(boxstyle='round,pad=0.2',
                                  fc=color, ec='none', alpha=0.85))

        ax.set_xlim(0, pw)
        ax.set_ylim(0, ph)
        ax.set_title(f'CAD Floor Plan — Wall Detection  |  Page {page_num}\n'
                     f'H={h}  V={v}  D={d}  →  Total walls = {total}',
                     fontsize=13, fontweight='bold', pad=12)
        ax.set_xlabel('X (pt)')
        ax.set_ylabel('Y (pt)')
        ax.legend(loc='upper right', framealpha=0.9, fontsize=9)
        ax.grid(True, linestyle='--', alpha=0.3, linewidth=0.5)

        output_img = pdf_path.replace('.pdf', f'_walls_page{page_num}.png')
        plt.tight_layout()
        plt.savefig(output_img, dpi=150, bbox_inches='tight')
        
        # Shows UI interactive plot panel
        plt.show() 
        plt.close(fig) # Free up memory
        print(f"  Saved: {output_img}")

    doc.close()
    print("\n── Summary ──────────────────────────────────")
    print(f"  TOTAL WALL SEGMENTS : {grand_total}")
    print("─────────────────────────────────────────────\n")
    return grand_total

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python cad_wall_counter.py <path_to_cad.pdf>")
        sys.exit(1)
    print(f"\nAnalysing: {sys.argv[1]}\n")
    count_walls(sys.argv[1])