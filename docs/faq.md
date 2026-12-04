# FAQ

**Do I need to know how to code?** No. Install the skill and talk to Claude.
The command-line tools are optional.

**Does it work in my language?** Cards can be written in any language Claude
writes well. Set `language` in your profile. A detailed guide exists for
Turkish; guides for more languages are welcome contributions.

**Will importing a corrected deck reset my reviews?** No, as long as the cards
keep their GUIDs, which Cardwright guarantees. `cw simulate` checks it
before you import.

**Can it delete cards or move them to another deck?** An `.apkg` import cannot.
Cardwright tags cards to delete (`cw-delete`) and lists cards to move; both
take a few clicks in Anki's browser.

**Does it send my slides anywhere?** The tools make no network requests.
Claude processes the files you share with it according to your Claude plan and
settings.

**Can I use it without Claude?** The tools can check, deduplicate, package and
export any `cards.json`, including one you write yourself or with another model.
The methodology files are plain Markdown and can guide any writer.

**Does it make image occlusion cards?** Not yet. See the roadmap.

**Is it a medical reference?** No. Cards come from your course material and
inherit its mistakes. Do not use them for patient care.

**Anki says the note type already exists / asks about merging.** Accept the
existing note type. Never rename `Cardwright Basic`/`Cardwright Cloze` or
their fields, or later updates will create duplicates.
