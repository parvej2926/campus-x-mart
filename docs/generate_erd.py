import html
import math
import re
from collections import Counter
from pathlib import Path

from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A1, A3, landscape
from reportlab.pdfgen import canvas


ROOT = Path(__file__).resolve().parents[1]
SCHEMA_PATH = ROOT / "database" / "schema.sql"
PDF_PATH = Path(__file__).resolve().with_name("ERD.pdf")
SVG_PATH = Path(__file__).resolve().with_name("ERD.svg")
SIMPLE_PDF_PATH = Path(__file__).resolve().with_name("ERD-simple.pdf")
SIMPLE_SVG_PATH = Path(__file__).resolve().with_name("ERD-simple.svg")

TABLE_PATTERN = re.compile(r"CREATE TABLE\s+(\w+)\s*\((.*?)\n\);", re.IGNORECASE | re.DOTALL)
COLUMN_PATTERN = re.compile(
    r"^\s{4}([a-zA-Z_]\w*)\s+([A-Z][A-Z0-9_]*(?:\s*\([^)]*\))?)(?:\s+(.*?))?,?\s*$",
    re.IGNORECASE,
)
INLINE_REFERENCE_PATTERN = re.compile(
    r"REFERENCES\s+(\w+)\s*\(([^)]+)\)", re.IGNORECASE
)
TABLE_REFERENCE_PATTERN = re.compile(
    r"FOREIGN KEY\s*\(([^)]+)\)\s*REFERENCES\s+(\w+)\s*\(([^)]+)\)",
    re.IGNORECASE | re.DOTALL,
)

GROUPS = [
    (
        "IDENTITY & AUTH",
        "#dbeafe",
        ["users", "verification_codes", "user_sessions", "websocket_tickets"],
    ),
    (
        "MARKETPLACE",
        "#dcfce7",
        ["locations", "items", "item_media", "item_predictions"],
    ),
    (
        "POSTS & ENGAGEMENT",
        "#fef3c7",
        [
            "posts",
            "post_media",
            "post_comments",
            "post_reactions",
            "item_comments",
            "item_reactions",
            "reviews",
        ],
    ),
    (
        "ORDERS & OPERATIONS",
        "#ede9fe",
        ["orders", "messages", "message_hidden_for", "notifications", "reports"],
    ),
]

PAGE_WIDTH, PAGE_HEIGHT = landscape(A1)
MARGIN_X = 92
COLUMN_WIDTH = 520
COLUMN_GAP = 38
CARD_HEADER_HEIGHT = 30
ROW_HEIGHT = 16
CARD_BOTTOM_PADDING = 8
CARD_GAP = 18
HEADER_TOP = PAGE_HEIGHT - 132


def _column_names(value):
    return [name.strip() for name in value.split(",")]


def read_schema():
    sql = SCHEMA_PATH.read_text(encoding="utf-8")
    tables = {}
    relationships = []

    for table_name, body in TABLE_PATTERN.findall(sql):
        columns = []
        for line in body.splitlines():
            match = COLUMN_PATTERN.match(line)
            if not match:
                continue
            name, sql_type, remainder = match.groups()
            if name.upper() in {"CHECK", "CONSTRAINT", "FOREIGN", "PRIMARY", "UNIQUE"}:
                continue
            remainder = remainder or ""
            columns.append(
                {
                    "name": name,
                    "type": re.sub(r"\s+", "", sql_type).upper(),
                    "primary_key": "PRIMARY KEY" in remainder.upper(),
                    "foreign_key": False,
                }
            )
            reference = INLINE_REFERENCE_PATTERN.search(remainder)
            if reference:
                target_table, target_columns = reference.groups()
                relationships.append(
                    (table_name, name, target_table, _column_names(target_columns)[0])
                )
                columns[-1]["foreign_key"] = True

        for primary_key in re.finditer(r"PRIMARY KEY\s*\(([^)]+)\)", body, re.IGNORECASE):
            primary_columns = set(_column_names(primary_key.group(1)))
            for column in columns:
                if column["name"] in primary_columns:
                    column["primary_key"] = True

        for reference in TABLE_REFERENCE_PATTERN.finditer(body):
            source_columns, target_table, target_columns = reference.groups()
            for source_column, target_column in zip(
                _column_names(source_columns), _column_names(target_columns)
            ):
                relationships.append(
                    (table_name, source_column, target_table, target_column)
                )
                for column in columns:
                    if column["name"] == source_column:
                        column["foreign_key"] = True

        tables[table_name] = columns

    ordered_tables = [table for _, _, group_tables in GROUPS for table in group_tables]
    missing = set(tables) - set(ordered_tables)
    unknown = set(ordered_tables) - set(tables)
    if missing or unknown:
        raise ValueError(f"ERD table layout is out of sync. Unplaced={sorted(missing)}, unknown={sorted(unknown)}")

    for source_table, source_column, target_table, target_column in relationships:
        if source_table not in tables or target_table not in tables:
            raise ValueError(f"Foreign key points to an unknown table: {source_table} -> {target_table}")
        if not any(column["name"] == source_column for column in tables[source_table]):
            raise ValueError(f"Foreign key column is missing: {source_table}.{source_column}")
        if not any(column["name"] == target_column for column in tables[target_table]):
            raise ValueError(f"Referenced column is missing: {target_table}.{target_column}")

    return tables, relationships


