# Portfolio site — “Field notes” theme

Source for **https://mdibua.github.io/MdIbuA/**. (`README.md` in this repo is the GitHub profile README, not site docs.)

Plain HTML, CSS and JavaScript. No framework, no build step, no runtime dependencies, no trackers.

## Structure

```
index.html              All content (semantic HTML; complete without JavaScript)
404.html                GitHub Pages not-found page
assets/css/main.css     Design tokens (light + dark), layout, components, responsive and reduced-motion rules
assets/js/main.js       Progressive enhancement: light/dark switch, mobile nav, project filters,
                        search menu (Ctrl/⌘+K or /), scroll reveals, copy email
assets/fonts/           Self-hosted woff2: Fraunces (display), Geist, Geist Mono (SIL OFL)
assets/img/             Portrait (webp + jpg fallback), favicon, touch icon, social preview
robots.txt, sitemap.xml, site.webmanifest
.github/workflows/static.yml   Deploys the repo to GitHub Pages on every push to main
```

## Preview locally

Any static server works. From the repo root:

```bash
npx serve .            # or: python3 -m http.server 8080
```

Then open the printed URL. Opening `index.html` straight from disk also works, apart from the 404 page.

## Deploy

GitHub Pages is already wired up: `.github/workflows/static.yml` publishes the repo root on every push to `main`.
Under **Settings → Pages**, the source must be set to **GitHub Actions**.

Moving to a custom domain? Update the canonical URL, the `og:*` URLs and the JSON-LD block in `index.html`, plus `robots.txt` and `sitemap.xml`.

## Editing content

- **Theme:** warm paper, ink and a vermilion accent, with a dark mode that follows the system setting until the visitor picks one (saved in `localStorage`). All colours are tokens at the top of `main.css`; the dark values appear twice (explicit choice and system preference), so change both.
- **Highlights strip:** the four `.proof__item` links under the hero. Each must point at the section that backs the number.
- **Projects:** each featured case study is an `<article class="case">` in `#work`. Its `data-tags` (`ai fullstack cloud data`) drive the filters. Open-source contributions are `.oss__item` cards in `#oss`. The page shows only the projects on the CV; keep it that way rather than adding every repo.
- **Resume:** `assets/Mohamed-Ibrahim-Abdullah-Resume.pdf`, linked from the header, hero, contact band and search menu. It is the public (no phone number) build of the AI Engineer resume; its HTML source and build scripts are kept outside the repo. Replace the file (same name) to update it.
- **Search menu:** the `COMMANDS` array in `main.js`.
- **Hero portrait:** shown as an ASCII drawing (`assets/img/ibu-portrait-ascii.webp`, a transparent glyph mask that CSS fills with `--accent`, so it follows light/dark). Clicking it flips to the real photo and back (`initPortrait` in `main.js`). When motion is allowed, `asciiCanvas` redraws it on a canvas from `assets/img/ibu-portrait-ascii.json` (characters plus per-character opacity): the characters assemble on load, scatter away from the pointer and spring back. With reduced motion the static mask stays. Without JavaScript the photo shows. The mask's generator script is kept outside the repo.
- **Hover effects:** the "Hover layer" block in `main.css`. Mouse-only lifts use the `translate` property (not `transform`, which the scroll reveal owns). Cards listed in `initSpotlight` get a cursor-following glow via `--mx`/`--my`.
- **Cursor trail:** `initCursorField` in `main.js` draws faint ASCII characters around the mouse on a fixed canvas over the whole page (`.cursor-field`, blended so text stays readable). It is mouse-only, off with reduced motion, and idle when the mouse is still.
- **Social preview:** `assets/img/og-image.png` (1200×630) was rendered from the site's fonts and portrait; regenerate it if the headline changes.
- **Skills:** `is-built` means the skill was used in a project on the page; `is-studied` means coursework or training.

## Content rules

Every claim on the page is backed by a public repository, a published article, or information the owner supplied.
Metrics are quoted only when the evaluation is in the source (e.g. the CryptoPulse BTC notebook).
Keep it that way: no unverified accuracy figures, user counts or impact numbers.
