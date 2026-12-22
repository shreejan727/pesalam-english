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
then inspect the generated-media artifact. Scheduled runs **publish** at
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