class Diagram:
    def __init__(self, pdf_canvas, page_height=PAGE_HEIGHT):
        self.pdf_canvas = pdf_canvas
        self.page_height = page_height
        self.svg_elements = []

    def rect(self, x, y, width, height, fill, stroke="#cbd5e1", radius=7):
        self.pdf_canvas.setFillColor(HexColor(fill))
        self.pdf_canvas.setStrokeColor(HexColor(stroke))
        self.pdf_canvas.setLineWidth(0.8)
        self.pdf_canvas.roundRect(x, y, width, height, radius, fill=1, stroke=1)
        svg_y = self.page_height - y - height
        self.svg_elements.append(
            f'<rect x="{x:.1f}" y="{svg_y:.1f}" width="{width:.1f}" '
            f'height="{height:.1f}" rx="{radius}" fill="{fill}" stroke="{stroke}"/>'
        )

    def line(self, x1, y1, x2, y2, color="#64748b", width=0.8):
        self.pdf_canvas.setStrokeColor(HexColor(color))
        self.pdf_canvas.setLineWidth(width)
        self.pdf_canvas.line(x1, y1, x2, y2)
        self.svg_elements.append(
            f'<line x1="{x1:.1f}" y1="{self.page_height - y1:.1f}" '
            f'x2="{x2:.1f}" y2="{self.page_height - y2:.1f}" '
            f'stroke="{color}" stroke-width="{width:.1f}"/>'
        )

    def polyline(self, points, color="#64748b", width=0.8):
        path = self.pdf_canvas.beginPath()
        path.moveTo(*points[0])
        for point in points[1:]:
            path.lineTo(*point)
        self.pdf_canvas.setStrokeColor(HexColor(color))
        self.pdf_canvas.setLineWidth(width)
        self.pdf_canvas.drawPath(path, fill=0, stroke=1)
        svg_points = " ".join(
            f"{x:.1f},{self.page_height - y:.1f}" for x, y in points
        )
        self.svg_elements.append(
            f'<polyline points="{svg_points}" fill="none" stroke="{color}" '
            f'stroke-width="{width:.1f}"/>'
        )

    def text(
        self,
        x,
        y,
        value,
        size=9,
        color="#172033",
        bold=False,
        anchor="start",
    ):
        font = "Helvetica-Bold" if bold else "Helvetica"
        self.pdf_canvas.setFont(font, size)
        self.pdf_canvas.setFillColor(HexColor(color))
        if anchor == "end":
            self.pdf_canvas.drawRightString(x, y, value)
        elif anchor == "middle":
            self.pdf_canvas.drawCentredString(x, y, value)
        else:
            self.pdf_canvas.drawString(x, y, value)
        self.svg_elements.append(
            f'<text x="{x:.1f}" y="{self.page_height - y:.1f}" '
            f'font-family="Helvetica, Arial, sans-serif" font-size="{size}" '
            f'font-weight="{"700" if bold else "400"}" fill="{color}" '
            f'text-anchor="{anchor}">{html.escape(value)}</text>'
        )

    def arrowhead(self, x1, y1, x2, y2, color="#64748b"):
        angle = math.atan2(y2 - y1, x2 - x1)
        length = 7
        half_width = 3.2
        base_x = x2 - length * math.cos(angle)
        base_y = y2 - length * math.sin(angle)
        points = [
            (x2, y2),
            (
                base_x + half_width * math.sin(angle),
                base_y - half_width * math.cos(angle),
            ),
            (
                base_x - half_width * math.sin(angle),
                base_y + half_width * math.cos(angle),
            ),
        ]
        path = self.pdf_canvas.beginPath()
        path.moveTo(*points[0])
        path.lineTo(*points[1])
        path.lineTo(*points[2])
        path.close()
        self.pdf_canvas.setFillColor(HexColor(color))
        self.pdf_canvas.drawPath(path, fill=1, stroke=0)
        svg_points = " ".join(
            f"{x:.1f},{self.page_height - y:.1f}" for x, y in points
        )
        self.svg_elements.append(
            f'<polygon points="{svg_points}" fill="{color}"/>'
        )

    def self_reference(self, box, color="#64748b"):
        x, y, width, height = box
        start = (x + width, y + height * 0.62)
        end = (x + width, y + height * 0.42)
        control_1 = (x + width + 22, y + height * 0.80)
        control_2 = (x + width + 22, y + height * 0.24)
        self.pdf_canvas.setStrokeColor(HexColor(color))
        self.pdf_canvas.setLineWidth(0.8)
        self.pdf_canvas.bezier(*start, *control_1, *control_2, *end)
        self.svg_elements.append(
            f'<path d="M {start[0]:.1f} {self.page_height - start[1]:.1f} '
            f'C {control_1[0]:.1f} {self.page_height - control_1[1]:.1f}, '
            f'{control_2[0]:.1f} {self.page_height - control_2[1]:.1f}, '
            f'{end[0]:.1f} {self.page_height - end[1]:.1f}" '
            f'fill="none" stroke="{color}" stroke-width="0.8"/>'
        )
        self.arrowhead(*control_2, *end, color=color)


