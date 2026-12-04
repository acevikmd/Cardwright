# What the checks report

`cw check cards.json` runs `lint`, `sources` and `dupes`. Errors (E) stop
`cw build`; warnings (W) need a decision. A warning you keep should have a
reason you could state in the delivery report.

## lint
| Code | Meaning | Usual fix |
|---|---|---|
| E001 | note has no GUID | `cw ids cards.json` |
| E002 | basic note with empty front or back | fill or remove |
| E003 | cloze syntax in a basic note | make it `"type": "cloze"` |
| E004 | cloze note without a deletion | add `{{c1::...}}` or make it basic |
| E005/E006/E007 | empty cloze, braces inside a cloze, unbalanced braces | rewrite the cloze |
| E010 | deck name has an empty `::` part or stray spaces | fix the deck name |
| E011 | two notes share a GUID | give the newer one a new GUID (remove it, run `cw ids`) |
| E012 | tag empty or containing a space | use one word, e.g. `past-exam` |
| E013/E014 | image used but not listed in `media`, or file missing | add it to `media` / put the file next to cards.json |
| W001 | front has more than one question mark | split, or keep the examinable half |
| W002 | answer longer than `max_answer_chars` | shorten; move a second fact to its own card |
| W003 | answer looks like a list of more than `max_list_items` | keep distinguishing items, or split |
| W004 | the answer is visible in the question | rephrase the question |
| W005 | the question shows another card's answer | rephrase, or merge the two cards |
| W006 | a parenthesis gives away another card's answer | remove the parenthesis |
| W010 | cloze numbers skip (c1, c3) | renumber |
| W011 | more than `max_cloze_numbers` cloze numbers in one note | independent facts → separate notes |
| W020 | no source (only with `require_sources`) | add file/page/quote |
| W030 | tag not in the profile's `allowed_tags` | drop it or add it to the profile |
| W031 | HTML entity in a field | write the plain character |
| W032 | HTML tag that will show as text | remove it (only simple formatting tags work) |

W004–W006 compare words, so they also fire on harmless overlaps ("heart" in
two cards). Judge whether the overlap really answers the other card.

## sources
| Status | Meaning |
|---|---|
| ok | the quote is in the file, on the stated page |
| wrong-page | the quote is in the file but on another page: fix `page` |
| approximate | a close but not exact match: copy the quote exactly, or reconsider the card |
| not-found | the quote is not in the file: the card may not be supported. Find the real wording or drop the card |
| file-missing | the source file cannot be read: check the path (relative to cards.json or `--sources-dir`) |

Image-only pages have no text, so cards from them cannot be verified this
way. Set the `quote` to a label visible in the image if there is one, and
check such cards in the blind check.

## dupes
Lists pairs of cards whose questions are nearly identical (default 85%
similarity), inside the file and against `--against` files, folders or
packages. It finds similar wording, not paraphrases: the review must still
catch the same fact asked in different words.

## simulate (updates)
See `updating.md`. Deliver only when it reports OK.
