# autoresearch-genealogy

**Use AI to research your family history, without letting it make things up.**

AI can search records, read old documents and compare facts faster than any of us. It can also mix up two people with the same name, or state a guess as if it were a fact. This free kit gives you the folders, instructions and checklists to get the first part while guarding against the second.

You do not need to be a programmer. The parts for beginners are ordinary text files that you read, fill in and copy.

**New here? Go straight to [START_HERE.md](START_HERE.md).** It asks what you already have (names, documents, DNA results, an existing tree) and points you to the right first step.

## What You Get

- **A folder for your family research**, ready to fill in: your tree, your open questions, your list of documents and a log of every search.
- **Written instructions for the AI**, called prompts. Each one covers a single job, such as "check that every fact has a source" or "look for this person's immigration records".
- **Checklists for you**, so you can judge what the AI brings back before you accept it.
- **Guides to archives around the world**: what each one holds, what is free, and what the AI can reach without you.

## What It Looks Like In Practice

This example is fictional and comes from the kit's own [practice files](walkthroughs/first-run.md).

You have a great-grandfather, Samuel Reed. One record says he was born in 1904 and another says 1905. You do not know who his parents were. You ask the AI to look.

| What happened | What a careless tool might do | What this kit asks for |
|---|---|---|
| Two birth years disagree | Pick one and move on | Keep both, and record the conflict as an open question |
| A weak clue suggests possible parents | Add them to your tree | Save them as a lead, clearly marked as unproven |
| A search finds nothing | Say nothing | Write down what was searched, so nobody repeats it |
| A living relative appears in the tree | Search the web for them | Skip them |

**The goal is not the biggest tree. It is a tree you can trust.**

## What You Need

