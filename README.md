# pages.nabarun.dev

Place static files in `docs/` and push to `main` to publish them. For example,
`docs/guide/index.html` is served at `https://pages.nabarun.dev/guide/`.
Add a link in `docs/index.html` for pages you want visitors to discover from the homepage.

Preview from the repository root with `python3 -m http.server --directory docs 8000`
and visit <http://localhost:8000/>.

## Hosting configuration

In the repository’s **Settings → Pages**, choose **Deploy from a branch**,
select `main` and `/docs`, and save. Set the custom domain to
`pages.nabarun.dev`. At the DNS provider for `nabarun.dev`, point the
`pages` CNAME record to `palnabarun.github.io`. Enable **Enforce HTTPS**
once GitHub provisions the certificate.

## KubeCon Europe 2027 dashboard

**Refresh KubeCon schedule** checks the public Sessionize API every six hours,
at 00:17, 06:17, 12:17, and 18:17 UTC. It updates the embedded dashboard
data, commits changes to `main`, and requests a Pages build when needed.
To refresh immediately, choose **Run workflow** in GitHub Actions.

To reproduce the refresh locally, download the event's
[schedule JSON](https://kubecon-cloudnativecon-europe-2027.sessionize.com/api/schedule)
and run `python3 scripts/refresh_kubecon.py /path/to/schedule.json`.
