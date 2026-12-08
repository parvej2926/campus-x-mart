# Campus X Mart — Feature and Function Map

This document maps the 24 requested features to the related functions, React
components, API endpoints, and configuration used in the project. Click a source
link to open the relevant file at the referenced line. Implementation limitations
are noted in the relevant feature descriptions.

## Feature-to-code map

| # | Feature | Related function / component |
|---|---|---|
| 1 | ERD (scalable PDF) | [ERD.pdf](./ERD.pdf), [ERD.svg](./ERD.svg); database table definitions: [schema.sql](../database/schema.sql#L6) |
| 2 | Real-time comments without refreshing | Frontend: [refreshComments](../frontend/src/WorkspaceApp.jsx#L1022), [submitProductComment](../frontend/src/WorkspaceApp.jsx#L1049), [marketplace WebSocket listener](../frontend/src/WorkspaceApp.jsx#L740). Backend: [create_item_comment](../backend/main.py#L1895), [broadcast_marketplace_event](../backend/main.py#L524), [websocket_marketplace](../backend/main.py#L1100) |
| 3 | Like/dislike buttons with live counts | Frontend: [toggleProductReaction](../frontend/src/WorkspaceApp.jsx#L1012), [live reaction update listener](../frontend/src/WorkspaceApp.jsx#L753). Backend: [item_reaction_summary](../backend/main.py#L1678), [set_item_reaction](../backend/main.py#L1804), [remove_item_reaction](../backend/main.py#L1840) |
| 4 | Live unique-username check without reloading | Frontend: [AuthPage availability check](../frontend/src/WorkspaceApp.jsx#L211), username-check effect/request: [WorkspaceApp.jsx](../frontend/src/WorkspaceApp.jsx#L217). Backend: [check_username](../backend/main.py#L1155) |
| 5 | Email and phone verification | Frontend: [sendCode](../frontend/src/WorkspaceApp.jsx#L1317), [verifyCode](../frontend/src/WorkspaceApp.jsx#L1327). Backend: [send_verification_route](../backend/main.py#L1265), [verify_route](../backend/main.py#L1272), [verify_destination](../backend/main.py#L811), [send_verification_code](../backend/verification_delivery.py#L26) |
| 6 | Multiple text boxes and dropdowns | Reusable input: [Field](../frontend/src/WorkspaceApp.jsx#L108); listing form state: [updateListing](../frontend/src/WorkspaceApp.jsx#L884); listing form text/date/select fields: [WorkspaceApp.jsx](../frontend/src/WorkspaceApp.jsx#L1588) |
| 7 | Rating for individual posts/items or the app/site | Item reviews and ratings: [RatingStars](../frontend/src/WorkspaceApp.jsx#L150), [loadItemReviews](../frontend/src/WorkspaceApp.jsx#L1102), [submitReview](../frontend/src/WorkspaceApp.jsx#L1144), [upsert_item_review](../backend/main.py#L1746). There is no overall app/site rating. |
| 8 | Pagination | Frontend page size and API parameters: [WorkspaceApp.jsx](../frontend/src/WorkspaceApp.jsx#L13), [product loader](../frontend/src/WorkspaceApp.jsx#L485), [page controls](../frontend/src/WorkspaceApp.jsx#L1510). Backend: [list_products](../backend/main.py#L1540) |
| 9 | Embedded audio/video playback | YouTube URL validation/embed: [youtubeEmbedUrl](../frontend/src/youtube.js#L12), [YouTube iframe](../frontend/src/WorkspaceApp.jsx#L1490). Uploaded-audio player: [WorkspaceApp.jsx](../frontend/src/WorkspaceApp.jsx#L1489); listing media upload: [upload_listing_media](../backend/main.py#L1322). YouTube embeds and uploaded audio are supported; there is no third-party database integration. |
| 10 | Map and location integration | Interactive map picker: [LocationPicker](../frontend/src/LocationPicker.jsx#L17); map URL helpers: [googleMapsSearchUrl](../frontend/src/locationUtils.js#L14), [googleMapsEmbedUrl](../frontend/src/locationUtils.js#L20); embedded map: [WorkspaceApp.jsx](../frontend/src/WorkspaceApp.jsx#L1608); backend: [create_location](../backend/main.py#L860) |
| 11 | Session or JWT-based login/logout | Frontend API/session handling: [apiFetch](../frontend/src/api.js#L73); backend login: [login_route](../backend/main.py#L1178), [logout_auth_session](../backend/main.py#L1234). Session/JWT operations: [create_session](../backend/auth_sessions.py#L28), [rotate_session](../backend/auth_sessions.py#L47), [revoke_session](../backend/auth_sessions.py#L102), [set_session_cookies](../backend/auth_sessions.py#L126) |
| 12 | On-device ML prediction | Category prediction in the browser with TensorFlow.js: [suggestCategory](../frontend/src/categorySuggestion.js#L126), [loadModel](../frontend/src/categorySuggestion.js#L81); keyword fallback: [suggestCategoryByKeywords](../frontend/src/categorySuggestion.js#L64). This uses browser-side TensorFlow.js, not TensorFlow Lite. |
| 13 | Image/file upload and cloud storage | Frontend: [uploadListingMediaFile](../frontend/src/WorkspaceApp.jsx#L889), [uploadMedia](../frontend/src/WorkspaceApp.jsx#L1287), [uploadProfileImage](../frontend/src/WorkspaceApp.jsx#L1339). Backend: [upload_image](../backend/main.py#L1025), [store_image_upload](../backend/main.py#L950), [upload_listing_media](../backend/main.py#L1322). Development uses local storage; the configured production path uses Cloudinary. |
| 14 | Datepicker | Listing availability date: [WorkspaceApp.jsx](../frontend/src/WorkspaceApp.jsx#L1597); meetup-date save: [saveMeetupDate](../frontend/src/WorkspaceApp.jsx#L1230), backend [update_order_meetup_date](../backend/main.py#L2268) |
| 15 | Animation with GSAP or Framer Motion | Framer Motion import/use: [WorkspaceApp.jsx](../frontend/src/WorkspaceApp.jsx#L2); product-card animation: [WorkspaceApp.jsx](../frontend/src/WorkspaceApp.jsx#L1486) |
| 16 | SASS or Tailwind CSS | Tailwind import: [index.css](../frontend/src/index.css#L1); Vite Tailwind plugin: [vite.config.js](../frontend/vite.config.js#L1). The project also uses regular CSS; it does not use SASS. |
| 17 | Git and modern workflow/build tools | Vite/npm scripts: [frontend/package.json](../frontend/package.json); GitHub Actions workflow: [ci.yml](../.github/workflows/ci.yml) |
| 18 | GraphQL | GraphQL types/query: [ItemType](../backend/graph_schema.py#L6), [Query](../backend/graph_schema.py#L14), [resolve_item](../backend/graph_schema.py#L19); HTTP handler: [graphql_route](../backend/main.py#L2698) |
| 19 | RESTful API | FastAPI app: [main.py](../backend/main.py#L49); product REST endpoint: [list_products](../backend/main.py#L1540); frontend API client: [api](../frontend/src/api.js#L104) |
| 20 | Crystal Reports / market report | Admins can generate and preview the market PDF from Account & verification using [generateMarketReport](../frontend/src/WorkspaceApp.jsx#L1370) and the admin-only [market_report_download](../backend/main.py#L2682) endpoint. The PDF is generated with ReportLab. Crystal data export is available through [crystal_report_data_download](../backend/main.py#L2688) and [generate_crystal_report_data](../backend/generate_report.py#L46); the project does not include an SAP Crystal Reports `.rpt` file or runtime. |
| 21 | Modern frontend framework | Main React app component: [WorkspaceApp](../frontend/src/WorkspaceApp.jsx#L292); React entry point: [main.jsx](../frontend/src/main.jsx) |
| 22 | Containerization or CI pipeline | [Dockerfile](../Dockerfile); GitHub Actions backend/frontend checks: [ci.yml](../.github/workflows/ci.yml) |
| 23 | Generative AI feature | Frontend chat submit: [submitAssistantQuestion](../frontend/src/WorkspaceApp.jsx#L1270); backend API: [assistant_chat](../backend/main.py#L914); provider integration and explicit failure handling: [LLMAssistant](../backend/llm_assistant.py#L6). Missing credentials or provider errors produce an unavailable response, not canned FAQ replies. |
| 24 | TBD task-specific feature | The feature details have not been announced, so no implementation or function can be mapped yet. |

## Important limitations

- Ratings currently apply to marketplace items/reviews; there is no aggregate rating for the whole app/site.
- On-device category prediction uses TensorFlow.js, not TensorFlow Lite.
- Crystal Reports support is limited to XML data export; the project does not include an SAP Crystal Reports `.rpt` artifact or runtime.
- The TBD feature cannot be mapped until its requirements are announced.
