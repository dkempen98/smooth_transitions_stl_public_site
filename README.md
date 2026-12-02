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
```

Pages use clean URLs (`/about/`) with root-relative links, so serve `site/` at a domain root (GitHub Pages, Netlify, S3, nginx, and similar).

## Preview

```bash
python3 -m http.server 8765 -d site
```

## What was changed from the live pages

- Removed: the CSRF meta tag, IE<9 shims, the Cloudflare email-decode script, embedly, the Zoho float-button widget (it threw errors), the empty custom-content form on the home page, and favicon links that 404 on the app.
- Cloudflare-obfuscated emails are decoded into plain `mailto:` links.
- "My Portal" points to `https://smoothtransitions.com/my-portal`. The source had the dev host, so confirm this URL before going live.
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
