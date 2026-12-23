# Pesalam English

Python 3.12, FFmpeg and FFprobe are required. Install dependencies with
`python -m pip install -r requirements.txt`. The bundled Noto Sans and Noto Sans
Tamil fonts use the SIL Open Font License. Use a Pillow build with RAQM for Tamil.

## Check the videos locally

Run `python -m unittest -v` for content, rotation and carousel checks.
With FFmpeg built with libflite, run `python preview.py story` and
`python preview.py quiz` to create story.mp4 and quiz.mp4 in the current
directory. These examples use local voices and sample scripts. They make no
network requests, require no keys and never publish.

For generated content, supply GEMINI_API_KEY through the environment.
Run in a clean directory to avoid replacing old media.

```bash
DRY_RUN=true POST_FORMAT=reel LESSON_STYLE=story python post.py
DRY_RUN=true POST_FORMAT=carousel LESSON_STYLE=translation python post.py
```

Reels use English speech, timed English subtitles, and a Tamil translation.
Edge word timestamps drive highlighting. If unavailable or token counts differ,
timings are estimated from line duration. Production prefers Prabhat and Neerja Expressive. Each character keeps one
neural voice throughout a reel. If speech fails after retries, the job stops
before publishing. Use `python preview.py metro --neural` for a networked voice
preview without Gemini or Instagram. The default offline demo uses flite only. Check
the translation, spoken delivery, spelling and slide readability before launch.

## GitHub Actions

Manual runs default to dry run. Select reel or carousel and a lesson style,
then download and unzip `reel-video-mp4` for the video or `carousel-slides-jpg` for images. Scheduled runs **publish** at
09:00 and 18:00 IST using the existing Instagram and media hosting setup.
The workflow needs repository write access to record successful publications.
The ten styles rotate independently per format. The reel rotation starts with
a story and returns to stories four times in fourteen posts. Quiz and mistake
reels pause for three seconds before showing the answer. Translation reels
ask viewers to translate the Tamil line before the dialogue.

History accepts old titles and new pipe-separated format, style, hook and
phrases. Exact and similar wording is checked against the last 100 entries.
Three unsuccessful content checks stop the run before upload.

Promotion is disabled even on manual promo requests unless the repository
variable ENABLE_PROMOS is true. Only enable it after both guides and keyword
fulfilment work. PROMO_EVERY defaults to 3. EBOOK1_KEYWORD and EBOOK2_KEYWORD
default to START and INTERVIEW. POST_TYPE=value keeps promotions off.
This repository does not implement payment, automatic DMs or ebook delivery.

## Story locations

The writer gets a compatible location before drafting. A mismatched scene label
triggers another generation attempt. Reels and carousels keep separate recent
locations in history as `format|style|@place|hook|phrases...`. Earlier records
continue to count for duplicate detection. The selection skips the last four
sets when possible and otherwise uses the least recently seen compatible set.
A phone lesson always uses the split-screen call. Travel alternates between
the Chennai Metro and an airport when both are recent. The other sets are
a classroom, bookshop, office, interview room, market and cafe.

Run `python preview.py metro`, `python preview.py airport` or
`python preview.py market` for additional local story samples.

To assess a first two-week run, compare reels at the same age (48 hours).
Record the location, hook, average watch time divided by reel duration,
saves per 1,000 accounts reached, and follows per 1,000 accounts reached
from Instagram Insights. Compare multiple posts before changing the mix.
Keep guide promotions off while there is no deliverable product.

## Topic planning and provider failures

Scheduled and manual auto-style runs check the Google Trends India RSS feed.
For items published in the past 36 hours, the planner uses the first matching
category with a location outside the last four posts of that format. It sends
only a fixed lesson brief to the writer. No headlines, links or feed text
are sent. This is a search-interest signal, not Instagram analytics. The
usual rotation runs when there is no match. Set the Actions variable
`TREND_TOPICS=false` to disable. Explicit styles and promos skip the feed.

Gemini remains the default. A manual dry run also checks the public OpenCode
Zen model catalog when accessible. To opt in, set the Actions secret
`OPENCODE_API_KEY`. The workflow defaults to `deepseek-v4.1-flash-free`.
Override with `ZEN_MODEL` only for a verified listed DeepSeek ID ending in -free. Check the provider's current terms, pricing and data
policy first. This sends the lesson prompt and recent public lesson history
to Zen. The adapter uses the Zen chat completions endpoint and skips missing
or unlisted models. No paid Zen ID is selected automatically. Gemini remains
the fallback when configured.

Each candidate must pass the same checks. Auto and story runs can use one
of four reviewed stories or two carousels if providers are unavailable or
return invalid content. These are finite and never reused while their hooks
remain in used.json. Other manual styles and promotions fail closed. Voice
failures still stop the reel. Only successful live posts update history.

## Portrait editor preview

The creator-preview branch adapts the uploaded AI Video Editor's Creator Motion
Graphics guidance to 1080×1920. It uses the script, speech timestamps and frame
timeline already available in the renderer. It does not execute the landscape
renderer or transcribe synthetic lines with Whisper. Hooks and practice phrases
get timed typography, marker strokes and restrained impact sounds. The final
mix targets -14 LUFS with a -1.5 dBTP ceiling. Dry-run speech uses Andrew and
Ava with alternate conversational voices. Set VOICE_ENGINE=conversation for
scheduled runs to use that same pair.

A direct DeepSeek account can be connected by setting the GitHub Actions
secret DEEPSEEK_API_KEY. DEEPSEEK_MODEL defaults to deepseek-v4-flash.
Check your account's model access and rates before enabling. The official API
is separate from the free-ID Zen adapter. Adding a direct key opts into sending
lesson prompts and recent public lesson history to that API first. On failure
the workflow tries configured Zen, Gemini and then eligible reserve lessons.
The Actions notices identify the successful writer without logging the key.
For a preview select this branch, reel, story, value and keep dry run checked.

## Daily Reel rotation

The scheduled Reel initially cycles through Warm Canvas, Clean Tech, Chalk Talk,
Software Walkthrough, Pop Info, Data Story and Creator Motion Graphics.
These are portrait adaptations drawn in Pillow. The characters, captions and
location remain tied to the script. Data Story visualizes playback progress.
The 18:00 IST carousel runs independently. Only successful reel records in
used.json advance the cycle. Keep the pilot entry and subsequent history intact.

## Practice site

Serve docs/ as a static site. Both seven-day practice packs work without a
login, payment or tracking. To update the PDFs after editing docs/packs.js,
run `python -m http.server 8765 --bind 127.0.0.1 --directory docs` and in
a second terminal run `node build-packs.cjs` with Playwright installed and
CHROMIUM pointing at the browser executable. Run `node test-site.cjs` to check the mobile
layout, practice flows, demos and simulated microphone. Configure published Topmate product URLs in docs/shop.js. Keep full paid kits outside docs and this public repo.

### Growth experiment
The daily Reel moves between 09:00, 13:00 and 20:30 IST. Subsequent slots
and 21:47 can recover a missed post. The 18:00 carousel is independent.
Instagram is checked before writing and again before rendering scheduled Reels.
The public reels.json contains media IDs, time, style, lesson type and the
next suggested slot. No tokens or raw Insights counts are stored there.

After 30 tracked non-promo Reels, fetch current lifetime metrics for recent
posts aged 2–45 days. Compare median reach + 5 × (saves + shares) by visual
and separately by actual time within one hour of a slot. Require three samples
per option. Use the leader on three of five turns, avoiding immediate visual
repeats on those turns. Otherwise continue rotation. These are directional
comparisons since exposure duration, audience and lesson topics vary.
