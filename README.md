# Setu (सेतु)

A non-profit scholarship platform for Class 9 to 12 students in India. Funders publish scholarships, the student's own school checks every application against its register, reviewers give marks, the funder awards and pays, and the family confirms the money arrived.

"Setu" is a working name. Pilot: Bihar and Maharashtra, first scholarship by April 2027.

## What's here

| Path | What it is |
| --- | --- |
| `index.html` | Clickable prototype (version 10). One self-contained file, no build step. |
| `docs/PRODUCT.md` | Users, purpose, constraints and principles. |
| `docs/decisions.md` | Product decisions made so far. |
| `docs/Setu-product-data-flow.pdf` | How data moves between students, schools, reviewers, funders and KindCircle. |
| `config.js` | Where the backend runs. Empty = the prototype works on its own in the browser. |
| `backend/` | Django + PostgreSQL backend: phone-number accounts, saved profiles, admin screens for the Setu team. |
| `render.yaml` | One-click Render setup for the backend and its database. |
| `docs/backend-setup.md` | Step-by-step: Render, Firebase phone login, admin logins, costs and limits. |

## Try the prototype

Open `index.html` in any browser, or turn on GitHub Pages for this repo (Settings → Pages → deploy from the `main` branch) to get a link you can send.

- Works in English, Hindi and Marathi, with larger text and Read aloud.
- Journeys: students and parents, teachers, funders, reviewers and the Setu team.
- All names, schools and scholarships are fictional sample data. Any 6-digit OTP works.
- Log in with any 10-digit mobile number starting 6 to 9. Your profiles are saved to that number; log out and back in to get them again. In this prototype, accounts live only in the browser you used.
- Back, Home, Account and Forward buttons sit at the bottom of every screen.
- Data is kept only in the browser. "Reset demo" at the bottom of any page starts over.
- Bank checks, SMS and DigiLocker are simulated.

## Backend

The backend in `backend/` saves accounts and profiles on a server, so people can log in with the same mobile number on any phone. Phone login uses Firebase (OTP by SMS). The Setu team approves teachers and funders in the admin screens at `/admin/`.

To put it online, follow `docs/backend-setup.md`. Until `config.js` has the backend's address, the website keeps working on its own.

Next milestone: move scholarships, applications, school checks, marks and payments onto the server.
