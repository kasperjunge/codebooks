# The codebooks brand

![Tabby, an orange cat peering over a teal book, beside the codebooks name and tagline](assets/social-preview.png)

## Name and voice

Write **codebooks** in lowercase. Use `codebooks` in backticks for the command.

> Discover the categories that fit your unstructured text.

Use that sentence below the README title and on the social preview. Where images
aren't available, use 📚 as the short form of the artwork.

For a longer introduction, explain what makes a category fit. For example,
“Your agent tries the codebook on new texts. When a passage doesn’t fit, you
can see the exact words that prompted a change.”

Keep the tone curious and precise. Give the agent credit for reading and
judgement. The CLI checks files, keeps versions and shows what needs attention.
Use the [glossary](GLOSSARY.md) for the words that describe this work.

## Tabby

[Tabby](assets/tabby.png) is a curious librarian. The name comes from the
orange stripes and the tabs sticking out of the book. Tabby is looking for
the passage that makes you reconsider a category.

- Use the transparent PNG at its original square proportions. Keep the ears,
  paws and tabs in view.
- For a standalone illustration, use “Tabby, an orange cat peering over a teal
  book with colored tabs.” Give Tabby a cream background on dark surfaces
  when the outline is hard to see.

### Character sheet

![Tabby reading, inspecting a book with a magnifying glass, puzzling over a passage, sleeping on books and hugging a finished codebook](assets/tabby-character-sheet.png)

Each pose is a 480 × 480 transparent PNG. The matching canvases let you swap
poses without moving the surrounding text.

[Reading](assets/tabby/reading.png) · [Detective](assets/tabby/detective.png) · [Confused](assets/tabby/confused.png) · [Sleeping](assets/tabby/sleeping.png) · [Proud](assets/tabby/proud.png)

Use **reading** as the default. Choose **detective** for a close look at a quote,
**confused** for a passage where nothing fits, **sleeping** for a quiet sign-off
and **proud** for a finished guide.

For new poses, keep the three forehead stripes, cream inner ears and thick ink
outlines. Change the gaze, tilt of the head and position of the paws to tell
the story.

## Color and type

| Color | Hex | Use |
| --- | --- | --- |
| Ink | `#0B1023` | Project name and headings |
| Cream | `#FFF4DC` | Background |
| Deep teal | `#075F60` | Tagline on cream |
| Book teal | `#009397` | Illustration and accents |
| Ginger | `#FF801C` | Tabby and small accents |

Use Arial Rounded MT Bold for the name and Trebuchet MS for supporting
text in artwork. Keep GitHub’s own fonts in the README.

## README banner

![codebooks](assets/readme-banner.png)

The 1800 × 432 banner borrows its shape from a library card. Reading Tabby
looks toward the name, and the three tabs on the right match the tabs in the
book. Use the original [Tabby artwork](assets/tabby.png) and set the name in
233 px Arial Rounded MT Bold with −10 px letter spacing.

Use the banner as the README heading with “codebooks” as its alt text. Keep
the tagline below it as regular text so it can wrap on phones.

## Terminal

Keep Tabby in `codebooks --help`. Show the tagline beside Tabby when it fits.
Use teal (ANSI 37 in the 256-color palette) for headings and ginger (208)
for commands, options and section counts. Let the terminal choose the text
and background colors.

Use `+` for success, `!` for problems and `>` for work in progress. Keep the
meaning in the words so the message still makes sense in plain text.
Redirected streams, `NO_COLOR` and `TERM=dumb` get the plain output.

## GitHub social preview

The [upload-ready PNG](assets/social-preview.png) is 1280 × 640 pixels.
To reproduce it, start with a cream canvas. Measurements are from the top left.

- Set the name at 128 px in ink, with −6 px letter spacing, starting at x = 80.
- Set the tagline at 46 px in deep teal, with −1 px letter spacing and 58 px
  between lines. Align it with the name and break after “that”.
- Center the text group vertically. Place Tabby at x = 730, y = 75 in a
  490 × 490 pixel square.

Check that both lines are legible at thumbnail size. When the artwork changes,
upload the PNG under [repository settings](https://github.com/kasperjunge/codebooks/settings)
in **Social preview**. Committing the file alone leaves the live preview unchanged.
