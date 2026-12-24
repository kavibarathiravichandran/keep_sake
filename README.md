# Keepsake — Visual Scrapbook Social Network (CodeAlpha Task 2)

A tactile **digital scrapbook & mood-board social media platform** built with **HTML, CSS, JavaScript**, **Django**, and **SQLite**.

## Features
- **Styled Keepsake Cards:** Create posts in 4 physical card formats (`Polaroid Frame`, `Sticky Note`, `Gallery Editorial`, `Vintage Stub`) with 6 paper tints, `#mood` tags (`#daily`, `#travel`, `#coding`, `#coffee`, `#music`, `#art`, `#books`), optional photos, and a live card preview.
- **Studio Profiles:** Personal exhibition pages (`/studio/<username>/`) with a **Pinned Studio Highlight**, studio title, bio, favorite mood, Followers / In Circle modal, and Scrapbook / Appreciated tabs.
- **Notes (Comments), Likes & Circle Follows:** Instant heart reactions, inline gallery notes, follow/unfollow creators, **My Circle** feed, mood/style filters, and **Grid / Stream** wall toggle.

## Setup & Run

```powershell
# Create & activate a virtual environment
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# Install dependencies
pip install -r requirements.txt

# Apply migrations & seed demo data
python manage.py migrate
python manage.py seed_keepsake

# Start the server
python manage.py runserver
```

Open **http://127.0.0.1:8000/** (or `8001` if specified).
Demo login: `claire` / `demo12345` (or click **Join Studio** to register a new account).
