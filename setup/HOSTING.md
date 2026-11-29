# Putting the site online

The site is plain files. `python3 build.py` makes them in `dist/`; any web host can serve that folder.

## GitHub Pages (set up in this repo)
1. Commit and push to `main` on GitHub.
2. On GitHub: Settings > Pages > Source: **GitHub Actions**. (Free accounts need the repository to be public.)
3. The workflow in `.github/workflows/pages.yml` builds, checks (`tests/check.py`) and publishes on every push. If a check fails nothing is published and the site already online stays as it is; the failed run on GitHub's Actions tab says which check. The address appears under Settings > Pages, usually `https://<account>.github.io/<repo>/`.
4. Put that address in `src/data/site.json` under `site.url`, then push again.

## The hourly rebuild
Once an hour the same workflow reads the owner's sheet and writes its facts (menu, prices, hours, address, phone, links) into the pages themselves, so they are right for search engines, link previews and visitors whose browser cannot reach the sheet. Between rebuilds the browser still reads the sheet on every visit, as before.

- Every rebuild that reads the sheet also publishes what it read as `last-good.json`, with the time it was read. If the sheet cannot be read, or what it holds is incomplete, the next rebuild uses that copy, so the site keeps the last facts the owner saved. Only a site with no such copy yet is built from `src/data`.
- If a check fails, nothing is published and the site already online stays as it is.
- "Sold out today" and Drafts are never written into the pages.
- GitHub pauses scheduled runs in a repository with no activity for 60 days, and emails the owner first. Any push, or Actions > Publish site > Run workflow, starts them again. The site stays up either way.
- To turn it off, delete the two `schedule:` lines in `.github/workflows/pages.yml`.

## If the sheet stops answering
The site does not go blank and does not go back to old facts: it keeps showing what the sheet held the last time it was read. What stops is the editor. Nothing the owner changes reaches the site until the sheet answers again.

So that this is noticed, the hourly run is marked failed once the last good copy is more than a day old, and GitHub emails the repository's owner. The failed step, "Say so if the sheet has stopped answering", prints the time of the last good read and the reason. The site is still published first.

What to check, in order:
1. Open the address in `src/data/site.json` under `sheet.api` in a browser. It should answer with text that starts `{"ok":true`.
2. If it does not, the Google account that owns the sheet and its script is the place to look: the account may have been closed, or the script's deployment removed. `setup/EDITOR-SETUP.md` sets it up again in an account T/aco controls; put the new address in `site.json` and push.
3. Until then, the facts can be corrected by hand in `src/data/site.json` and `src/data/menu.json` only if `last-good.json` is first removed from the published site, because the last good copy is used ahead of `src/data`. The simplest way is to clear `sheet.api` in `site.json`: with no sheet connected, the site is built from `src/data` alone.

## While it is a concept
`site.concept` in `src/data/site.json` is `true`. That puts a line across the top of every page saying this is not the official T/aco site, and tells search engines to stay out. Set it to `false` only when Peter adopts the site.

What keeps search engines out is the `noindex` line in every page. `robots.txt` is only read at the root of a web address, so at `github.io/<repo>/` it has no effect; it starts to count when the site has its own domain. Neither makes a page private: anyone with the address can open it.

## Moving it to tacocolorado.com (later, Peter's decision)
The domain's DNS is his. On GitHub: Settings > Pages > Custom domain, then the DNS records GitHub lists. Set `site.url` to the new address and `site.concept` to `false`.
