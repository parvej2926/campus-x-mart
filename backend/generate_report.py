import io
import xml.etree.ElementTree as ET

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

from database import get_connection


def get_market_report_data() -> dict:
    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute("SELECT COUNT(*) FROM items;")
        total_listings = cursor.fetchone()[0] or 0

        cursor.execute("SELECT COUNT(*) FROM users;")
        total_users = cursor.fetchone()[0] or 0

        cursor.execute("SELECT COUNT(*) FROM orders WHERE status = 'COMPLETED';")
        completed_orders = cursor.fetchone()[0] or 0

        cursor.execute("SELECT COALESCE(SUM(agreed_price), 0) FROM orders WHERE status = 'COMPLETED';")
        revenue = float(cursor.fetchone()[0] or 0)

        cursor.execute(
            "SELECT category, COUNT(*) FROM items GROUP BY category ORDER BY COUNT(*) DESC LIMIT 3;"
        )
        top_categories = cursor.fetchall()
    finally:
        cursor.close()
        connection.close()

    return {
        "total_listings": total_listings,
        "total_users": total_users,
        "completed_orders": completed_orders,
        "revenue": revenue,
        "top_categories": [
            {"category": category, "count": count} for category, count in top_categories
        ],
    }


def generate_crystal_report_data() -> bytes:
    report_data = get_market_report_data()
    root = ET.Element("marketReport")
    summary = ET.SubElement(root, "summary")
    for key in ("total_listings", "total_users", "completed_orders"):
        ET.SubElement(summary, key).text = str(report_data[key])
    ET.SubElement(summary, "revenue").text = f"{report_data['revenue']:.2f}"

    categories = ET.SubElement(root, "topCategories")
    for category_data in report_data["top_categories"]:
        category = ET.SubElement(categories, "category")
        ET.SubElement(category, "name").text = str(category_data["category"])
        ET.SubElement(category, "listingCount").text = str(category_data["count"])

    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def generate_market_report() -> bytes:
    report_data = get_market_report_data()
    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=A4)
    width, height = A4

    c.setTitle("Campus X Mart Market Report")
    c.setFont("Helvetica-Bold", 20)
    c.drawString(50, height - 60, "Campus X Mart Market Report")

    c.setFont("Helvetica", 12)
    lines = [
        f"- Total listings: {report_data['total_listings']}",
        f"- Registered users: {report_data['total_users']}",
        f"- Completed orders: {report_data['completed_orders']}",
        f"- Revenue from completed orders: ৳{report_data['revenue']:,.2f}",
        "- Top categories: " + (
            ", ".join(
                f"{item['category']} ({item['count']})"
                for item in report_data["top_categories"]
            )
            if report_data["top_categories"]
            else "N/A"
        ),
        "- Admin notes: Review item quality, verification status, and seller activity.",
    ]

    y = height - 110
    for line in lines:
        c.drawString(60, y, line)
        y -= 22

    c.setFont("Helvetica-Bold", 14)
    c.drawString(50, 120, "Prepared for campus marketplace review")
    c.save()

    return buffer.getvalue()


if __name__ == "__main__":
    print(len(generate_market_report()))
