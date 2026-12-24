# ITC Desk: working notes for Claude

Offline single-file tool for GST input tax credit reversal under Rules 42, 43 and 37 of the CGST Rules, 2017. Live at https://g-avinash21.github.io/ITC-Desk/.

## Owner's standing rules (Avinash G, CA Final student, family tax office in Bengaluru)

These apply to every change, whichever Claude model or plan is used.

1. **Accuracy first.** "Accuracy and Automation" is the motto. Never guess a figure; if data is missing, say what is missing.
2. **Cite the law.** Every legal point names its section, rule or notification (e.g. Rule 42 of the CGST Rules, 2017; s.17(5) CGST Act; Notification 17/2025-CT). Income-tax: from tax year 2026-27 cite the Income-tax Act, 2025, with the 1961 section alongside.
3. **Tally is fragile.** Read TallyPrime only in small steps with time limits; never switch the loaded company; nothing may hang or freeze Tally. Safety checks on any push run in the background without asking the user.
4. **Ledgers come from Tally.** Every ledger field is a drop-down of ledgers synced from Tally, never typed by hand.
5. **Bank reconciliation:** the passbook is final. Post what is missing in Tally, never the reverse.
6. **No client data in the repo.** Never commit statements, loan papers, Tally exports or client names. Test files stay outside the repo.
7. **Test before calling it done.** Check the change on real data (the owner tests against his Tally) and run the repo's tests.
8. **Publishing:** tell the owner what changed and wait for a "yes" before pushing. Fix everything found in one go, then publish once; don't ask "should I fix this?" for each item.
9. **Writing style:** plain, simple English. No em dashes in on-screen text. Desktop first (17-24 inch monitors).
10. **Credit line:** keep "Concept by Avinash G" in the app.

## How this repo is laid out

- `index.html`: the public tool (one file, Chrome or Edge).
- `ITC_Desk_office.html`: the office copy, the same tool **plus** the ICAI notes and wink-nlp. The two files differ, so a fix to the tool usually has to be made in **both**. ICAI text stays ICAI's copyright; never put it in `index.html`.
- Version: `VERSION.txt`, the footer line "ITC Desk v1.0.x · Last updated <date>" in both HTML files, and the version line at the top of `README.md`. Bump all of them together.
- `ITC-Desk-Manual.pdf` is the user manual; the Tally link is inside Desk (office-desk repo); no .bat launcher any more, by the owner's order of 24 Dec 2026, so never add one. `ITC assistant.bat` (optional offline AI) is the only .bat left.
- `tests/` are Python + Playwright scripts that open `index.html` in Chromium (`python3 tests/<name>_test.py`). Run the ones that touch what you changed, and `fuzz_invariants.py`.

## Rules for this tool

- Every ledger gets a Rule 42 bucket (T1, T2, T3, T4, C2, Tc) with a written reason; doubtful ones are marked **Check**, never guessed.
- Section 17(5) blocked credits are named clause by clause; reverse-charge services by their nature.
- The office takes no ITC on bank charges, PhonePe, Porter and similar trivial amounts.
- No AI or network calls from the page (there is a test for this).

## After every change

1. Make the same fix in both HTML files where it applies; bump the version everywhere.
2. Run the relevant tests.
3. Tell the owner, wait for "yes", then commit and push.

## Commit identity (who gets the credit)

- Only two identities may appear on a commit, as author, committer or co-author:
  - the owner: `g-avinash21 <357662514+g-avinash21@users.noreply.github.com>`
  - Claude: `Claude <noreply@anthropic.com>`
- Never make up an email. `noreply@users.noreply.github.com` belongs to a stranger on GitHub, who was then listed as a contributor (Dec 2026).
- Before the first commit, run `git config user.email` and check it. The "Commit identity" workflow fails if any other email is pushed.
