# 📚 Library Social Network — Backend API

Django REST Framework backend for library management with **Instagram-style social feed**.

## 🆕 Social Features

| Feature | Description |
|---------|-------------|
| **Feed Review** | Post book reviews with photo/video (Instagram-style) |
| **Like & Comment** | Like reviews, comment, and reply to comments |
| **Follow System** | Follow other users to see their reviews in your feed |
| **Notifications** | Get notified when someone likes/comments/follows |
| **Explore** | Discover reviews from all users |
| **User Profiles** | View profiles with follower/following counts |

## 📦 Project Structure

```
library_social/
├── backend/          → Django config (settings, urls, wsgi)
├── accounts/         → User model (Admin / Petugas / Anggota)
├── books/            → Book, Category, FavoriteBook models
├── transactions/     → Transaction, Fine models
├── social/          → 🆕 BookReview, Like, Comment, Follow, Notification
├── reports/          → Report logic
└── api/
    ├── permissions.py
    ├── accounts/              → Auth, user management
    ├── books/                 → Books, categories, favorites
    ├── transactions/          → Borrow, return, fines
    ├── social/               → 🆕 Feed, likes, comments, follow
    └── reports/               → Stats and reports
```

## 🚀 Quick Setup

```bash
bash setup.sh
# or manually:
pip install -r requirements.txt
cp .env.example .env
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

**Access:**
- Admin: `http://127.0.0.1:8000/admin/`
- Swagger: `http://127.0.0.1:8000/api/docs/`
- ReDoc: `http://127.0.0.1:8000/api/redoc/`

## 📱 Social API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/social/feed/` | My feed (from followed users) |
| GET | `/api/social/explore/` | Explore all reviews |
| GET/POST | `/api/social/reviews/` | List/create reviews |
| GET/PUT/DELETE | `/api/social/reviews/{id}/` | Review detail |
| GET | `/api/social/users/{id}/reviews/` | User's reviews |
| POST/DELETE | `/api/social/reviews/{id}/like/` | Like/unlike |
| GET/POST | `/api/social/reviews/{id}/comments/` | Comments |
| POST/DELETE | `/api/social/users/{id}/follow/` | Follow/unfollow |
| GET | `/api/social/users/{id}/followers/` | Followers list |
| GET | `/api/social/users/{id}/following/` | Following list |
| GET | `/api/social/users/{id}/profile/` | User profile |
| GET | `/api/social/notifications/` | My notifications |
| POST | `/api/social/notifications/mark-read/` | Mark all read |

## 📸 Post Review with Media

```json
POST /api/social/reviews/
Content-Type: multipart/form-data

{
  "book": 1,
  "caption": "Amazing book! Highly recommended 📚✨",
  "rating": 5,
  "image": <file>,     // Optional: photo
  "video": <file>      // Optional: video (max 50MB)
}
```

## ❤️ Like a Review

```
POST /api/social/reviews/123/like/    → Like
DELETE /api/social/reviews/123/like/   → Unlike
```

## 💬 Comment on Review

```json
POST /api/social/reviews/123/comments/
{
  "comment": "Great review! I loved this book too!"
}
```

## 👥 Follow User

```
POST /api/social/users/5/follow/    → Follow
DELETE /api/social/users/5/follow/  → Unfollow
```

## 🔔 Notifications

Automatic notifications for:
- Someone likes your review
- Someone comments on your review
- Someone replies to your comment
- Someone follows you

```
GET /api/social/notifications/
POST /api/social/notifications/mark-read/
```

## 🎯 Key Features

| Feature | Details |
|---------|---------|
| **Barcode** | Scan barcode OR manual entry for borrow/return |
| **Pinjam/Kembali** | Via barcode with auto-fine calculation |
| **Favorit** | Bookmark favorite books |
| **Feed Review** | Post reviews with photo/video |
| **Like & Comment** | Full social interaction |
| **Follow** | Follow users to see their reviews |
| **Notifications** | Real-time social notifications |
| **Auto Counts** | Likes/comments counts updated via signals |
| **DB Fleksibel** | SQLite or PostgreSQL |
| **JWT** | Secure authentication |

## 📊 Database Schema (Social Tables)

**social_bookreview**
- user, book, caption, rating
- image, video, video_thumbnail
- likes_count, comments_count

**social_reviewlike**
- user, review

**social_reviewcomment**
- user, review, comment, parent (for replies)

**social_userfollow**
- follower, following

**social_notification**
- recipient, sender, type, review, comment, is_read

## 🔐 Permissions

| Action | Admin | Petugas | Anggota |
|--------|-------|---------|---------|
| Post reviews | ✅ | ✅ | ✅ (if borrowed) |
| Like reviews | ✅ | ✅ | ✅ |
| Comment | ✅ | ✅ | ✅ |
| Follow users | ✅ | ✅ | ✅ |
| Delete others' reviews | ✅ | ❌ | ❌ |
| Borrow/return books | ✅ | ✅ | ❌ |

## 📝 Notes

- Reviews require borrowing history (Members only)
- Image max 5MB, Video max 50MB
- Video thumbnails auto-generated (if moviepy installed)
- Counts updated via Django signals
- Notifications created automatically

## 🔄 Migration from Previous Backend

All existing features preserved:
- ✅ User management (Admin/Petugas/Anggota)
- ✅ Books, categories, barcodes
- ✅ Borrow/return transactions
- ✅ Fine calculation
- ✅ Reports
- 🆕 + Social feed features

Enjoy your Library Social Network! 📚❤️