def card_height(columns):
    return CARD_HEADER_HEIGHT + len(columns) * ROW_HEIGHT + CARD_BOTTOM_PADDING


def place_tables(tables):
    positions = {}
    for group_index, (_, _, table_names) in enumerate(GROUPS):
        x = MARGIN_X + group_index * (COLUMN_WIDTH + COLUMN_GAP)
        top = HEADER_TOP
        for table_name in table_names:
            height = card_height(tables[table_name])
            y = top - height
            positions[table_name] = (x, y, COLUMN_WIDTH, height, group_index)
            top = y - CARD_GAP
    return positions


def edge_points(source_box, target_box):
    sx, sy, sw, sh, source_group = source_box
    tx, ty, tw, th, target_group = target_box
    if source_group == target_group:
        source_center = sy + sh / 2
        target_center = ty + th / 2
        if target_center > source_center:
            return (sx + sw / 2, sy + sh), (tx + tw / 2, ty + th)
        return (sx + sw / 2, sy), (tx + tw / 2, ty + th)
    if target_group > source_group:
        return (sx + sw, sy + sh / 2), (tx, ty + th / 2)
    return (sx, sy + sh / 2), (tx + tw, ty + th / 2)


def draw_relationships(diagram, relationships, positions):
    pair_counts = Counter((source, target) for source, _, target, _ in relationships)
    pair_seen = Counter()
    long_routes = [
        index
        for index, (source, _, target, _) in enumerate(relationships)
        if abs(positions[source][4] - positions[target][4]) > 1
    ]
    long_route_order = {index: order for order, index in enumerate(long_routes)}
    lower_route = min(box[1] for box in positions.values()) - 30

    for relation_index, (source, _, target, _) in enumerate(relationships):
        pair = (source, target)
        pair_index = pair_seen[pair]
        pair_seen[pair] += 1
        if source == target:
            diagram.self_reference(positions[source][:4])
            continue
        start, end = edge_points(positions[source], positions[target])
        count = pair_counts[pair]
        offset = 0
        if count > 1:
            offset = (pair_index - (count - 1) / 2) * 4
            start = (start[0], start[1] + offset)
            end = (end[0], end[1] + offset)

        source_box = positions[source]
        target_box = positions[target]
        source_group = source_box[4]
        target_group = target_box[4]
        if source_group == target_group:
            route_x = (
                source_box[0] - 12
                if source_group > 0
                else source_box[0] + source_box[2] + 12
            )
            points = [start, (route_x, start[1]), (route_x, end[1]), end]
        elif abs(source_group - target_group) == 1:
            points = [start, end]
        else:
            source_lane = (
                source_box[0] - 12
                if target_group < source_group
                else source_box[0] + source_box[2] + 12
            )
            target_lane = (
                target_box[0] - 12
                if source_group < target_group
                else target_box[0] + target_box[2] + 12
            )
            route_y = lower_route - long_route_order[relation_index] * 3
            points = [
                start,
                (source_lane, start[1]),
                (source_lane, route_y),
                (target_lane, route_y),
                (target_lane, end[1]),
                end,
            ]
        diagram.polyline(points, color="#94a3b8", width=0.7)
        diagram.arrowhead(*points[-2], *points[-1], color="#64748b")


