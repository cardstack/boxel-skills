# Listing name and summary

Part of [`catalog-listing`](../SKILL.md). Links are relative to this file.

Use this when a user asks to write or rewrite a listing's name, summary or hero image, says the summary "sounds like code", or is about to submit a listing to the catalog.

A listing summary has one reader: the person who would remix this and use it tonight. Not the developer who built it. If the first sentence does not tell that person "this does your job", they scroll past, and nothing else on the listing is read.

The usual failure is describing the export: "The BlogApp export defines a comprehensive blog management system", "built as cards, animated with Choreo". Accurate, and addressed to nobody. Every rule below exists to stop that.

## 1. Read the thing before writing a word

Read the listing, its specs and at least one example instance, so the copy is true:

```sh
npx boxel -q file read --realm <realm-url> <Type>Listing/<id>.json
npx boxel -q file read --realm <realm-url> Spec/<id>.json
npx boxel -q file read --realm <realm-url> <ExampleType>/<id>.json
```

Note three things: what goes in (fields a user fills, files they upload), what comes out (a page, a video, a PDF, a number, a board), and what the example instance actually contains. An empty headline field on the example goes on the fix list, because the summary will promise what the example fails to show.

If the user did not name the audience, decide it from what the card does. Write one line: "A [person] who has [thing] and wants [outcome] by [when]." If two people fit, pick the one with the more urgent deadline. Developers evaluating Boxel are never the primary reader.

## 2. Write the summary

Four sentences, in this order. Markdown is allowed, but plain prose reads best in the fitted tile, which shows roughly the first 90 characters.

1. **The job, with the person in it.** Start with a verb or with "You". "Make a lyric video for your song." "Track every applicant from first email to offer." Never start with the card's name, "The X export", "A card that", or a technology.
2. **What they bring.** The two to four things the person already has. "Add an MP3, paste the lyrics, tap each word to the beat."
3. **What they get, named by where it goes.** "A vertical video for TikTok, Reels and Shorts" beats "9:16 MP4 render". "A printable sheet for the fridge" beats "PDF export".
4. **The one thing nobody else does**, if there is one. Two languages side by side, live data from a sheet, works on a phone. One clause. Leave the sentence out if there is nothing true to say.

Close with the example, attributed: "Shown here with '[song]' by [artist]." This tells the remixer that the demo content is real and not theirs to keep.

Words that do not belong in a summary: cards, Choreo, realm, spec, field, linksTo, component, definition, export, comprehensive, robust, seamless, leverage, powerful. A sentence that needs one of these to be true is describing the machinery, and belongs in the Includes tab.

## 3. Name it by the verb the person does

The name says what the person does with it, not what the thing is. "Player" means listen; if the value is making, say "Lyric Video Maker". "Definition" and "Card" are never in a name. Match the spec's own `cardTitle` where it is already right.

## 4. Fix the hero and the example

The listing's `images.0` is the hero, and `cardInfo.cardThumbnail` is its tile in the catalog. Both show the output in use. If the product moves, the hero moves: an animated GIF from the card itself in `images.0`. The tile stays a still image. Both fields hold images only, so not a video. If the product is a phone layout, show the phone frame beside the desktop. A cover photo or a logo is not a hero. A capture the card declares itself ([`automate-declared-captures`](../../boxel-patterns/patterns/automate-declared-captures/README.md)) stays current as the card changes. To make the tile in the catalog's house style, follow [`listing-thumbnail.md`](listing-thumbnail.md).

On the example instance, fill every headline field the summary mentions. If the summary says "two languages", both are populated. If it says "swap in your own", a second example proves it.

## 5. Add the two lines remixers ask about

Under the summary, or in the Includes tab if the summary is already four sentences:

- **What you need:** the inputs from step 2, as a short list.
- **Rights:** the demo media (songs, photos, fonts, logos) stays with its owner, and the remixer brings their own. Without this line, the first remix is a licence problem.

## 6. Write it back and check the tile

Write `attributes.name` and `attributes.summary` to the listing JSON, or hand the user the text if they are editing in the app. Then capture the fitted tile and the listing page, and read them as a stranger would:

```sh
npx boxel -q capture <listing-url> --viewport 1440x900 --full-page --out <scratch-dir>
npx boxel -q capture <listing-url> --format fitted --envelope 400x300 --out <scratch-dir>
```

It passes when the visible part of the summary in the fitted tile already says the job, and the first screen of the listing page shows the output, not a still of the input. If either fails, rewrite sentence one or replace the hero. Do not touch the rest.

## Worked example

Before: "A K-pop lyric video built as cards, in 한국어 and English, animated with Choreo. The same card is a 16:9 player on desktop, a 9:16 vertical video on phones, and the source of 1080p MP4 renders. Lyrics, word timing, mixes, tempo map and credits all live in cards, so swapping in your own song means editing data, not code."

After: "Make a lyric video for your song. Add an MP3, paste the lyrics, tap each word to the beat, and get a 16:9 player for your site and a 9:16 vertical video for TikTok, Reels and Shorts. Two languages side by side if you want them. Shown here with '[song]' by [artist]."

Name: "Lyric Player" becomes "Lyric Video Maker".
