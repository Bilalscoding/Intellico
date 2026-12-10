# Backend quick start

Start MongoDB on `127.0.0.1:27017` or provide a private connection URI. From the repository root, use the commands for your shell.

## PowerShell

```powershell
Copy-Item .env.example .env
Set-Location backend
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python -m app.main
```

## macOS or Linux

```sh
cp .env.example .env
cd backend
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m app.main
```

Set configuration in `.env` before launching. Wait for the Flask listening message, then request `http://127.0.0.1:2750/health`. The first launch downloads both public models when they are absent from the local cache. [Backend setup](BACKEND_SETUP_GUIDE.md) · [Observed results](TESTING.md)
