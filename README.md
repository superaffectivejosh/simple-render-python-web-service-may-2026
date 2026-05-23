# Render Starter Python

A small public Python web service built for Render Web Services. It is intentionally simple: one Flask app, one health endpoint, no database, no background workers, and no runtime files that need regular cleanup.

The goal is to provide a low-maintenance project that can live on a public GitHub repo and run on Render's Starter web service plan.

## What It Does

- Serves a public homepage at `/`
- Exposes JSON service status at `/healthz`
- Tracks lightweight in-memory request counts
- Runs with Gunicorn in production
- Includes `render.yaml` so Render can detect the service settings

## Project Structure

```text
.
├── app.py            # Flask app and routes
├── requirements.txt # Python dependencies
├── render.yaml      # Render Blueprint configuration
├── .gitignore       # Local files excluded from Git
└── README.md        # Project documentation
```

## Run Locally

Create a virtual environment and install dependencies:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Start the app:

```bash
python app.py
```

Open:

```text
http://localhost:8000
```

Check the health endpoint:

```text
http://localhost:8000/healthz
```

## Deploy to Render

1. Push this project to a public GitHub repository.
2. In Render, create a new **Web Service** from that repository.
3. Render can use the included `render.yaml`, or you can configure it manually:
   - Runtime: Python
   - Build command: `pip install -r requirements.txt`
   - Start command: `gunicorn app:app --bind 0.0.0.0:$PORT --workers 2 --threads 4 --timeout 60`
   - Health check path: `/healthz`
4. Deploy the service.

## Why This Is Low Maintenance

This app avoids the common moving parts that require supervision on a small service:

- No database connection to manage
- No file uploads or persistent disk usage
- No scheduled jobs
- No external API dependency
- Small dependency list
- Health check endpoint for platform monitoring

The app stores request counts in memory, so counts reset when the service restarts. That is expected and keeps the project simple.

## Environment Variables

| Name | Default | Purpose |
| --- | --- | --- |
| `APP_NAME` | `Render Starter Python` | Public app name shown on the homepage |
| `PORT` | `8000` locally | Port used by the local development server; Render provides this automatically |

## License

MIT