def draw_cards(diagram, tables, positions):
    for group_index, (group_name, color, table_names) in enumerate(GROUPS):
        x = MARGIN_X + group_index * (COLUMN_WIDTH + COLUMN_GAP)
        diagram.text(x, PAGE_HEIGHT - 107, group_name, size=11, color="#334155", bold=True)

        for table_name in table_names:
            x, y, width, height, _ = positions[table_name]
            columns = tables[table_name]
            diagram.rect(x, y, width, height, fill="#ffffff")
            diagram.rect(
                x + 0.4,
                y + height - CARD_HEADER_HEIGHT,
                width - 0.8,
                CARD_HEADER_HEIGHT,
                fill=color,
                stroke=color,
                radius=6,
            )
            diagram.text(
                x + 12,
                y + height - 19,
                table_name,
                size=11,
                color="#172033",
                bold=True,
            )

            for index, column in enumerate(columns):
                baseline = y + height - CARD_HEADER_HEIGHT - 10.5 - index * ROW_HEIGHT
                key_tags = []
                if column["primary_key"]:
                    key_tags.append("PK")
                if column["foreign_key"]:
                    key_tags.append("FK")
                diagram.text(
                    x + 10,
                    baseline,
                    ",".join(key_tags),
                    size=7.5,
                    color="#475569",
                    bold=bool(key_tags),
                )
                diagram.text(
                    x + 48,
                    baseline,
                    column["name"],
                    size=9,
                    color="#172033",
                    bold=column["primary_key"],
                )
                diagram.text(
                    x + width - 10,
                    baseline,
                    column["type"],
                    size=8,
                    color="#64748b",
                    anchor="end",
                )


def make_diagram():
    tables, relationships = read_schema()
    positions = place_tables(tables)
    pdf_canvas = canvas.Canvas(str(PDF_PATH), pagesize=(PAGE_WIDTH, PAGE_HEIGHT))
    pdf_canvas.setTitle("Campus X Mart Entity Relationship Diagram")
    pdf_canvas.setAuthor("Campus X Mart")
    diagram = Diagram(pdf_canvas)

    pdf_canvas.setFillColor(HexColor("#f8fafc"))
    pdf_canvas.rect(0, 0, PAGE_WIDTH, PAGE_HEIGHT, fill=1, stroke=0)
    diagram.svg_elements.append(
        f'<rect x="0" y="0" width="{PAGE_WIDTH:.1f}" height="{PAGE_HEIGHT:.1f}" fill="#f8fafc"/>'
    )
    diagram.text(
        MARGIN_X,
        PAGE_HEIGHT - 48,
        "Campus X Mart — Entity Relationship Diagram",
        size=20,
        color="#0f172a",
        bold=True,
    )
    diagram.text(
        MARGIN_X,
        PAGE_HEIGHT - 68,
        f"PostgreSQL schema · {len(tables)} entities · {len(relationships)} foreign-key relationships",
        size=10,
        color="#475569",
    )

    draw_relationships(diagram, relationships, positions)
    draw_cards(diagram, tables, positions)

    footer_y = 32
    diagram.text(
        MARGIN_X,
        footer_y + 20,
        "PK = primary key    FK = foreign key    Connector points from the FK table to its referenced key (1:N).",
        size=9,
        color="#334155",
    )
    diagram.text(
        MARGIN_X,
        footer_y + 5,
        "Generated from database/schema.sql. Composite and self-referencing foreign keys are included.",
        size=8,
        color="#64748b",
    )

    pdf_canvas.showPage()
    pdf_canvas.save()

    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{PAGE_WIDTH:.1f}pt" '
        f'height="{PAGE_HEIGHT:.1f}pt" viewBox="0 0 {PAGE_WIDTH:.1f} {PAGE_HEIGHT:.1f}">',
        "<title>Campus X Mart Entity Relationship Diagram</title>",
        *diagram.svg_elements,
        "</svg>",
    ]
    SVG_PATH.write_text("\n".join(svg) + "\n", encoding="utf-8")
    print(
        f"Created {PDF_PATH.name} and {SVG_PATH.name}: "
        f"{len(tables)} entities, {len(relationships)} foreign keys, "
        f"{PAGE_WIDTH:.0f} × {PAGE_HEIGHT:.0f} pt."
    )


