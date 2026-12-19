# MineGuard AI

Educational open-pit mine rockfall risk prototype using synthetic data.

## Project structure

```text
dataset/       Synthetic monitoring CSV
notebooks/     Model training notebook
models/        Trained .pkl model files
results/       Metadata and evaluation plots
backend/       Flask API, SQLite integration, and tests
frontend/      React dashboard source
render.yaml    Render Blueprint deployment configuration
```

## Local setup

Requirements: Python 3.11 and Node.js 18+.

```powershell
cd "D:\v\protocol - hackathon\_unchecked_MineGuard-AI\MineGuard-AI"
py -3.11 -m venv --system-site-packages .venv311
.venv311\Scripts\python.exe -m pip install -r backend\requirements.txt

cd frontend
npm.cmd install
```

## Run locally

Terminal 1:

```powershell
cd "D:\v\protocol - hackathon\_unchecked_MineGuard-AI\MineGuard-AI\backend"
..\.venv311\Scripts\python.exe app.py
```

`python app.py` automatically runs `npm install` and `npm run build` when
`frontend/dist` is missing. You only need the separate frontend terminal when
you want Vite hot-reload.

Terminal 2:

```powershell
cd "D:\v\protocol - hackathon\_unchecked_MineGuard-AI\MineGuard-AI\frontend"
npm.cmd run dev -- --host 127.0.0.1
```

Open `http://127.0.0.1:5173`.

## Render deployment

Push the project to GitHub, create a Render Blueprint, and select this repository. Render uses `render.yaml` to install dependencies, build the frontend, and start Flask with Gunicorn.

The free Render filesystem is temporary, so SQLite data may reset during restarts or redeployments.

## Safety notice

This project uses synthetic data and is not validated for real mine-safety decisions.
