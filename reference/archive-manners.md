# Archive Manners

Most of the records in this toolkit are free because an archive, a library or a group of volunteers pays for them. An AI that asks for a page every second can block the site for everybody. Some archives now ask AI tools to stay out.

## The Rules

1. **Look before you fetch.** Every site can say in `https://SITE/robots.txt` what automated visitors may do. Read it before an AI opens more than one or two pages.
2. **If a site says no to AI, do not send an AI there on its own.** No page fetches and no scripts. Use your own browser, as described below, or open the page yourself and give the AI the image or text.
3. **Never get around a no.** No false browser name, no solved puzzle, no hidden access point, no accepted terms of use on behalf of the person. If a page asks somebody to agree or to prove that they are human, that is the person's decision.
4. **Go slowly.** Follow the waiting time in `robots.txt`. If there is none, wait a few seconds between pages, and open one page at a time.
5. **Take what you need.** Save the page that names your ancestor, not the whole book.
6. **Say where it came from.** Name the archive, the collection, the page and the entry. Many archives also ask for a certain form of words.
7. **Write down what was closed.** "Not searched, the site does not allow it" is different from "searched, nothing found".
8. **Give something back.** Volunteer projects live from corrections, transcriptions and small donations.

## Working In Your Own Browser

This fork treats an AI that works in your browser, signed in as you, on lookups you asked for, as you doing your own work. That is this fork's choice. The original project asks the person to open the pages, and a site may see it that way too. The account is yours, and so is the risk if the site objects.

- Work at a person's pace, one page at a time, on the pages the site shows its visitors.
- No scripted requests, no bulk downloads, no copying of whole collections.
- **On Find a Grave, make sure you are signed in before the AI opens a memorial.** If you are signed out, sign in first.
- You sign in, accept terms and answer human checks. A password manager may fill the sign-in when you approve it.
- If the site refuses a page or shows a warning, stop and tell the person. Do not try another way in. Log it as "not searched", never as "not found".

## What Some Archives Ask For

Checked on 2026-12-24 in the `robots.txt` file of each site. These files change, so look again.

| Site | What the file says |
|---|---|
| Digitalarkivet (Norway) | No AI tools, including assistants that act for a person. Others: 5 seconds between pages |
| Riksarkivet (Sweden) | No Claude tools. Several search addresses are closed to all automated visitors |
| Find a Grave | No AI tools, including assistants that act for a person |
| Newspapers.com | No AI tools, including assistants that act for a person (checked 2026-12-28) |
| Matricula (church registers) | No AI crawlers. Search addresses are closed to all automated visitors |
| Geneteka (Poland) | 120 seconds between pages. Addresses under `/cgi-bin/` are closed to all automated visitors |
| Metryki (Poland) | 60 seconds between pages |
| National Library of Norway | 4 seconds between pages |
| US National Archives, 1950 census | 1 second between pages |

If you would rather open the pages of these sites yourself, let the AI list exactly what to look up, with spellings, years and page numbers. Put the list in `Lookup_Queue.md`.
