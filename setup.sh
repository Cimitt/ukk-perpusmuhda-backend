#!/bin/bash
# ─────────────────────────────────────────────
# Library Social Network — Quick Setup
# ─────────────────────────────────────────────

set -e

echo "📚❤️ Library Social Network Setup"
echo "=================================="

# 1. Create virtual environment
echo "→ Creating virtual environment..."
python3 -m venv venv
source venv/bin/activate

# 2. Install dependencies
echo "→ Installing dependencies..."
pip install --upgrade pip -q
pip install -r requirements.txt -q

# 3. Setup .env
if [ ! -f .env ]; then
    cp .env.example .env
    # Generate a random secret key
    SECRET=$(python3 -c "import secrets; print(secrets.token_urlsafe(50))")
    sed -i "s/your-very-secret-key-change-in-production-please/$SECRET/" .env
    echo "✅ .env created (edit DATABASE_URL to use PostgreSQL)"
else
    echo "✅ .env already exists"
fi

# 4. Migrate
echo "→ Running migrations..."
python manage.py migrate

# 5. Create superuser (optional)
echo ""
echo "→ Create admin superuser? (y/n)"
read -r CREATE_SUPER
if [ "$CREATE_SUPER" = "y" ]; then
    python manage.py createsuperuser
fi

echo ""
echo "✅ Setup complete!"
echo ""
echo "🚀 Start server:  python manage.py runserver"
echo "📋 Admin panel:   http://127.0.0.1:8000/admin/"
echo "📖 API Docs:      http://127.0.0.1:8000/api/docs/"
echo "📱 Social Feed:   http://127.0.0.1:8000/api/social/feed/"
