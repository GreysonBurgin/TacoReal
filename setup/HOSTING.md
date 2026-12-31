# Putting the site online

The site is plain files. `python3 build.py` makes them in `dist/`; any web host can serve that folder.

## Cloudflare Pages, in T/aco's account (set up in this repo)
The site is published by `.github/workflows/cloudflare.yml` to the Pages project `tacocolorado` in T/aco's own Cloudflare account. It needs two repository secrets, `CLOUDFLARE_ACCOUNT_ID` and `CLOUDFLARE_API_TOKEN` (an account token with Cloudflare Pages: Edit).

- A push to `main` publishes the real site: no concept line, open to search, every address built for `https://www.tacocolorado.com`. To publish it for another address, set the repository variable `LIVE_URL` (Settings > Secrets and variables > Actions > Variables).
- A push to `fluid` publishes a preview at `https://fluid.tacocolorado.pages.dev`, with the concept line and closed to search.
- If a check fails nothing is published and the site already online stays as it is; the failed run on GitHub's Actions tab says which check.
- The project's own address, `https://tacocolorado.pages.dev`, always shows what `main` last published, whether or not the domain points at it.

## The rebuild every two hours
Every two hours the same workflow reads the owner's sheet and writes its facts (menu, hours, address, phone, links, happy hour and specials, catering and event figures, the secret menu) into the pages themselves, so they are right for search engines, link previews and visitors whose browser cannot reach the sheet. Between rebuilds the browser still reads the sheet on every visit, as before.

- Every rebuild that reads the sheet also publishes what it read as `last-good.json`, with the time it was read. If the sheet cannot be read, or what it holds is incomplete, the next rebuild uses that copy, so the site keeps the last facts the owner saved. Only a site with no such copy yet is built from `src/data`.
- If a check fails, nothing is published and the site already online stays as it is.
- "Sold out today" and Drafts are never written into the pages.
- GitHub pauses scheduled runs in a repository with no activity for 60 days, and emails the owner first. Any push, or Actions > Publish to Cloudflare > Run workflow, starts them again; `keepalive.yml` does this by itself twice a month. The site stays up either way.
- To turn it off, delete the two `schedule:` lines in `.github/workflows/cloudflare.yml`.

## If the sheet stops answering
The site does not go blank and does not go back to old facts: it keeps showing what the sheet held the last time it was read. What stops is the editor. Nothing the owner changes reaches the site until the sheet answers again.

So that this is noticed, the scheduled run is marked failed once the last good copy is more than a day old, and GitHub emails the repository's owner. The failed step, "Say so if the sheet has stopped answering", prints the time of the last good read and the reason. The site is still published first.

What to check, in order:
1. Open the address in `src/data/site.json` under `sheet.api` in a browser. It should answer with text that starts `{"ok":true`.
2. If it does not, the Google account that owns the sheet and its script is the place to look: the account may have been closed, or the script's deployment removed. `setup/EDITOR-SETUP.md` sets it up again in an account T/aco controls; put the new address in `site.json` and push.
3. Until then, the facts can be corrected by hand in `src/data/site.json` and `src/data/menu.json` only if `last-good.json` is first removed from the published site, because the last good copy is used ahead of `src/data`. The simplest way is to clear `sheet.api` in `site.json`: with no sheet connected, the site is built from `src/data` alone.

## Concept and live
`site.concept` in `src/data/site.json` is `true`, so anything built without saying otherwise (a build on a laptop, the `fluid` preview) carries a line across the top saying it is not the official site, and tells search engines to stay out. The publish from `main` sets `TACO_LIVE`, which turns both off.

## The domain
`tacocolorado.com` is registered at GoDaddy in T/aco's name and its DNS is GoDaddy's. Three Microsoft 365 mailboxes use it. The website lives at `www.tacocolorado.com`; the bare domain sends people there.

The switch is two steps and touches one record:
1. Cloudflare: Workers & Pages > tacocolorado > Custom domains > Set up a domain > `www.tacocolorado.com`.
2. GoDaddy: DNS > the CNAME record named `www` > change its value from `sites.toasttab.com` to `tacocolorado.pages.dev`.

Nothing else changes. The mail records (the MX record ending `mail.protection.outlook.com` and the TXT records) must be left exactly as they are.

To undo it: set the `www` CNAME back to `sites.toasttab.com`. The old site is back within the record's time to live.

The bare domain's A record still points at Toast, which forwards to `www`. If T/aco ever closes its Toast website, replace that with GoDaddy's own forwarding (Domain > Forwarding > `https://www.tacocolorado.com`, permanent), which also leaves mail alone.

## Addresses from the old site
`_redirects` in the built site sends a handful of likely old addresses (`/order`, `/gift-cards`, `/locations`, `/private-events` and a few more) to the right place. Cloudflare Pages also serves every page without `.html`, so `/menu` and `/catering` work. Anything else gets the 404 page, which has the full navigation.

## The concept site on GitHub Pages
`https://greysonburgin.github.io/TacoReal/` was the design concept. Nothing publishes to it any more, so it stays as it last was, marked as a concept and closed to search. To take it down: Settings > Pages > Unpublish site.
