# VANDLABS Car Demo

A self-hosted copy of the Framer site at
<https://favorable-exceptions-718215.framer.app/>: all 23 pages, every image, font, script and
CMS collection (inventory, blog), served from this repository with no dependency on Framer's CDN.

Framer's own runtime is kept, so animations, smooth scrolling, the inventory filters, carousels and
client-side page navigation work as they do on the original.

## Pages

| Path | File |
| --- | --- |
| `/` | `index.html` |
| `/inventory`, `/inventory/<car>` (8 cars) | `inventory.html`, `inventory/*.html` |
| `/blog`, `/blog/<post>` (4 posts) | `blog.html`, `blog/*.html` |
| `/about-us`, `/contact`, `/financing`, `/trade-in` | `*.html` |
| `/legal-pages/{privacy-policy,terms-conditions,cookie-policy}` | `legal-pages/*.html` |
| 404 | `404.html` |

Assets live in `assets/<original-host>/…`, for example `assets/framerusercontent.com/images/…`.

## Preview locally

```bash
python3 scripts/serve.py
```

Then open <http://localhost:8000>. The server maps clean URLs (`/contact` → `contact.html`) the
same way the hosts below do. Opening the HTML files directly from disk will not work, because the
pages use root-relative paths and ES modules.

## Deploy

The site must be served from the **root of a domain** with **clean URLs**.

- **Vercel**: import the repo with no build command and no framework preset. `vercel.json` turns on
  `cleanUrls`.
- **Netlify**: publish directory `.`, no build command (pretty URLs are on by default).
- **Cloudflare Pages**: build output directory `/`, no build command.

GitHub Pages *project* sites (`user.github.io/repo/`) are not supported, because they serve from a
sub-path.

## Re-sync after editing in Framer

```bash
scripts/build.sh
```

This re-downloads every page in the live sitemap plus all assets, then reapplies the fixes below.
`scripts/extra-assets.txt` lists assets the runtime loads lazily, which the crawler can't find in
the HTML. If a new lazily loaded asset is added in Framer, append its URL there.

## What was changed from the original

`scripts/finalize.py` makes these changes, all needed to run outside Framer's hosting:

1. Asset URLs are rewritten from `https://framerusercontent.com/…` (and the font hosts) to local
   `/assets/…` paths.
2. Two small scripts are added at the top of each page's `<head>`:
   - a `new URL()` fallback that resolves root-relative asset paths against the current origin
     (Framer's runtime expects absolute CDN URLs);
   - a `fetch` shim that answers Framer CMS `?range=` requests (which Framer's CDN serves as byte
     slices) by slicing the full static `.framercms` file.
3. The Framer analytics script and the Framer editor-bar loader are removed.
4. `scripts/rebrand.py` renames the site to "VANDLABS Car Demo": the logo/copyright wordmark, page
   titles, meta descriptions, the footer credit and the search index. It runs last in `build.sh`,
   so re-syncs keep the new name.

The Google Maps embed on the contact page is unchanged.
