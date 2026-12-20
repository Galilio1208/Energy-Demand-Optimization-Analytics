"""A lightweight, accessible SVG for GitHub, generated from the annual summary."""
from html import escape


def render(summary, path):
    ink, muted, rule = "#102840", "#42596C", "#CBD6DE"
    colors = {"Fixed": "#086A69", "Paced": "#AE421C"}
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 526" '
        'width="1000" height="526" role="img" aria-labelledby="title desc">',
        '<title id="title">Summer contribution and peak coverage by dispatch policy</title>',
        '<desc id="desc">Each year compares modeled dollars per enrolled megawatt, '
        'target peak hours covered and total events called. Full values in annual.csv.</desc>',
        '<rect width="1000" height="526" rx="14" fill="#F6F9FA"/>',
        '<g font-family="DejaVu Sans, Arial, sans-serif">',
    ]

    def label(x, y, value, size=15, color=muted, anchor="start", bold=False):
        svg.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" '
                   f'font-weight="{700 if bold else 400}" text-anchor="{anchor}">'
                   f'{escape(str(value))}</text>')

    def line(x1, y1, x2, y2, color=rule, width=1):
        svg.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" '
                   f'stroke="{color}" stroke-width="{width}"/>')

    def dot(x, y, policy):
        color = colors[policy]
        if policy == "Fixed":
            svg.append(f'<circle cx="{x}" cy="{y}" r="7" fill="{color}"/>')
        else:
            svg.append(f'<rect x="{x-7}" y="{y-7}" width="14" height="14" fill="{color}"/>')

    def scale(amount):
        return round(345 + amount * 0.016, 2)

    label(36, 39, "CALIFORNIA ISO    /    JUL–SEP   2022–25", 14, colors["Fixed"], bold=True)
    label(35, 79, "Summer margin by policy", 32, ink, bold=True)
    for x, policy in [(733, "Fixed"), (847, "Paced")]:
        dot(x, 66, policy)
        label(x + 18, 72, policy, 18, ink, bold=True)

    line(36, 101, 964, 101)
    label(36, 132, "Year", 16, ink, bold=True)
    label(152, 132, "Modeled contribution per enrolled MW", 16, ink, bold=True)
    label(781, 132, "Hits / 10", 16, ink, "middle", True)
    label(912, 132, "Calls / 12", 16, ink, "middle", True)
    for tick in [-10, 0, 10, 20]:
        x = scale(tick * 1000)
        label(x, 164, ("−" if tick < 0 else "") + f"${abs(tick)}k" if tick else "$0", 14, muted, "middle")
        line(x, 176, x, 453, muted if tick == 0 else rule)
    line(705, 116, 705, 453)
    for index, (year, frame) in enumerate(summary.groupby("year")):
        y = 211 + 69 * index
        label(36, y + 6, year, 18, ink, bold=True)
        if index:
            line(36, y - 35, 964, y - 35)
        frame = frame.set_index("policy")
        for policy, offset in [("Fixed", -13), ("Paced", 13)]:
            row = frame.loc[policy]
            value = row.margin_usd_per_mw
            x, color = scale(value), colors[policy]
            line(scale(0), y+offset, x, y+offset, color, 3)
            dot(x, y + offset, policy)
            amount = ("−" if value < 0 else "") + f"${abs(value):,.2f}".removesuffix(".00")
            label(x + (14 if value >= 0 else -14), y+offset+5, amount, 15, color,
                  "start" if value >= 0 else "end", True)
            for center, count in [(781, row.hits), (912, row.calls)]:
                dot(center-16, y+offset, policy)
                label(center+3, y+offset+5, int(count), 16, color, bold=True)
    line(36, 463, 964, 463)
    label(36, 491, "Each hit covers the highest demand hour on one of the summer’s ten peak days.", 15, ink)
    label(36, 513, "U.S. EIA-930 demand and forecasts   /   Illustrative contract   /   USD 250 per MWh curtailed", 13)
    path.write_text("\n".join(svg + ["</g></svg>"]) + "\n", encoding="utf-8")
