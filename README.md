# PILES Retelling — website

A static marketing site for PILES Retelling, a technology company in Gulu City, Uganda.
No build step, no framework, no dependencies. Every page is plain HTML, one stylesheet and one script.

---

## 1. Preview locally

From this folder:

```bash
python -m http.server 8000 --bind 127.0.0.1
```

Open <http://127.0.0.1:8000/>.

You can also double-click `index.html`, but a local server is better because it matches how a host serves files and anchors behave the same way.

To test the 404 page, the server must be configured to serve `404.html` for unknown paths (most static hosts do this automatically).

---

## 2. What is in here

```
index.html          Home
about.html          About
services.html       Services (six detail sections, linked by anchor)
solutions.html      Solutions by audience
ventures.html       Products and venture approach
work.html           Selected work, separated into live / concept
insights.html       Practical guides
contact.html        Enquiry form + direct contact
privacy.html        Privacy note
404.html            Not found page

styles/site.css     The only stylesheet the pages load
scripts/site.js     The only script the pages load

assets/images/      Logo, product screenshots, social image
robots.txt          Crawler rules
sitemap.xml         The nine indexable URLs
_redirects          Permanent redirects for old URLs
```

`styles/landing.css` and the old page files (`academy.html`, `branding.html`,
`engine.html`, `sounds.html`, `technology.html`) are kept only so old links do not
break. The five HTML files are small redirect stubs marked `noindex`; they are not
linked from anywhere in the site.

---

## 3. Editing content

All text lives directly in the HTML files. There is no CMS.

Common edits:

| Change | Where |
| --- | --- |
| Navigation items | `<nav class="primary-nav">` in every page (keep them identical) |
| Phone, email, address | Footer of every page, plus the contact cards in `contact.html` |
| Service descriptions | `services.html`, one `<article class="service-block">` per service |
| Project status | `work.html` and `ventures.html` |
| Social share image | `assets/images/og-cover.jpg` (1200×630) |

**Keep the navigation and footer identical across pages.** They are duplicated by
hand, so a change must be applied everywhere.

### Status labels — do not blur these

Every product or project must carry exactly one of:

| Label | Class | Means |
| --- | --- | --- |
| Launched / Live | `status--live` | Real users can use it today |
| Active Pilot | `status--pilot` | In use with a limited group, not general release |
| Prototype | `status--prototype` | Works, but built to test an idea |
| Concept | `status--concept` | Design or plan only, nothing deployed |

If something cannot be verified, it does not get a stronger label.

### Claims

The site deliberately contains no invented clients, testimonials, statistics,
partnerships, certifications, funding promises or prices. Do not add them without
written confirmation from the company and evidence that can be shown on request.

---

## 4. The enquiry form

`contact.html` cannot send email by itself, because the site has no backend server.
Instead it:

1. validates the fields in the browser,
2. composes a formatted brief,
3. shows a preview with two explicit send options — email (`mailto:`) and WhatsApp (`wa.me`),
4. lets the visitor go back and edit before sending.

Nothing is stored or transmitted silently. If you later add a form endpoint
(Formspree, Netlify Forms, your own API), replace `initEnquiryForm()` in
`scripts/site.js` and keep the visible confirmation message accurate.

---

## 5. Deploying

Any static host works: Netlify, Vercel, Cloudflare Pages, GitHub Pages, cPanel,
or a plain Nginx/Apache directory.

1. Upload the whole folder, keeping the structure.
2. Set `index.html` as the directory index.
3. Set `404.html` as the not-found document.
4. Enable HTTPS and force it.
5. Point `pilesretelling.com` at the host.

### Redirects

- **Netlify / Cloudflare Pages** read `_redirects` automatically.
- **Apache** — add to `.htaccess`:

  ```apache
  Redirect 301 /technology.html /services.html#software
  Redirect 301 /branding.html   /services.html#branding
  Redirect 301 /academy.html    /services.html#training
  Redirect 301 /engine.html     /services.html#how-we-work
  Redirect 301 /sounds.html     /about.html
  ErrorDocument 404 /404.html
  ```

- **Nginx** — `error_page 404 /404.html;` plus one `location = /old.html { return 301 /new.html; }` per row above.

The five old HTML files also contain a `<meta http-equiv="refresh">` fallback, so the
redirect still works on a host that ignores both files.

### After the first deploy

1. Confirm `https://pilesretelling.com/robots.txt` and `/sitemap.xml` load.
2. Submit the sitemap in Google Search Console.
3. Test one old URL (e.g. `/technology.html`) and confirm it lands on the right section.
4. Check the social preview with any Open Graph debugger.

---

## 6. Quality notes

- **Type** is the system UI stack (San Francisco on Apple devices, Segoe UI on
  Windows, Roboto on Android). No web font is downloaded, so text renders immediately.
- **Motion** (hero tilt, marquee, scroll progress, reveals) is decorative and is
  disabled for visitors who set "reduce motion" in their operating system.
- **Accessibility**: skip link, visible focus rings, labelled form fields, keyboard
  operable mobile menu, text contrast at or above WCAG AA, and status conveyed by
  text as well as colour.
- **Images** are WebP with explicit width/height to prevent layout shift; the hero
  screenshot is `fetchpriority="high"` and everything else is lazy-loaded.
- **SEO**: unique titles and descriptions, one `h1` per page, canonical URLs,
  Open Graph tags, `Organization` / `FAQPage` / `BreadcrumbList` structured data,
  and locally relevant copy (Gulu City, Uganda).

---

## 7. Still awaiting company sign-off

These were intentionally left out rather than invented:

- Names and details of client projects (only PILES-owned work is shown)
- Social media links
- Any pricing or package figures
- Certifications, registrations or partner logos
- Team names, photos and biographies
- A real street address or map pin (only "Gulu City, Uganda" is published)

Add them once the company supplies verified details.
