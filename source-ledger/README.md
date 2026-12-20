# source ledger

![source ledger header illustration](../art/sections/source-ledger-readme.webp)

the ledger is the one place where a claim gets its source. every count and every
dated claim on the front page and in the evidence pages points back to a row here.

## columns

- id: short name other pages cite, in brackets, like [src-meetup-count]
- title: plain name for the source
- origin: the full web address a reader can open
- date: the day the row was last checked or recorded, in year-month-day form
- hash: sha256 of id, title, origin, date, status, and claim joined with the pipe character
- status: checked means someone opened the origin on the recorded date; bryan-provided means the fact came from bryan and a public source is still being gathered, see the gaps page
- claim: the short wording other pages may use, kept close to the source

the hirefactory package recomputes each hash and fails when a row changes without
a new hash. linkedin answers automated checks with a wall, so its rows stay in
bryan-provided status until a person opens the page and records the check date.

## how a new row lands

add the row with an empty hash, run the package check, and copy the printed hash
into the row. then cite the id from the page that uses the claim. a claim with no
row does not go on a public page.
