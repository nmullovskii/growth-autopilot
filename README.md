# Growth Autopilot MLP

This repo now contains a first-pass minimum lovable product based on the markdown specs in [`instructions/`](./instructions).

## What it is

A polished static prototype that demonstrates:

- Startup onboarding and playbook launch flow
- Author onboarding and agent publishing flow
- Playbook orchestration and budget allocation view
- Security, compliance, monitoring, and HITL trust layer

## Run it

Open [`index.html`](./index.html) directly in a browser, or serve the folder locally:

```bash
python3 -m http.server 8000
```

Then visit `http://localhost:8000`.

## Files

- [`index.html`](./index.html): app shell and views
- [`styles.css`](./styles.css): visual system and responsive layout
- [`app.js`](./app.js): mock state, step flows, orchestration, and trust dashboards
