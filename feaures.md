# Campus X Mart feature status

## Implemented

- User registration and cookie/JWT authentication
- Real-time username availability checking
- Email and phone verification
- Create, edit, and delete marketplace listings
- Image/file uploads (local development storage; Cloudinary path for production)
- Like/dislike reactions with updated counts
- Comments and private buyer/seller messaging
- 1–5 star ratings and reviews
- Search, filtering, sorting, and pagination
- Google Maps links and embedded map views for locations
- Order and buying/selling management
- Notifications over REST and WebSocket
- Native browser date inputs for listings and meetup dates
- AI assistant with local Ollama and a rule-based fallback
- Embedded YouTube video content
- Responsive animated React interface
- Admin moderation and reporting
- Capacitor Android wrapper for local-network use

## Absent or incomplete

- TensorFlow Lite on-device item/category prediction is absent. Category suggestions
  currently use a deterministic keyword classifier.
- Production deployment is absent. The local Android/browser setup still depends on
  PostgreSQL and FastAPI running on the Mac.
- Frontend end-to-end tests for login, browsing, and listing creation are absent.
- Cloud storage, HTTPS, hosted PostgreSQL, and production email/SMS configuration
  still require operator setup.