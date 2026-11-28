# AI Verdict – daily auto pipeline (GitHub Actions)

Every day at 06:00 IST the workflow: reads AI news feeds -> Claude picks one story (>=2 independent sources, not covered before) -> writes a sourced script ->
**fact guard** (verbatim-quote check + every number must exist in a source + adversarial LLM review; fails closed = no upload that day) -> local TTS + cinematic render
(1080x1920 Short + 1080p long video, subtitles, sound design) -> uploads both to YouTube -> commits `history.json`. The run summary lists sources, narration and any fact-check notes.

## One-time setup (~30 min, on a laptop)
1. **GitHub**: create a **public** repo (free unlimited Actions minutes; no secrets live in code) and push this folder. Settings -> Actions -> General -> Workflow permissions: *Read and write*.
2. **Free: Gemini API key** (aistudio.google.com/apikey) -> repo secret `GEMINI_API_KEY` (optional repo variable `AIV_MODEL` to change model). Or paid: **Anthropic API key** (console.anthropic.com) -> repo secret `ANTHROPIC_API_KEY`. Expect roughly $0.10-0.40/day.
3. **YouTube API** (console.cloud.google.com): new project -> enable *YouTube Data API v3* -> OAuth consent screen: External, add scope `youtube.upload`,
   **then click "Publish app" (In production).** In *Testing* mode refresh tokens die after 7 days. -> Credentials -> OAuth client ID (Desktop) -> download `client_secret.json`.
4. `pip install google-auth-oauthlib && python get_refresh_token.py client_secret.json` -> sign in with the channel's Google account -> copy the 3 printed values into secrets
   `YT_CLIENT_ID`, `YT_CLIENT_SECRET`, `YT_REFRESH_TOKEN`. Never commit `client_secret.json`.
5. Actions tab -> *daily-ai-verdict* -> **Run workflow** once manually and watch it.

## Important: private uploads
YouTube forces API uploads from unverified projects to **private**. Each day open YouTube Studio -> Content -> publish both videos (the run summary links them).
To remove this step, apply for the API compliance audit (support.google.com/youtube/contact/yt_api_form). Outcome is Google's call; keep publishing manually until approved.
Then set repo variable `PRIVACY=public`.

## Controls
- **Pause**: repo Settings -> Variables -> `PAUSE=true`.
- **Failure**: the run fails (GitHub emails you) if no story passes checks; nothing is uploaded. Videos are kept as a 7-day build artifact if only the upload fails.
- GitHub disables schedules after 60 days without repo activity; the daily `history.json` commit prevents this.
- Both uploads are flagged *altered/synthetic content* and *not made for kids*; descriptions carry sources + AI disclosure.
- Tune feeds in `aiverdict/news.py`, voice in `aiverdict/tts.py`, prompts in `aiverdict/llm.py`.

## Local test (no API keys needed)
`python tests/make_sample.py` then `AIV_MODELS=./models python -m aiverdict.main --spec tests/sample_spec.json --no-upload` (needs ffmpeg + the kokoro model files).
