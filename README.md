# JAN NAYVIKO

Live website: https://vivekkkumar4873.github.io/jan-suraksha/

A public safety information web app. It is **not a government app** and does not issue
warnings. In an emergency in India, call 112.

## Features
- Alerts from NDMA SACHET, with district search
- Community hazard reports with an admin review page
- Safety guides in English and Hindi
- Sahayak, a simple helper with fixed safety tips (not AI)

## Status
Prototype. The website is on GitHub Pages and the API is on Render.
Reports may be erased when the free server restarts.
Offline access, SMS, voice calls, Bhojpuri and Maithili are planned, not built.

## Built with
Next.js, FastAPI, SQLite

## Run locally (Windows PowerShell)
    cd api
    py -m pip install -r requirements.txt
    $env:ADMIN_KEY="a-long-private-key"
    py -m uvicorn main:app --reload

In a second window:

    cd web
    npm.cmd install
    npm.cmd run dev
