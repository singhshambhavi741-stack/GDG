# GDG on Campus GHRCEM — refreshed frontend

## Run locally
1. Extract this ZIP.
2. Open the extracted `GDG_on_Campus_GHRCEM` folder in VS Code.
3. Open Terminal in that folder.
4. Run: `python -m http.server 8000`
5. Visit: http://localhost:8000

The root `index.html` redirects directly to the Home page. Do not start the server from the parent folder.

## Pages
- Home: `home_gdg_on_campus_ghrcem/index.html`
- About: `about_gdg_on_campus_ghrcem/about.html`
- Events: `events_gdg_on_campus_ghrcem/events.html`
- Team: `team_gdg_on_campus_ghrcem/team.html`
- Registration: `registration_gdg_on_campus_ghrcem/register.html`

## Notes
- Shared styling is in `assets.css`; shared interactions are in `app.js`.
- No stock/event/team photos are used.
- Navigation, mobile menu, learning-track selector, event category filters, reveal animations, and client-side form validation are implemented.
- Registration currently runs as a frontend preview only. It does not transmit or save personal data. Connect a secure backend/form service before collecting real applications.
- Event and team details remain placeholders because the supplied project did not contain confirmed event listings or team roster details.
