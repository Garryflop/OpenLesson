# ADR-3. A React single-page app with typed dictionaries in three languages

| Field | Value |
|---|---|
| Status | Accepted |
| Date | 22 December 2026 |
| Owner (defends it at the design review) | Amina Sergazina |
| Reviewed by | Dana Shokobalinova, Nurdaulet Saparbekov |
| Components | Web app container `frontend/` (D1, D2), REST routers (D3) |

## Context

* **NFR-1.** Teachers and methodologists complete the five key tasks without help: a task success rate of at least 90% and a mean SUS score of at least 70. RQ1 also measures the task times.
* **NFR-5.** Every screen and every message is available in Kazakh, Russian and English. The check finds 0 keys that exist in one language and are missing in another.
* **FR-17.** The interface language follows the user's profile and can be switched at any time.
* **FR-21.** The lesson page shows the room on an interactive campus map (building, floor, room).
* **FR-19, FR-20.** Analytics with charts and filters by school.
* **FR-11.** Observers check in by scanning a QR code with a phone, so the pages must work at a width of 360 px.
* **NFR-6.** The schedule and the lesson page respond within 2 s at the 95th percentile with 50 users.
* **Team.** Amina builds the interface. The project already has 72 TypeScript files in `frontend/src`.

## Options

| | Option A. React SPA over the REST API | Option B. Server-rendered pages with FastAPI, Jinja2 and htmx |
|---|---|---|
| What it is | React 19, TypeScript, Vite, Tailwind CSS, TanStack Query. The browser loads the app once and calls the `/api` routers. Texts live in `frontend/src/i18n/kk`, `ru`, `en`. | Each page is HTML made on the server from Jinja2 templates. htmx swaps parts of a page. Jinja2 already makes the email templates in `services.notify`. |
| Campus map (FR-21) | `frontend/src/map/CampusMap.tsx`, an interactive SVG with floors and highlights | Needs the same JavaScript component as an island inside a server page |
| Language switch (FR-17, NFR-5) | Instant, no reload. `en` and `kk` files import the type of the `ru` file, so a missing key is a TypeScript compile error. | Each request renders in the user's language. The parity of template texts needs a separate check. |
| Interaction (NFR-1) | Filters, forms and the 8-criterion review form update without a full page reload. The session state stays in the client. | Good for simple pages. Rich forms need htmx partials and server-side validation messages per field. |
| First load (NFR-6) | Larger: JavaScript must load first | Smaller: the server sends HTML |
| One source of rules | The REST API holds all rules and role checks (`deps`). The same API serves the tests and the PoC. | Rules stay on the server, but pages and API endpoints are two ways into the same logic |

## Decision

Option A. The web app is a React single-page app that uses only the REST API. All interface texts live in typed dictionaries per language.

## Justification

* **FR-21.** The campus map needs client-side code in any option. With Option A it is one more component, with Option B it is a second technology on the page.
* **NFR-5 and FR-17.** The dictionaries are TypeScript objects with the shape of the Russian source, so a missing key does not compile. The parity check (TC-42) then only has to compare the files. A language switch changes the dictionary without a reload.
* **NFR-1.** The key tasks (find a lesson, upload materials, confirm attendance, submit a review, read the results) stay on one page with immediate feedback. This shortens task times, which RQ1 measures.
* **One contract.** The REST API is the only way to the data, so the role checks in `deps` protect the browser, the tests and the PoC in the same way (NFR-2).
* **Team.** Amina already works in this stack, and the existing pages are in React. A rewrite in templates would cost Sprint 1 without a new feature.

## Consequences, costs and limitations

* **Bundle size.** The build of 15 October 2026 has a main chunk of 459 KB and two lazy chunks: the campus map (622 KB) and the analytics page with charts (384 KB), all before gzip. A phone on a slow network loads the first page more slowly than server-made HTML. The map and analytics already load only when opened. NFR-6 is checked by the load test TC-43.
* **Two sets of texts.** Interface texts are in `frontend/src/i18n`. Emails and API messages are in `backend/app/i18n.py`. Both must be complete in three languages (NFR-5, R-7).
* **JavaScript is required.** A browser without JavaScript sees nothing. This is acceptable for staff on university PCs and phones.
* **More moving parts.** Two builds (Vite and Python), session cookies across the SPA and the API, and handling of an expired session (HTTP 401) in the client. Simple admin lists take more code than a Jinja2 template would.

## Links

Requirements NFR-1, NFR-2, NFR-5, NFR-6, FR-11, FR-17, FR-19, FR-20, FR-21. Tests TC-21, TC-22, TC-42 to TC-45. Risks R-7, R-9. Diagrams D1, D2.