- **What you already know about your family**, even if it is patchy.
- **Something to open text files with.** Notepad or TextEdit will do. [Obsidian](https://obsidian.md) is a nicer free option, but [you do not need it](guides/no-obsidian-setup.md).
- **An AI assistant.** The kit was built for Claude Code, which can read and edit the files in your folder. You can use it in the [Claude desktop app](https://claude.com/download), under the **Code** tab, without typing commands in a terminal. It needs a paid Claude plan. Other AI tools work too: if yours cannot open files, you copy and paste instead.

The kit itself is free. Some record websites charge for access, and the archive guides say which.

## Get Started

1. **Download the kit.** On this page, choose **Code**, then **Download ZIP**, and unzip it. [Download And Start](guides/download-and-start.md) walks you through it.
2. **Make your own copy of the starter folder.** Copy `vault-template`, rename the copy `Genealogy`, and put it somewhere easy to find.
3. **Write down what you know** in `Family_Tree.md`. Mark anyone who is or might be alive as `Living`, and leave out their exact birth date.
4. **Read [Privacy Mode](guides/privacy-mode.md)** before you share anything with an AI tool.
5. **Run a checking prompt first.** [Source Citation Audit](prompts/05-source-citation-audit.md) shows which facts have no source. [Cross-Reference Audit](prompts/02-cross-reference-audit.md) finds facts that disagree.
6. **Review the results** with the matching [review card](review-cards/05-source-citation-audit.md). Only then think about searching for new ancestors.

Take your time. The [First Week Checklist](checklists/first-week-checklist.md) spreads this over several days, and [Getting Started](workflows/getting-started.md) has the full walkthrough.

### How To Run A Prompt

Open your `Genealogy` folder in your AI tool. Open the prompt file, copy all of its text, and paste it into the chat. Then add a message like this:

```text
Use the folder I have open as my vault. Before you start, ask me for anything
shown in [SQUARE BRACKETS]. Do not search for living people. When you finish,
tell me what you changed and what you are unsure about.
```

### Want To Practice First?

The [First Run Walkthrough](walkthroughs/first-run.md) takes about 30 minutes and uses a made-up family, so nothing private is involved.

## Find Your Path

| If you have... | Start with |
|---|---|
| Only names and family stories | [Beginner Pack](guides/bundles/beginner-pack.md) |
| A box of documents or photos | [Scan Your Documents](checklists/scan-your-documents.md), then the [Document Pack](guides/bundles/document-pack.md) |
| Relatives who remember things | [Interview A Relative](checklists/interview-a-relative.md) |
| A family tree already | [Verification Pack](guides/bundles/verification-pack.md) |
| DNA results | [DNA Pack](guides/bundles/dna-pack.md) |
| Something the AI told you | [Verify An AI Finding](checklists/verify-an-ai-finding.md) |
| A tree you want to share | [Share Safely](checklists/share-safely.md) |
| No idea what to do next | [Prompt Picker](guides/prompt-picker.md) |

## Words You Will See

| Word | What it means here |
|---|---|
| **Vault** | Your private folder of family research files |
| **Prompt** | Written instructions you give the AI for one job |
| **Placeholder** | Text in square brackets, such as `[SURNAME]`, that you replace with your own details |
| **Source** | Where a fact came from, such as a birth certificate or a census page |
| **Negative result** | A search that found nothing, written down so it is not repeated |
| **Markdown** | Plain text with simple formatting marks. The file names end in `.md` |
| **GEDCOM** | The standard file format for moving a family tree between programs |
| **Repository** | This collection of files on GitHub |

Genealogy terms are in the [Glossary](reference/glossary.md).

## How It Keeps The AI Honest

Every claim gets a grade, so a guess never looks like a fact:

| In plain words | Label in the files | What it means |
|---|---|---|
| Trust this | Strong Signal | A strong record supports it, or independent sources agree |
| Use carefully | Moderate Signal | The source is useful, but the claim needs more support |
| Lead only | Speculative | Somewhere to look next, not a fact |

The prompts also tell the AI to name its sources, check its work after each round, and record what it could not find. These rules reduce mistakes. They do not remove them, so **you make the final call**.

Short reads: [Why AI Can Be Wrong](guides/plain-language/why-ai-can-be-wrong.md), [Evidence Vs Clues](guides/plain-language/evidence-vs-clues.md), [What Counts As Proof](guides/plain-language/what-counts-as-proof.md), [Source Grades](guides/plain-language/source-grades.md).

## Protecting Living People

This kit does not upload your vault anywhere. But **anything you give an AI tool, including files it opens for you, is sent to the company that runs it.** So before you start:

- Mark living and possibly living people clearly.
- Leave out their exact birth dates, addresses, phone numbers and emails.
- Do not upload DNA match details without consent.

The research prompts tell the AI to skip living people, but that only works if they are marked. [Privacy Mode](guides/privacy-mode.md) has the full checklist.

## Common Questions

**Will this build my family tree for me?**
No. It helps you find records, organize them and spot mistakes. You decide what belongs in the tree.

**Can the AI use sites such as Ancestry or FamilySearch?**
Not by itself, because they need a login. Some advanced prompts work through a browser where you have already signed in. Nothing should be added to a public tree without your approval.

**Can AI read old handwriting?**
Often, but not always, and it can misread with confidence. Check the reading against the picture of the page.

**Can DNA prove who my ancestor was?**
Usually not by itself. It points to a branch worth researching. See [DNA Interpretation Guardrails](reference/dna-interpretation-guardrails.md).

**What if I get stuck?**
Try the [Prompt Picker](guides/prompt-picker.md), or read [Common Pitfalls](reference/common-pitfalls.md).

## The Prompts

There are 29 autoresearch prompts. "Autoresearch" means the AI works in rounds: search, check, record, repeat. Each prompt says what to fill in, what the goal is and what the AI must not do. Each one has a matching [review card](review-cards/) for you to use afterwards.

**Check what you have. Start here.**

| Prompt | What it does |
|---|---|
| [02 Cross-Reference Audit](prompts/02-cross-reference-audit.md) | Finds facts in your tree and documents that disagree |
| [05 Source Citation Audit](prompts/05-source-citation-audit.md) | Finds people and claims that need better sources |
| [06 Unresolved Persons](prompts/06-unresolved-persons.md) | Works out who the unknown people in your documents were |
| [07 Timeline Gap Analysis](prompts/07-timeline-gap-analysis.md) | Finds life events where a record should exist but is missing |
| [04 GEDCOM Completeness](prompts/04-gedcom-completeness.md) | Checks that your exported tree matches your notes |

**Search for more**

| Prompt | What it does |
|---|---|
| [01 Tree Expansion](prompts/01-tree-expansion.md) | Looks for new relatives of deceased ancestors, with sources |
| [03 Find a Grave Sweep](prompts/03-findagrave-sweep.md) | Looks for burial and memorial pages |
| [08 Open Question Resolution](prompts/08-open-question-resolution.md) | Works through your list of unanswered questions |
| [09 Local History Extraction](prompts/09-bygdebok-extraction.md) | Pulls family details from digitized local history books |
| [10 Colonial Records Search](prompts/10-colonial-records-search.md) | Searches American records from before 1800 |
| [11 Immigration Search](prompts/11-immigration-search.md) | Looks for passenger lists and citizenship papers |
| [12 DNA Chromosome Analysis](prompts/12-dna-chromosome-analysis.md) | Turns DNA segment data into leads |
| [13 Image Archive Deep Dive](prompts/13-image-archive-deep-dive.md) | Reads scanned records that have no searchable index |
| [14 Military Service Records Sweep](prompts/14-military-records-sweep.md) | Looks for service records in the US National Archives databases |
| [15 Weakest Link Audit](prompts/15-weakest-link-audit.md) | Settles the uncertain step that the most ancestors depend on |
| [16 Same Name Separation](prompts/16-same-name-separation.md) | Decides whether one name is one person or two |
| [17 Blind Record Check](prompts/17-blind-record-check.md) | Has a fresh reader test your best records without knowing the answer |
| [18 Sibling Sweep](prompts/18-sibling-sweep.md) | Breaks a dead end using the records of brothers and sisters |
| [19 Family Stories Intake](prompts/19-family-stories-intake.md) | Turns a family conversation into clues that can be checked |
| [20 Life Story](prompts/20-life-story.md) | Writes two pages about one ancestor for the family to read |
| [1004 Creative Vault Review](prompts/1004-creative-vault-review.md) | Takes a fresh look at a tree you thought was finished |
| [1009 Person Research Sweep](prompts/1009-person-research-sweep.md) | Researches one person everywhere possible and writes their life story |

**Work with FamilySearch. Needs a free account and a signed-in browser.**

| Prompt | What it does |
|---|---|
| [1001 FamilySearch Tree Contribution](prompts/1001-familysearch-tree-contribution.md) | Prepares additions to the shared tree, each needing your approval |
| [1002 Edge Verification](prompts/1002-edge-verification.md) | Checks your parent and spouse links against FamilySearch |
| [1003 FamilySearch Source Harvest](prompts/1003-fs-source-harvest.md) | Copies source references from FamilySearch into your notes |

**Run regular research sessions. For large vaults that use the scripts.**

| Prompt | What it does |
|---|---|
| [1005 Session Start](prompts/1005-session-start.md) | Checks the state of the vault and lists decisions for you |
| [1006 Research Iterations](prompts/1006-research-iterations.md) | Does the research: open questions, biographies, then new work |
| [1007 Session Review](prompts/1007-session-review.md) | Checks what was claimed against what actually changed |
| [1008 Session Close](prompts/1008-session-close.md) | Files the results and sets up the next session |

Prompts below 1000 use the original project's numbers. This fork's own prompts start at 1001. The [prompt guide](prompts/README.md) explains how to run and adjust them.

## Everything Else In The Kit

- **[Starter folder](vault-template/)**: 21 files to copy and fill in, including templates for people, certificates, postcards and letters.
- **[Archive guides](archives/README.md)**: 29 country and region-specific guides.
  - **Europe**: Ireland, England and Wales, Scotland, France, Italy, Spain and Portugal, Germany, Netherlands, Austria, Switzerland, Hungary, Romania, Norway, Sweden, Poland, Russia and Ukraine.
  - **Americas**: United States (colonial, immigration, census, vital records, newspapers, military), African American, Canada, Brazil, Mexico and Latin America.
  - **Elsewhere**: Australia and New Zealand, the Upper Rhine border region, and Jewish genealogy across countries.
- **[How-to guides](workflows/)**: 13 step-by-step guides. Beginners will want [document triage](workflows/document-triage.md), [reading scanned text](workflows/ocr-pipeline.md), [oral history](workflows/oral-history-protocol.md) and [settling disagreements](workflows/discrepancy-resolution.md). Several others cover large vaults.
- **[Reference](reference/)**: 12 methodology documents, including [naming customs](reference/naming-conventions.md), [ranking sources](reference/source-hierarchy.md) and [what AI can and cannot do](reference/what-ai-can-and-cannot-do.md).
- **[Examples](examples/README.md)**: 5 anonymized worked examples.
- **[Checklists](checklists/)** and **[beginner guides](guides/)**, most of them linked above.

---

# For Technical Readers

You can ignore everything below if you only want to research your family.

## About This Fork

This is [ddelmoli/autoresearch-genealogy](https://github.com/ddelmoli/autoresearch-genealogy), a fork of [mattprusak/autoresearch-genealogy](https://github.com/mattprusak/autoresearch-genealogy). Matt Prusak created the original method, vault template and most of the beginner material, drawn from a research project of 105 files spanning 9 generations. This fork has continued independently.

**Upstream provides a method. This fork adds tools that check whether a vault follows it**, plus prompts 1001 to 1009 for FamilySearch work and repeatable research sessions.

| Addition | What it does |
|---|---|
| **Person records** | `person_store.py` reads and writes people whether a vault keeps one file per person (the default) or many people per family file. `convert_person_model.py` moves between the two. |
| **Dates** | `gdate.py` handles [GEDCOM 7](https://gedcom.io/specifications/FamilySearchGEDCOMv7.html) dates, including approximate dates, ranges and older calendars. |
| **Audits** | Checks for duplicate or missing ids, contradictory dates, broken family links, facts credited to the wrong person, and thin sourcing. |
| **Scan checks** | `artifact_check.py` finds saved "scans" that are really error messages. `scan_log.py` records each register page as it is read and lists the gaps before you call a search negative. |
| **Research sessions** | `session_plan.py`, `question_drain.py` and `bio_slice.py` choose the work and record what came of it. `session_close.py` files the session. |
| **Privacy checks** | Living people's details in a vault, and private names or record ids in this repository. |
| **Session visualizer** | A local web page that shows a session in plain English as it runs. See the [visualizer guide](workflows/visualizer-session.md). |
| **Claude Code skills** | Five skills in `.claude/skills/`: running sessions, writing person entries, harvesting sources, reading audits and checking website logins. |
| **Tests** | More than 100 test files. GitHub runs the repository validator and every Python test on each push and pull request. |

Two principles shaped the code:

- **Measure before changing a parser.** Changes to how dates and vitals are read are compared against a full real vault, and must lose nothing.
- **A check must not cause the defect it reports.** Checks that judge human writing only advise. Those that block a commit are kept to contradictions a program can settle.

Design notes for the original project are in [spec/](spec/). The current working rules are in [CLAUDE.method.md](CLAUDE.method.md), and the history behind them is in [CLAUDE.method.cases.md](CLAUDE.method.cases.md).

## Setup With Git

```bash
git clone https://github.com/ddelmoli/autoresearch-genealogy.git
cd autoresearch-genealogy
./scripts/install-hooks
```

Run `install-hooks` once per clone, because Git does not let a repository switch on its own hooks. It turns on:

- **A privacy check before each commit.** It blocks private names on your own list, and record ids such as a FamilySearch person id, which identifies someone even without a name. Put your private terms in `.private/anonymization-denylist.txt`, which Git ignores. Without that file the name check cannot run, and the hook warns you.
- **A guard for Claude Code** that refuses commands likely to destroy vault files.

Keep your vault out of this repository. Folders named `vault/` or `vault-<name>/` are ignored by Git for that reason.

## Running The Scripts

The scripts need Python 3.10 or newer. They use only the standard library, plus optional PyYAML. [uv](https://docs.astral.sh/uv/) manages the environment (on a Mac with Homebrew, `brew install uv`).

```bash
uv sync
```

Every vault script must be told which vault to use. There is no default.

```bash
export AUTORESEARCH_VAULT=~/vaults/my-family
uv run scripts/gen_person_index.py --integrity
```

Add a dependency with `uv add <package>` and commit the updated lockfile. `.venv/` is specific to each machine and is not committed. Keep the checkout out of synced folders such as OneDrive or iCloud.

## Why It Works This Way

Software has a compiler to say when something is wrong. Genealogy does not. Sources disagree, spellings drift, and two different names can belong to one person. The approach borrows Andrej Karpathy's autoresearch idea, in which an AI changes something, tests it, keeps or discards it, and repeats. Here the test is comparison across independent sources. [Why Autoresearch For Genealogy](reference/why-autoresearch-for-genealogy.md) makes the full case.

## Contributing

Prompts, workflows, archive guides and corrections are welcome as pull requests to this fork. Fixes that do not depend on this fork's tools are worth sending [upstream](https://github.com/mattprusak/autoresearch-genealogy) too.

**Never include real family data or real record ids**, even in an example. Run both checks before you open a pull request:

```bash
scripts/validate-repo
scripts/privacy-audit-repo
```

See [CONTRIBUTING.md](CONTRIBUTING.md) for the full rules.

## License

MIT. See [LICENSE](LICENSE).
