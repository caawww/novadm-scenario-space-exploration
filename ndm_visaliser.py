import re

import matplotlib.patches as patches
import matplotlib.pyplot as plt


class TreeNode:
    def __init__(self, depth, sign, text):
        self.depth = depth
        self.sign = sign
        self.text = text
        self.children = []
        self.x = 0.0
        self.y = 0.0


def parse_ndm(file_path):
    with open(file_path, 'r', encoding='utf-8') as f:
        lines = f.readlines()
    return parse_ndm_content(lines)


def parse_ndm_content(lines):
    nodes = []
    stack = []

    root = TreeNode(-1, '+', '')
    stack.append((root, -1))

    current_y = 0

    for line in lines:
        if not line.strip():
            continue

        indent = len(line) - len(line.lstrip())
        depth = indent // 1

        match = re.search(r'([+-])\s*\[(.*?)\]', line.strip())
        if match:
            sign = match.group(1)
            text = match.group(2)

            node = TreeNode(depth, sign, text)
            node.y = current_y
            current_y -= 1

            while stack and stack[-1][1] >= depth:
                stack.pop()

            parent = stack[-1][0]
            parent.children.append(node)
            stack.append((node, depth))
            nodes.append(node)

    return root, nodes


def draw_tree(root, nodes, filename):
    fig, ax = plt.subplots(figsize=(12, 12))
    ax.set_aspect('equal')
    ax.axis('off')

    radius = 0.4
    x_step = 2

    palette = {
        'subject': '#d35400',  # Blue
        'feature': '#2980b9',  # Green
        'approach': '#27ae60',  # Orange
        'default': '#2c3e50'  # Dark Slate
    }

    for node in nodes:
        node.x = node.depth * x_step

    def draw_connections(node):
        if not node.children:
            return

        line_x = node.x

        if node.depth == -1:
            line_x = -x_step / 2
            start_y = node.children[0].y + 0.5
        else:
            start_y = node.y - radius

        end_y = node.children[-1].y

        ax.plot([line_x, line_x], [start_y, end_y], color='#bdc3c7', lw=1.5, zorder=1)

        for child in node.children:
            ax.annotate('', xy=(child.x - radius, child.y), xytext=(line_x, child.y),
                        arrowprops=dict(arrowstyle='->', color='#bdc3c7', lw=1.5), zorder=2)
            draw_connections(child)

    draw_connections(root)

    for node in nodes:
        x, y = node.x, node.y

        color_key = 'default'
        if node.text and ':' in node.text:
            prefix_lower = node.text.split(':')[0].lower()
            if prefix_lower in palette:
                color_key = prefix_lower
        node_color = palette[color_key]

        shadow = patches.Circle((x + 0.06, y - 0.06), radius, fill=True, facecolor='black', alpha=0.08, zorder=2)
        ax.add_patch(shadow)

        circle = patches.Circle((x, y), radius, fill=True, facecolor='white', edgecolor=node_color, lw=2.5, zorder=3)
        ax.add_patch(circle)

        sym_rad = radius * 0.6

        ax.plot([x - sym_rad, x + sym_rad], [y, y], color='black', lw=2, zorder=4)

        if node.sign == '+':
            ax.plot([x, x], [y - sym_rad, y + sym_rad], color='black', lw=2, zorder=4)

        if node.text:
            if ':' in node.text:
                prefix, rest = node.text.split(':', 1)

                formatted_text = r"$\mathbf{" + prefix.capitalize() + r":}$" + rest

                ax.text(x + radius + 0.2, y, formatted_text,
                        va='center', ha='left', fontsize=12, color='#2c3e50', zorder=5)
            else:
                ax.text(x + radius + 0.2, y, node.text,
                        va='center', ha='left', fontsize=12, color='#2c3e50', zorder=5)

    min_x = min(n.x for n in nodes) - x_step
    max_x = max(n.x for n in nodes) + 12
    min_y = min(n.y for n in nodes) - 1
    max_y = max(n.y for n in nodes) + 1

    ax.set_xlim(min_x, max_x)
    ax.set_ylim(min_y, max_y)

    plt.tight_layout()
    plt.savefig('tests/' + filename[:-4] + '.pdf', format='pdf', bbox_inches='tight')


if __name__ == "__main__":
    filenames = [
        'case_study.ndm',
        'FullExtract.ndm',
        'FullExtract2.ndm',
    ]

    for filename in filenames:
        with open('tests/' + filename, 'r') as f:
            sample_ndm = f.read()

        lines = sample_ndm.strip().split('\n')
        root, nodes = parse_ndm_content(lines)

        draw_tree(root, nodes, filename)
