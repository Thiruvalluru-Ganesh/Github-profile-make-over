# Ganesh's animated GitHub profile

## Local build
1. Install Python 3.10+ and Git.
2. Create and activate a virtual environment:
   `python3 -m venv .venv && source .venv/bin/activate`
3. Install dependencies: `pip install -r requirements.txt`
4. Ensure `assets/portrait_dots.json`, `assets/headshot.webp`, and `assets/portrait.webp` are present.
5. Run: `python build.py`

The build fetches public profile and repository data from GitHub REST. Set `GITHUB_TOKEN` or authenticate `gh` to enable GraphQL contribution totals. Without a token, the contribution panel explicitly states that the data is unavailable rather than inventing it.

## Publish only after review
Create a public repository named exactly `Thiruvalluru-Ganesh`, inspect the generated README and assets, then push manually. This project does not publish anything.

## Photo privacy
The original photo is not included. `me.jpg` is ignored by Git. The generated stylized portrait and headshot assets are included because they are displayed in the README. Review those assets before publishing.
