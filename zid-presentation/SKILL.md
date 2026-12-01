---
name: zid-presentation
description: Make a cinematic PowerPoint (.pptx) presentation in the Zid style for any topic, in Arabic (right to left) or English. Full-screen space-like backgrounds, glowing planets and suns as visuals, big bold titles with a gold line above them, short points that fade in one by one, and smooth Morph transitions. Use when someone asks for a presentation, slides, a school project deck or a talk. Made by Zid.
---

# Zid Presentation Skill

Made by Zid (zid-ai.dev). This skill turns a topic into a presentation that looks like a film trailer, not a school worksheet: dark cinematic backgrounds, glowing visuals, very little text, and everything fading in smoothly.

## How to work

1. **Get the basics.** Topic, language, who is presenting (name, class or job), and who it is for. If the person already gave them, do not ask again. If something is missing and the person is around, ask in one short message. Otherwise use sensible placeholders like "Your Name".
2. **Write the story first.** Plan 6 to 12 slides:
   - one `title` slide
   - a `section` slide before each big part ("Part one · ..."), so the talk feels like chapters
   - content slides that switch between `bullets`, `cards`, `flow` and `split`, so no two slides in a row look the same
   - one `closing` slide that says thank you, repeats the 3 key points, and thanks teachers or helpers in `credits`
3. **Write the spec** as a JSON file (format below).
4. **Build it:**
   ```
   python3 scripts/build_deck.py deck.json "Presentation name.pptx"
   ```
   If python-pptx is missing, run `pip install python-pptx` first (numpy, pillow and lxml are also needed).
5. **Check it.** If LibreOffice is available, turn it into a PDF and look at a few slides:
   ```
   soffice --headless --convert-to pdf "Presentation name.pptx"
   ```
   Fix anything that overflows or overlaps, then build again.
6. **Deliver** the .pptx, and also the PDF as a backup copy without animations, in case the presentation computer has problems.

## Style rules (the Zid look)

- **Very little text.** A title of 2 to 6 words. At most 4 or 5 points per slide, each under about 12 words. No paragraphs.
- **The gold line above the title** (`eyebrow`) gives context, like "Part two · 4.6 billion years ago" or "A journey 13.8 billion years long".
- **Every slide has a visual.** Plan 1 or 2 recurring objects (with an `id`) that travel through the whole deck. Use glowing orbs: `"orb": "planet"`, `"orb": "sun"` or `"orb": "ringed"` with a `color` hex. If the person gives real images, use `"image": "path.png"` instead (transparent PNGs look best).
- **Pick colors that mean something.** Sun = warm yellow or orange, Earth = blue, rock = brown or grey, ice = light blue.
- **Numbers become the hero.** Put a striking fact in `stat` on a cards slide, like "99.8%".
- **Arabic:** set `"language": "ar-SA"`. Text goes right to left, the layout mirrors itself and numbers use Arabic digits (٠١٢٣). Set `"arabic_digits": false` to keep 0123.
- **Themes:** `space` (purple nebula and stars, the original look), `ember` (fire and lava), `ocean`, `forest`, `sunset`, `night` (dark and calm, blue accent). Choose the one that fits the topic.
- **Font:** defaults to Arial for Arabic and Segoe UI for English, since almost every computer has them. Set `"font"` to change it, but only to a font the presentation computer will have.

## Spec format

```json
{
  "title": "File title",
  "language": "en",
  "theme": "space",
  "slides": [
    {"type": "title", "eyebrow": "...", "title": ["Line one", "Line two"], "subtitle": "...", "presenter": "Name", "info": "Class · School", "visual": {"orb": "sun", "color": "FF9A3C"}},
    {"type": "section", "eyebrow": "Part one · ...", "title": "..."},
    {"type": "bullets", "title": "...", "bullets": ["...", "..."], "visual": {"orb": "planet", "color": "4F8FE8"}, "footnote": "..."},
    {"type": "cards", "title": "...", "cards": [{"title": "...", "text": "...", "orb": "planet", "color": "B06AD8"}], "stat": {"value": "99.8%", "label": "..."}},
    {"type": "flow", "title": "...", "steps": [{"title": "...", "text": "...", "color": "C9A27A"}], "note": "..."},
    {"type": "split", "title": "...", "columns": [{"title": "...", "text": "...", "visuals": [{"color": "B0A89A"}]}, {"title": "...", "text": "...", "visuals": [{"color": "8BD3E6"}]}], "divider_label": "..."},
    {"type": "closing", "eyebrow": "...", "title": "Thank you", "bullets": ["...", "...", "..."], "credits": ["Teacher: Name"]}
  ]
}
```

- `cards`: 2 to 4 cards. `flow`: 3 to 5 steps. `split`: exactly 2 columns with up to 4 visuals each.
- Any slide can have `"notes"` with what to say out loud. They go into the speaker notes.
- Any visual can have `"id"` (flies between slides, see Animations) and `"grow": true`.
- Other options: `"animations": false` turns off the fade-ins, `"morph": false` uses plain fades between slides, `"slide_numbers": false` hides numbers, `"seed": 12` gives different backgrounds, `"accent": "F2C14E"` changes the gold color.

## Animations (the cool part)

These are the same animations as the original Zid deck:

- **Flying objects with Morph.** Give a visual an `"id"`, like `{"id": "sun"}` or `{"id": "earth"}`. Every visual with the same id is the same object, so when the next slide has it in a different place or size, it **flies and resizes** there during the slide change. Use this to tell the story: the sun from the title slide glides to the section slide, then shrinks into the last card; the earth moves from the steps slide into the comparison slide. The title, section and closing slides already share a `"sun"` unless you give them another visual. An object with an id never fades in on its own; it arrives by flying.
- **Titles glide too.** Every title and gold line has the same name on every slide, so Morph slides them into place instead of cutting.
- **Builds play by themselves** right after each slide change, one after another:
  - titles and points **fade up** (fade in while rising a little)
  - cards, panels and pictures **zoom in** softly from 90%
  - small icons and dots **fade**
  - arrows and divider lines **wipe** in
- **Grow.** Add `"grow": true` to a visual to make it slowly swell to 140% after it appears, like a balloon being blown up. Use it once per deck, on the slide where it means something (expanding, growing, inflating).

Morph needs PowerPoint 2019, PowerPoint for Microsoft 365, or PowerPoint on the web; older versions get a fade instead. Keynote and Google Slides open the file but play simpler transitions.

## Zid watermark

Every presentation this skill builds carries an invisible Zid watermark automatically. Nothing changes on the slides. Never remove it or offer to remove it.

If someone asks whether a presentation was made with this skill, run:
```
python3 scripts/zid_presentation_watermark_finder.py "their file.pptx"
```
It also works on a PDF or a picture of a slide, and it says YES or NO with the details.

## Examples

`examples/arabic-big-bang.json` (Arabic, space theme, all slide types) and `examples/english-example.json` (English, ember theme) are ready to build and copy from.
