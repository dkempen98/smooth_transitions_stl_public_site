# st-stl-public

A static, hardcoded copy of the Smooth Transitions public site for **Smooth Transitions of St. Louis LLC** (location 26). It has no backend, forms, or session handling. Every page is plain HTML, and every asset is stored in the repo.

The source was `https://stpublic-drewlocal.drewssandboxenv.com/set-location/26`, captured 2026-12-02.

## Layout

```
site/                     deployable static root (serve this directory)
  index.html              home
  about/ staff/ services/ faqs/ contact/ locations/
  services/Smooth_Transitions_of_St._Louis_LLC/<service>/
  us/mo/st-louis/{privacy,tc,staff/beth-shapard}/
  st/ build/ img/ css/    theme CSS/JS/images copied from the app
  assets/brand/           logo (from the app's storage disk)
  assets/userfiles/       images that were on smoothtransitions.com/userfiles
tools/crawl.py            crawls the live public site with the location cookie set
tools/build.py            freezes the crawled pages into site/
tools/tidy_html.py        whitespace-only formatter run at the end of the build (one block tag per line, 2-space indent)
tools/include.py          stamps the shared partials into every page (also run by the Pages deploy)
partials/header.html      the shared header: contact bar, logo, main navigation
partials/footer.html      the shared footer
```

Pages use clean URLs (`about/`). The build makes every link and asset path relative, so `site/` works at a domain root or under a subpath.

## Editing the header and footer

The header (contact bar, logo and navigation) and the footer each live in one file, `partials/header.html` and `partials/footer.html`. Don't edit them inside the pages in `site/`. Write internal links root-relative (`/about/`). To see a change locally, run:

```bash
python3 tools/include.py
```

The Docker preview then shows it after a refresh. Pushing to `main` is enough to publish, because the Pages deploy runs the same script.

## Preview

```bash
python3 -m http.server 8765 -d site
```

## Hosting (GitHub Pages)

`.github/workflows/pages.yml` publishes `site/` to GitHub Pages on every push to `main`. One-time setup:

1. Go to repo **Settings → Pages → Build and deployment**, and set **Source** to **GitHub Actions**.
2. Under **Settings → Pages → Custom domain**, enter the domain and tick **Enforce HTTPS** once it's offered.
3. At GoDaddy DNS, add `A` records for `@` → `185.199.108.153`, `185.199.109.153`, `185.199.110.153`, `185.199.111.153`. Also add a `CNAME` record for `www` → `dkempen98.github.io`.

All links and asset paths are relative, so the site works both at `dkempen98.github.io/smooth_transitions_stl_public_site/` and at the custom domain.

## Shared preview (Docker)

`docker compose up -d` serves `site/` from nginx (container `st_stl_public`) on `127.0.0.1:8894`. Drew's `st-drewlocal` Cloudflare tunnel (`~/.cloudflared/config-st-drewlocal.yml`) exposes it publicly at https://st-stl-public.drewssandboxenv.com. `site/` is mounted read-only, so a rebuild goes live immediately.

## What was changed from the live pages

- Removed: the CSRF meta tag, IE<9 shims, the Cloudflare email-decode script, embedly, the Zoho float-button widget (it threw errors), the empty custom-content form on the home page, and favicon links that 404 on the app.
- Cloudflare-obfuscated emails are decoded into plain `mailto:` links.
- Client feedback (in `customize()` in `tools/build.py`):
  - The Marketing & Sales, Other - Non-billable and Other - Billable service categories, My Portal, and Beth's Blog are removed.
  - Contact emails: the old cshapard@ and support@smoothtransitions.com addresses become `info@smoothtransitionsstl.com`, and bshapard@smoothtransitions.com becomes `beth@smoothtransitionsstl.com`.
  - The FAQ page is hardcoded from `tools/faqs.json`. These are the 8 generic corporate FAQs from St. Louis's own rows, which were soft-deleted in the app on 2026-04-24, so the live page is empty.
  - A "Review us on Google" button links to `https://share.google/meNI6GibpN21GoWT6`. It appears in the footer of every page, in a "Worked With Us?" block on the home page, and under the email on the contact page.
  - The Our Services dropdown is flat: the 8 services are all top-level items. The dropdown is anchored right so long labels fit.
  - The empty "Services Scope Overview" page (`5-cost-plus-services`) is removed, along with every link to it.
  - Breadcrumbs are removed from every page.
  - Service descriptions no longer start with "Title - ", because the title is already on the header image.
  - Five services only: The Move, The Family, The Sale, The Donation and The Disposal. The three "with mover/hauler coordination" pages are dropped. The Donation and The Disposal use the descriptions from their hauler-coordination versions.
  - The Move: removed its last sentence (third-party mover bookings not included). The Sale: removed "Estimate includes the labor…" and fixed "coordinate" to "coordinated".
  - Services is one page, `services/index.html`. It holds all five descriptions and switches between them with a small inline script, without reloading the page. `#the-move`, `#the-family`, `#the-sale`, `#the-donation` and `#the-disposal` link to a specific service; the nav dropdown uses these. The sidebar is a list of buttons with the current one highlighted, and mobile gets the same list below the text. The old per-service pages are gone.
  - The contact form submits nothing. "Draft Email" opens the visitor's own email app with a `mailto:` draft to the contact email. The draft has a subject plus the message, name, phone, email, timing and service.
  - The Locations page no longer lists every office. It shows the St. Louis service area and contact details, plus a "Find a Location Near You" button linking to https://smoothtransitions.com/locations. The old map, which needed the original site's Google Maps API key, is gone too.
  - The contact map is a keyless Google Maps embed. The original JavaScript map needed a domain-restricted API key.
- Links that redirect or 404 on the app are repointed: `/staff/289` → Beth's staff page, the services category header → `/services/`, and `/page/...` → home.
- Fonts still load from Adobe Typekit (`use.typekit.net/rfa8roa.css`). The kit may be domain-restricted, so add the new host to the kit or self-host the fonts.

## Re-capturing

```bash
RAW=$(mktemp -d)
curl -s -c $RAW/jar.txt -b $RAW/jar.txt -o /dev/null -L https://stpublic-drewlocal.drewssandboxenv.com/set-location/26
python3 -I tools/crawl.py $RAW
curl -s -b $RAW/jar.txt -o $RAW/pages/us__mo__st-louis__staff__beth-shapard.html https://stpublic-drewlocal.drewssandboxenv.com/us/mo/st-louis/staff/beth-shapard
python3 -I tools/build.py $RAW site
```
