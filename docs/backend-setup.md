# Setting up the Setu backend

The backend saves accounts and profiles on a server, so a family, teacher or funder can log in on any phone and find their profile. It also gives the Setu team admin screens to look people up and approve teachers and funders.

It has three parts, and each needs an account in your name:

| Part | What it does | Where |
| --- | --- | --- |
| Backend (Django + PostgreSQL) | Stores accounts and profiles; admin screens | Render, Singapore region |
| Phone login | Sends the OTP by SMS and confirms the number | Firebase (Google) |
| Website | The app people use | GitHub Pages (already live) |

Until the backend address is put into `config.js`, the website keeps working on its own, with accounts saved only in each browser.

## 1. Put the backend on Render (about 15 minutes)

1. Go to [render.com](https://render.com) and sign up with your GitHub account (Apurv706).
2. Click **New +** → **Blueprint**, and choose the **Apurv706/Setu** repository. Render reads `render.yaml` and plans a database (`setu-db`) and a web service (`setu-api`).
3. Render asks for some values:
   - **DJANGO_SUPERUSER_USERNAME** and **DJANGO_SUPERUSER_PASSWORD**: your own admin login. Use a long password and keep it safe.
   - **FIREBASE_…**: leave these empty for now, or enter anything. You'll fill them in at step 3.
4. Click **Apply**. The first build takes a few minutes.
5. When it says **Live**, copy the service address, something like `https://setu-api.onrender.com`. Open `https://setu-api.onrender.com/api/health` in a browser; it should show `{"ok": true}`.

**To try it before Firebase is ready:** in Render, open **setu-api** → **Environment**, set `SETU_TEST_LOGIN` to `1` and save. Anyone can then log in to any number with any 6-digit code and no SMS is sent. Set it back to `0` before real families use it.

## 2. Connect the website

In GitHub, open `config.js`, click the pencil, and put in the Render address:

```js
window.SETU_CONFIG = { api: "https://setu-api.onrender.com" };
```

Commit the change. GitHub Pages updates in about a minute. (Or send Claude the address and it will make this change.)

The claude.ai copy of the prototype can't reach outside servers, so it always stays in browser-only mode. Use the GitHub Pages link for the real thing.

## 3. Set up phone login with Firebase (about 20 minutes)

1. Go to [console.firebase.google.com](https://console.firebase.google.com) → **Add project** → name it `setu`. You can turn Google Analytics off.
2. Upgrade the project to the **Blaze** (pay-as-you-go) plan. Phone login does not work on the free Spark plan. Set a budget alert while you're there.
3. **Build → Authentication → Get started → Sign-in method → Phone → Enable.**
   Under **Phone numbers for testing**, you can add made-up numbers with fixed codes (for example `+91 99999 00001` with code `123456`) to test without sending real SMS.
4. **Authentication → Settings → Authorized domains → Add domain:** `apurv706.github.io`.
5. Click the gear → **Project settings → General → Your apps →** the web icon (`</>`). Register an app called `Setu web`, then copy four values from the config it shows: `apiKey`, `authDomain`, `projectId`, `appId`.
6. In Render, open **setu-api → Environment** and fill in `FIREBASE_API_KEY`, `FIREBASE_AUTH_DOMAIN`, `FIREBASE_PROJECT_ID` and `FIREBASE_APP_ID`. Set `SETU_TEST_LOGIN` back to `0`. Save; Render redeploys.
7. Open the website and log in with a real mobile number. An SMS with a 6-digit code should arrive.

These Firebase values are public by design: they go to every browser. The server only uses the project id to check that a login really came from your Firebase project.

## 4. Admin logins for the Setu team

1. Open `https://setu-api.onrender.com/admin/` and log in with the admin username and password from step 1.
2. **Users → Add user**: enter a username and password for your dad or aunt and save.
3. On the next screen, tick **Staff status**, add them to the **Operations** group and save.

People in the Operations group can:

- search for a family by mobile number, child's name, parent's name or school;
- see student profiles, including when the parent gave consent;
- approve teachers, funders, reviewers and team members: **Staff profiles** → filter by **Waiting for approval** → tick them → **Action: Approve selected profiles** → **Go**.

They can't delete anything or create other admin users. The admin screens follow the browser's language and are available in Hindi.

## Costs and limits to know

- **Render free web service:** sleeps after 15 minutes with no visitors. The next login then takes up to a minute; the app tells people to wait.
- **Render free database:** expires 30 days after it's created. It's deleted 14 days after that unless you upgrade it. Upgrade to a paid database plan before real families use Setu.
- **Firebase phone login:** needs the Blaze plan. A few SMS a day are free; after that each SMS to India is charged (a few rupees each; see Google's current Identity Platform SMS rates).
- **Region:** Render's nearest region is Singapore, so data is stored outside India. `PRODUCT.md` planned India hosting; decide this before real student data goes in.

## What the server stores, and what is still a demo

Saved on the server now:
- accounts (one per mobile number) and logins;
- student profiles, with parent consent time;
- teacher, funder, reviewer and Setu team profiles, with their approval;
- half-finished profiles.

Still demo data in the browser (next milestone):
- scholarships, applications, school checks, marks, interviews, awards, payments and messages;
- profiles a teacher fills in for a family through "Help a student apply".

## For developers

```sh
cd backend
pip install -r requirements.txt
DEBUG=1 SETU_TEST_LOGIN=1 CORS_ALLOWED_ORIGINS=http://localhost:8765 python manage.py migrate
DEBUG=1 SETU_TEST_LOGIN=1 CORS_ALLOWED_ORIGINS=http://localhost:8765 python manage.py runserver
DEBUG=1 python manage.py test accounts
```

Serve the site with `config.js` pointing at `http://localhost:8000`.

API (all under `/api/`; logged-in calls send `Authorization: Bearer <token>`):

| Method and path | What it does |
| --- | --- |
| `GET health` | Server is up |
| `GET config` | Firebase web settings and whether test login is on |
| `POST auth/firebase` `{id_token}` | Log in with a Firebase phone sign-in; returns a token and the account |
| `POST auth/test` `{phone, code}` | Test login (only when `SETU_TEST_LOGIN=1`) |
| `POST auth/logout` | End this login |
| `GET me` | The account: students, staff profiles, drafts |
| `PUT me` `{students?, profiles?, drafts?}` | Save; a missing student is deleted; a profile set to `null` is deleted; approval can't be set by the app |
| `DELETE me` `{confirm: "DELETE"}` | Delete the account and everything on it |
