# Christmas Wish Maker

## Run on your computer (localhost)
Needs Python 3.9+ from python.org (Windows: tick "Add Python to PATH"). Unzip first.

**Windows:** double-click `start_windows.bat`.

**Mac / Linux:**

    python3 -m venv .venv
    .venv/bin/pip install -r requirements.txt
    .venv/bin/python app.py

Open http://localhost:3005. Keep the window open; Ctrl+C stops it.

## Share it today, free (your computer stays on)
1. Start the app as above.
2. In a second window install Cloudflare's tunnel tool.
   Windows: `winget install --id Cloudflare.cloudflared` (then open a new window). Mac: `brew install cloudflared`.
3. Run `cloudflared tunnel --url http://localhost:3005`
4. Send friends the `https://....trycloudflare.com` address it prints.

The address changes each time and stops when you close the window. It is meant for testing, not permanent hosting.

## Host it on Vercel
Upload everything, including the `api`, `assets` and `fonts` folders, to your GitHub repository.
Vercel redeploys automatically. In the project settings keep Framework Preset "Other" and
Root Directory as the repository root. `api/video.py` makes the video; the other files are served as they are.

Before sharing publicly, check you are allowed to use the pictures in `assets/`.
