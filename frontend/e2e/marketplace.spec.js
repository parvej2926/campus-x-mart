import { test, expect } from "@playwright/test";

const user = {
  id: 1,
  user_id: 1,
  username: "student",
  full_name: "Campus Student",
  email: "student@example.com",
  role: "STUDENT",
  email_verified: true,
  phone_verified: false,
};

async function mockApi(page, { authenticated = false } = {}) {
  await page.route("**/api/**", async (route) => {
    const url = new URL(route.request().url());
    const method = route.request().method();
    let body = {};

    if (method !== "GET") {
      try {
        body = route.request().postDataJSON() || {};
      } catch {
        body = {};
      }
    }

    if (url.pathname === "/api/auth/me") {
      if (!authenticated) return route.fulfill({ status: 401, body: JSON.stringify({ detail: "Not authenticated." }) });
      return route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ user }) });
    }
    if (url.pathname === "/api/auth/login" && method === "POST") {
      expect(body.email).toBe("student@example.com");
      return route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ user }) });
    }
    if (url.pathname === "/api/items" && method === "GET") {
      return route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({
          items: [{
            item_id: 7,
            name: "Desk lamp",
            description: "Bright study lamp",
            price: 500,
            category: "Electronics",
            item_condition: "USED_GOOD",
            status: "AVAILABLE",
            media_url: null,
            uploaded_video_url: null,
            video_url: null,
            seller: { full_name: "Seller Student" },
            average_rating: null,
            seller_rating: null,
            review_count: 0,
            current_reaction: null,
            comment_count: 0,
            my_order_status: null,
          }],
          total: 1,
        }),
      });
    }
    if (url.pathname === "/api/locations" && method === "GET") {
      return route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ locations: [] }) });
    }
    if (url.pathname === "/api/locations" && method === "POST") {
      expect(body.latitude).toBeGreaterThan(-90);
      expect(body.longitude).toBeGreaterThan(-180);
      return route.fulfill({
        status: 201,
        contentType: "application/json",
        body: JSON.stringify({
          location: {
            location_id: 9,
            location_name: body.location_name,
            campus_name: body.campus_name,
            address: body.address,
            latitude: body.latitude,
            longitude: body.longitude,
            created_at: "2026-01-01T00:00:00Z",
          },
        }),
      });
    }
    if (url.pathname === "/api/listings/mine" && method === "GET") {
      return route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ items: [] }) });
    }
    if (url.pathname === "/api/listings" && method === "POST") {
      expect(body.name).toBe("Study chair");
      return route.fulfill({
        status: 201,
        contentType: "application/json",
        body: JSON.stringify({
          item: {
            item_id: 8,
            name: body.name,
            description: body.description,
            price: body.price,
            category: body.category,
            item_condition: body.item_condition,
            status: "AVAILABLE",
            media_url: null,
            uploaded_video_url: null,
          },
        }),
      });
    }
    if (url.pathname === "/api/notifications") {
      return route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ notifications: [], unread_count: 0 }) });
    }
    if (url.pathname === "/api/messages/conversations") {
      return route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ conversations: [] }) });
    }
    if (url.pathname === "/api/ws/ticket") {
      return route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ ticket: "test-ticket" }) });
    }
    return route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({}) });
  });
}

test("student can sign in", async ({ page }) => {
  await mockApi(page);
  await page.goto("/login");
  await page.getByLabel("Campus email").fill("student@example.com");
  await page.getByLabel("Password").fill("password123");
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page.getByText("Campus Student")).toBeVisible();
});

test("authenticated student can browse products", async ({ page }) => {
  await mockApi(page, { authenticated: true });
  await page.goto("/products");
  await expect(page.getByRole("heading", { name: "Products" })).toBeVisible();
  await expect(page.getByText("Desk lamp")).toBeVisible({ timeout: 10_000 });
});

test("verified student can create a listing", async ({ page }) => {
  await mockApi(page, { authenticated: true });
  await page.goto("/sell");
  await page.getByLabel("What are you selling?").fill("Study chair");
  await page.getByLabel("Description").fill("Comfortable chair for studying");
  await page.getByLabel("Price").fill("1200");
  await page.getByLabel("Category").fill("Furniture");
  await page.getByRole("button", { name: /Publish item/i }).click();
  await expect(page.getByText("Your listing is live.")).toBeVisible({ timeout: 10_000 });
});

test("student can select a meetup location from the map", async ({ page }) => {
  await page.route("**/tile.openstreetmap.org/**", (route) => route.abort());
  await mockApi(page, { authenticated: true });
  await page.goto("/sell");
  await page.getByRole("button", { name: "＋ Add location" }).click();

  const map = page.locator(".location-picker-map");
  await expect(map).toBeVisible();
  await map.click({ position: { x: 180, y: 120 } });
  await expect(page.getByLabel("Location name")).toHaveValue(/^Map point /);
  await expect(page.locator(".location-coordinates")).toContainText("Selected:");

  await page.getByRole("button", { name: "Add to campus locations" }).click();
  await expect(page.getByText("Campus location added.")).toBeVisible();
});