def draw_simple_card(diagram, card, x, y, width, header_color):
    title, table_name, fields = card
    header_height = 30
    row_height = 21
    height = header_height + len(fields) * row_height + 12
    diagram.rect(x, y, width, height, fill="#ffffff")
    diagram.rect(
        x + 0.4,
        y + height - header_height,
        width - 0.8,
        header_height,
        fill=header_color,
        stroke=header_color,
        radius=6,
    )
    diagram.text(x + 12, y + height - 20, title, size=12, bold=True)
    diagram.text(
        x + width - 10,
        y + height - 19,
        table_name,
        size=8,
        color="#475569",
        anchor="end",
    )

    for index, (key_type, label) in enumerate(fields):
        baseline = y + height - header_height - 14 - index * row_height
        diagram.text(
            x + 12,
            baseline,
            key_type,
            size=8,
            color="#475569",
            bold=bool(key_type),
        )
        diagram.text(x + 54, baseline, label, size=9.5)
    return (x, y, width, height)


def make_simple_diagram():
    page_width, page_height = landscape(A3)
    simple_canvas = canvas.Canvas(
        str(SIMPLE_PDF_PATH), pagesize=(page_width, page_height)
    )
    simple_canvas.setTitle("Campus X Mart Simple Entity Relationship Diagram")
    simple_canvas.setAuthor("Campus X Mart")
    diagram = Diagram(simple_canvas, page_height=page_height)

    simple_canvas.setFillColor(HexColor("#f8fafc"))
    simple_canvas.rect(0, 0, page_width, page_height, fill=1, stroke=0)
    diagram.svg_elements.append(
        f'<rect x="0" y="0" width="{page_width:.1f}" '
        f'height="{page_height:.1f}" fill="#f8fafc"/>'
    )
    diagram.text(
        48,
        page_height - 42,
        "Campus X Mart — Simple ER Diagram",
        size=20,
        color="#0f172a",
        bold=True,
    )
    diagram.text(
        48,
        page_height - 64,
        "Core marketplace data only. Login, uploads, moderation and system tables are left out for clarity.",
        size=10,
        color="#475569",
    )

    cards = {
        "users": (
            "Users",
            "users",
            [
                ("PK", "user_id"),
                ("", "username"),
                ("", "email"),
                ("", "phone"),
            ],
        ),
        "locations": (
            "Locations",
            "locations",
            [
                ("PK", "location_id"),
                ("", "location_name"),
                ("", "campus_name"),
            ],
        ),
        "items": (
            "Listings",
            "items",
            [
                ("PK", "item_id"),
                ("FK", "seller_id -> Users"),
                ("FK", "location_id -> Locations"),
                ("", "name"),
                ("", "price"),
                ("", "status"),
            ],
        ),
        "item_comments": (
            "Comments",
            "item_comments",
            [
                ("PK", "comment_id"),
                ("FK", "item_id -> Listings"),
                ("FK", "author_id -> Users"),
                ("", "comment_text"),
            ],
        ),
        "item_reactions": (
            "Reactions",
            "item_reactions",
            [
                ("PK", "item_id + user_id"),
                ("FK", "item_id -> Listings"),
                ("FK", "user_id -> Users"),
                ("", "reaction_type"),
            ],
        ),
        "reviews": (
            "Reviews",
            "reviews",
            [
                ("PK", "review_id"),
                ("FK", "item_id -> Listings"),
                ("FK", "user_id -> Users"),
                ("", "rating (1-5)"),
            ],
        ),
        "orders": (
            "Orders",
            "orders",
            [
                ("PK", "order_id"),
                ("FK", "item_id -> Listings"),
                ("FK", "buyer_id -> Users"),
                ("FK", "seller_id -> Users"),
                ("", "agreed_price"),
                ("", "status"),
            ],
        ),
    }

    positions = {}
    positions["users"] = draw_simple_card(
        diagram, cards["users"], 50, 520, 255, "#dbeafe"
    )
    positions["items"] = draw_simple_card(
        diagram, cards["items"], 468, 520, 255, "#dcfce7"
    )
    positions["locations"] = draw_simple_card(
        diagram, cards["locations"], 886, 520, 255, "#dbeafe"
    )

    bottom_cards = [
        ("item_comments", 30, "#fef3c7"),
        ("item_reactions", 322, "#fef3c7"),
        ("reviews", 614, "#fef3c7"),
        ("orders", 906, "#ede9fe"),
    ]
    for table_name, x, color in bottom_cards:
        positions[table_name] = draw_simple_card(
            diagram, cards[table_name], x, 220, 255, color
        )

    user_box = positions["users"]
    item_box = positions["items"]
    location_box = positions["locations"]
    simple_canvas.setStrokeColor(HexColor("#64748b"))
    simple_canvas.setLineWidth(1.2)
    diagram.polyline(
        [
            (user_box[0] + user_box[2], user_box[1] + user_box[3] / 2),
            (item_box[0], item_box[1] + item_box[3] / 2),
        ],
        color="#64748b",
        width=1.2,
    )
    diagram.arrowhead(
        user_box[0] + user_box[2],
        user_box[1] + user_box[3] / 2,
        item_box[0],
        item_box[1] + item_box[3] / 2,
        color="#64748b",
    )
    diagram.polyline(
        [
            (location_box[0], location_box[1] + location_box[3] / 2),
            (item_box[0] + item_box[2], item_box[1] + item_box[3] / 2),
        ],
        color="#64748b",
        width=1.2,
    )
    diagram.arrowhead(
        location_box[0],
        location_box[1] + location_box[3] / 2,
        item_box[0] + item_box[2],
        item_box[1] + item_box[3] / 2,
        color="#64748b",
    )

    item_targets = [
        ("item_comments", 490),
        ("item_reactions", 550),
        ("reviews", 640),
        ("orders", 700),
    ]
    for table_name, source_x in item_targets:
        target_box = positions[table_name]
        start = (source_x, item_box[1])
        end = (target_box[0] + target_box[2] / 2, target_box[1] + target_box[3])
        diagram.polyline([start, end], color="#64748b", width=1.0)
        diagram.arrowhead(*start, *end, color="#64748b")

    diagram.text(335, 589, "seller", size=8, color="#475569", anchor="middle")
    diagram.text(814, 589, "optional location", size=8, color="#475569", anchor="middle")
    simple_canvas.setFillColor(HexColor("#f8fafc"))
    for table_name, label in [
        ("item_comments", "comments"),
        ("item_reactions", "reactions"),
        ("reviews", "reviews"),
        ("orders", "orders"),
    ]:
        target_box = positions[table_name]
        target_center_x = target_box[0] + target_box[2] / 2
        source_x = next(x for target, x in item_targets if target == table_name)
        label_x = (source_x + target_center_x) / 2
        label_y = (item_box[1] + target_box[1] + target_box[3]) / 2 + 5
        diagram.rect(label_x - 38, label_y - 4, 76, 15, fill="#f8fafc", stroke="#f8fafc", radius=2)
        diagram.text(label_x, label_y, label, size=8, color="#475569", anchor="middle")

    diagram.text(48, 164, "How to read the relationships", size=11, bold=True)
    diagram.text(
        48,
        143,
        "One user can own many listings; one location can be used by many listings.",
        size=9.5,
    )
    diagram.text(
        48,
        125,
        "A listing can have many comments, reactions, reviews and order records.",
        size=9.5,
    )
    diagram.text(
        48,
        107,
        "Comments, reactions and reviews also link to a user; each order links to a buyer and a seller.",
        size=9.5,
    )
    diagram.text(
        48,
        77,
        "PK = primary key    FK = foreign key    Arrows show one-to-many relationships.",
        size=8.5,
        color="#475569",
    )

    simple_canvas.showPage()
    simple_canvas.save()
    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{page_width:.1f}pt" '
        f'height="{page_height:.1f}pt" viewBox="0 0 {page_width:.1f} {page_height:.1f}">',
        "<title>Campus X Mart Simple Entity Relationship Diagram</title>",
        *diagram.svg_elements,
        "</svg>",
    ]
    SIMPLE_SVG_PATH.write_text("\n".join(svg) + "\n", encoding="utf-8")
    print(
        f"Created {SIMPLE_PDF_PATH.name} and {SIMPLE_SVG_PATH.name}: "
        f"{len(cards)} core entities."
    )


if __name__ == "__main__":
    make_diagram()
    make_simple_diagram()
