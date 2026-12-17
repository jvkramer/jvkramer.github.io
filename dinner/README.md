# Dinner plan

A family dinner planner. It suggests a week of dinners, avoids repeats, matches quick and relaxed nights, and makes the shopping list. The page is hosted on GitHub Pages, and the data is saved in a free Firebase database that only your family's Google accounts can use.

Setup takes about 15 minutes. Firebase changes its menus now and then, so a button may have a slightly different name than below.

## 1. Create a Firebase project

1. Go to https://console.firebase.google.com and sign in with your Google account.
2. Click **Create a project** (or **Add project**). Name it, for example `dinner-plan`.
3. You can turn off Google Analytics. It isn't needed.
4. Stay on the free **Spark** plan. Don't add billing.

## 2. Register the web app and fill in config.js

1. On the project's start page, click the web icon **`</>`** ("Add app" → Web).
2. Give it a nickname such as `dinner`. Leave "Firebase Hosting" unticked.
3. Firebase shows a `firebaseConfig = { ... }` block. Copy the values into `config.js` in this folder, replacing each `PASTE_...`.

These values are not secret. Anyone can see them in the page, and the security rules in step 4 are what keep the data private.

## 3. Turn on Google sign-in

1. In the left menu, open **Build → Authentication** and click **Get started**.
2. Under **Sign-in method**, choose **Google**, switch it on, pick your support email, and save.
3. Open the **Settings** tab → **Authorized domains** → **Add domain**, and add `YOUR-GITHUB-NAME.github.io`.

## 4. Create the database and lock it to your family

1. In the left menu, open **Build → Firestore Database** and click **Create database**.
2. Pick a location in Europe, such as `eur3` or `europe-west`, and start in **production mode**.
3. Open the **Rules** tab and replace everything there with the contents of `firestore.rules`.
4. In the list, replace `you@gmail.com` and `partner@gmail.com` with the Google addresses of everyone who should use the planner, in lower case. To add more people, add more lines.
5. Click **Publish**.

To let someone new in later, add their address here and click Publish again.

## 5. Put it on GitHub Pages

1. On GitHub, create a new repository, for example `dinner`. It can be public: the page holds no family data.
2. Click **Add file → Upload files** and upload all the files from this folder: `index.html`, `config.js`, `meals.js`, `manifest.webmanifest`, `icon-192.png`, `icon-512.png`, plus `README.md` and `firestore.rules` for reference. Commit.
3. Go to **Settings → Pages**. Under "Build and deployment", choose **Deploy from a branch**, then branch `main` and folder `/ (root)`, and save.
4. After a minute or two the page is live at `https://YOUR-GITHUB-NAME.github.io/dinner/`.

## 6. First use

1. Open the page and tap **Sign in with Google**.
2. The meals from `meals.js` are added by themselves the first time someone signs in.
3. Under **Usual week** at the bottom of the Week tab, set your sports days to **Quick**.
4. In **History**, add what you've eaten in the last week or two.
5. On a phone, use the browser's **Share → Add to Home Screen** (iPhone) or **⋮ → Add to Home screen** (Android) to get an app icon.

## Changing the meal list

`meals.js` is the meal library. To add a meal or its ingredients, edit that file and raise `LIBRARY_VERSION` by one. The next time someone opens the planner, new meals are added and changed names, times, tags and ingredients are copied into Firebase. Learned gaps, history and plans are kept. Meals can still be added and edited in the Meals tab too, but a change to the same meal in `meals.js` wins.

## If something doesn't work

- **"isn't on the family list"**: the address you signed in with isn't in the rules from step 4, or the rules weren't published.
- **The sign-in window closes straight away or shows an "unauthorized domain" error**: the `github.io` address is missing from Authorized domains (step 3).
- **"Paste your Firebase settings"**: `config.js` still has the `PASTE_...` placeholders.
- **The page is blank or doesn't change after an upload**: wait a couple of minutes, then reload. GitHub Pages takes a moment to update.
