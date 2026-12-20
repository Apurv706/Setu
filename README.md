# Setu (सेतु)

A non-profit scholarship platform for Class 9 to 12 students in India. Funders publish scholarships, the student's own school checks every application against its register, reviewers give marks, the funder awards and pays, and the family confirms the money arrived.

"Setu" is a working name. Pilot: Bihar and Maharashtra, first scholarship by April 2027.

## What's here

| Path | What it is |
| --- | --- |
| `index.html` | Clickable prototype (version 9). One self-contained file, no build step. |
| `docs/PRODUCT.md` | Users, purpose, constraints and principles. |
| `docs/decisions.md` | Product decisions made so far. |
| `docs/Setu-product-data-flow.pdf` | How data moves between students, schools, reviewers, funders and KindCircle. |

## Try the prototype

Open `index.html` in any browser, or turn on GitHub Pages for this repo (Settings → Pages → deploy from the `main` branch) to get a link you can send.

- Works in English, Hindi and Marathi, with larger text and Read aloud.
- Journeys: students and parents, teachers, funders, reviewers and the Setu team.
- All names, schools and scholarships are fictional sample data. Any 6-digit OTP works.
- Data is kept only in the browser. "Reset demo" at the bottom of any page starts over.
- Bank checks, SMS and DigiLocker are simulated.

## Next

The production app is planned on Django and PostgreSQL, hosted in an India region (see `docs/PRODUCT.md`).
