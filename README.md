# The 12 Doors of Christmas — official voting

Preserves the contest preview's **12 original photos** and **12 720 × 1280 MP4 videos**.

## Deploy to Render

1. Create a **private** GitHub repository and upload all the files in this directory (including `public/media`).
2. Create a Render Postgres database, then copy its **internal** connection string. A free database may expire after its trial period; use a persistent plan if results must be retained indefinitely.
3. Create a Render Web Service from the repository. Set runtime **Python**, build command `pip install -r requirements.txt`, start command `gunicorn app:app`, health check `/healthz`, and region close to database (Oregon).
4. Add environment variables `DATABASE_URL` and `VOTE_SECRET` (random secret at least 32 characters). Never add these to Git.
5. Visit the Render URL to check all media and voting.

Voting closes **December 18, 2026 11:59 PM America/Los_Angeles**. Submissions are blocked at and after that time; results remain public. Results refresh every 15 seconds. Duplicate votes from a browser are blocked using a signed-keyed hashed visitor token and unique database constraints. This does **not** guarantee one human vote across multiple browsers or devices. There is no admin reset or voter login.

The extracted original 12 video files total >100MB but each is smaller than 100MB. Use GitHub upload in batches if its per-upload total limits require.
