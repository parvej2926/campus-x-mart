import xml.etree.ElementTree as ET


def test_crystal_report_xml_export_is_admin_only_and_contains_market_data(
    client, make_user, make_item
):
    admin = make_user(role="ADMIN", verified=True)
    seller = make_user(verified=True)
    make_item(seller=seller, category="Books")

    anonymous_response = client.get("/api/reports/crystal-data.xml")
    student_response = client.get(
        "/api/reports/crystal-data.xml", headers=seller["headers"]
    )
    admin_response = client.get(
        "/api/reports/crystal-data.xml", headers=admin["headers"]
    )

    assert anonymous_response.status_code == 401
    assert student_response.status_code == 403
    assert admin_response.status_code == 200
    assert admin_response.headers["content-type"].startswith("application/xml")
    assert "attachment; filename=campus_x_mart_report.xml" in admin_response.headers[
        "content-disposition"
    ]

    root = ET.fromstring(admin_response.content)
    assert root.findtext("./summary/total_listings") == "1"
    assert root.findtext("./summary/total_users") == "2"
    assert root.findtext("./topCategories/category/name") == "Books"
    assert root.findtext("./topCategories/category/listingCount") == "1"
