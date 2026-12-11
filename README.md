# ITC Desk

**Version 1.0.5 · Last updated 2 December 2026**

An offline working tool for GST input tax credit reversal under **Rules 42, 43 and 37 of the CGST Rules, 2017**. It reads TallyPrime exports, or GSTR-2B from the GST portal for clients on other software, puts each purchase ledger in a Rule 42 bucket with a reason, and works out the reversal for GSTR-3B Table 4(B)(1).

It is one HTML file. Open it in Chrome or Edge: nothing to install, and no data leaves the computer.

## What it does

- **Imports TallyPrime exports** (Excel or ASCII): GSTR-3B in Nature View, the reverse-charge voucher register and the columnar purchase register. Client, GSTIN and month are read from the files; unrelated files are refused.
- **Not on Tally?** Drop GSTR-2B from the GST portal (Excel or JSON: B2B, credit and debit notes, ISD and imports; ITC marked not available is kept out) and type the GSTR-3B 3.1 sales. Each supplier is one line, and the bucket chosen is remembered for that client next month. Or fill the Excel template from any software's purchase register (Busy, Marg, Zoho Books, Excel).
- **Buckets every ledger** (T1, T2, T3, T4, C2, Tc) with a written reason. Doubtful ones are marked **Check**. Section 17(5) items are recognised clause by clause, and reverse-charge services by their nature.
- **Evidence from the vouchers, read on its own (v1.0.14)**: every time Tally is read, monthly or full year, for any client (trader, service business, manufacturer; item invoices or accounting invoices), ITC Desk links each freight, loading or hamali bill to the purchase it carried (same bill, purchase bill number, vehicle number in the narration, or same supplier within days) and places it with those goods: sold only with GST (T4), only without GST (T2), or both (stays C2). Bills it cannot link stay common credit. Narrations that point to personal use, gifts, building works, vehicles or food, and GST charged by a supplier Tally shows as unregistered or under composition, become questions, never changes.
- **ITC_Desk_office.html**: the office copy, same as index.html plus the ICAI notes (wording from ICAI's GST study material and handbooks, shown in simple English beside each ledger) and wink-nlp, which reads that text offline. ICAI's text remains ICAI's copyright and is included only as reference for the notes.
- **v1.0.15, from studying real books of eight clients**: a purchase at a GST rate the business also sells at ("Gst Purchase @ 5%" and "Gst Sales @ 5%") is treated as stock (T4), not as an expense; freight bills are also linked by the supplier named in the narration ("ravi bill no-14"); the freight check is indexed, so a month of 10,000 purchases and 3,000 freight bills takes under a tenth of a second.
- **v1.0.21**: the full-year PDF is bill-wise: credit by bucket month by month from the bills, checked against T in the working; Schedule A (credit reversed in full, T1, T2, T3), Schedule B (common credit, ledger by month), Schedule C (capital goods, Rule 43), Schedule D (bills not counted: not in GSTR-2B or past section 16(4)); and the bill register month by month with subtotals. A single month is no longer printed as a year. The Excel export has no study-material reference column.
- **v1.0.20**: TCS under the Income-tax Act collected on sales bills is left out of 3.1 turnover (corrigendum dated 07-03-2019 to Circular No. 76/50/2018-GST) and shown in a note. **Print is now Save as PDF**: the working paper is written straight to a PDF file with pdfmake (embedded, MIT; works offline), black and white on A4; for a full year it opens with the Rule 42(2) figure for the year, then the month-wise tables, ledgers and bills on landscape pages, with no interest, penalty or study-material references; the file is named after the client and period. Turnover from the vouchers now also reads Tally's ledger setting *Include in assessable value* (a charge set to GST counts with the bill; *Not applicable* is left out) and the taxability on the stock item masters, with its history by date, to split bills that charge GST on only part of the goods; the masters are used only where the GST on the bill bears the split out.
- **v1.0.19, turnover from the sales vouchers (Auto, monthly and full year)**: freight, hamali, packing and other charges billed on a sales bill through an expense or income ledger are left out of 3.1, as Tally's GSTR-3B leaves them out, and listed in a Check note with the amounts to add if they are reported (section 15(2)(c) and 8(a) of the CGST Act); they stay in 3.1(a) when GST was charged on them. On a bill that charges GST on only part of its goods, the taxable part is the one group of items whose GST is a rate in force; items that cannot be settled that way are listed to check. Tested on a trader's FY 2022-23 books: April now equals the GSTR-3B filed, to the paisa.
- **ITC Desk study.bat**: reads clients' books from TallyPrime (read-only), checks what can make ITC Desk go wrong against Tally's own ledger totals and voucher counts, hides client and party names, GSTINs, PANs, phone numbers, e-mails and addresses, and saves one zip per client to send for improving ITC Desk. If the names cannot be hidden, it saves nothing.
- **Proved, Presumed, Chosen or Ask** beside every ledger, and one short list of questions for the client above the ledgers. Each answer is remembered for that client. The Excel working and the printed working paper carry a **Basis of working**: how much credit was decided from Tally's records, by a rule of law, by your answers, and what is still open.
- **Rule 42 and 43** for a single period and month by month for the year, including the second proviso to Rule 42(1)(i) (a month without sales uses the last month that had sales) and the Rule 42(2) annual true-up.
- **Rule 37**: bills unpaid after 180 days, from Tally's Overdue Payables or Outstandings > Payables (Excel or XML). That export has no GST, so ITC is never guessed: each bill's ITC is typed, set from one rate, or read from the purchase voucher in Auto mode.
- **Section 16(4) time limit**: bills older than the limit (30 November after their financial year) are kept out of T and shown in Table 4(D)(2); bills in their last month get a warning.
- **Whole year (for notices and the Rule 42(2) true-up)**: import a year's files and choose Full Year; the year's required reversal is set against what GSTR-3B reversed, with interest from 1 April after the year, and the reverse-charge credit that Rule 42 actually reverses.
- **Rule 43 catch-up**: for capital goods whose monthly Te was never reversed, the missed reversal for each earlier month of the 60, with interest from each due date.
- **Interest and penalty** estimates (sections 50, 73, 74 and 74A by financial year).
- **Checks**: GSTIN check digit, ITC against GSTR-3B Table 4(A), Nature View against Return View, sales that may be untaxed in 3.1(a).
- **GSTR-3B Table 4 as on the portal**: 4(A)(1) to (5), 4(B)(1) and (2), 4(C) and 4(D), by IGST, CGST, SGST and Cess, filled from the bills (reverse charge in 4(A)(3), imports in 4(A)(1), ISD in 4(A)(4)), with the GSTR-9 Table 7 split of the reversal.
- **Tally journals that land in 4(B)(1)**: the XML carries the Stat Adjustment (GST, Reversal of Input Tax Credit, with Rule 42(1)(m), Rule 43(1)(h) or Ineligible Credit), and the rate and taxable value of every tax line. CGST and SGST are always equal, with any paisa difference on an editable Round Off line, so Tally does not list the journal under Uncertain Transactions. Ledger names and the GST registration are editable to match your Tally, rate-wise or one per tax, and remembered for each client.
- **Output**: Excel working with live formulas (bills with the supplier invoice number, ledgers, working, month-wise and true-up), a printable A4 working paper, the journal entries and Tally XML.
- **The rule in simple words**: beside each bucket's reason, a plain explanation for office staff (what the rule says, an example, and what ITC Desk does), with the ICAI study material or GST handbook named as the source.
- **RCM guide tab, with Guru**: type a bill in plain words ("rent paid to unregistered landlord for godown", "audit fees", "lorry freight with LR") and Guru, the built-in helper, picks the reverse charge case, asks only the questions that matter and answers in two steps: is GST payable at all, then who pays it, with what to mark in Tally and the notification. Guru works offline from the rules built into ITC Desk; when a bill is not covered, it says so instead of guessing. The full list of reverse charge cases (26, searchable) opens with one click.
- **Guru, on every tab (hidden until you call it)**: click **Ask Guru** at the top right, or press **Alt+G**. Guru keeps track of the month's working while hidden and, when opened, tells you the next step, explains the reversal figure line by line, lists the ledgers to check, suggests reasons for a difference from Tally (debit notes, other months, credit already reversed), and answers "is this bill reverse charge?". Every reverse charge answer shows how to enter it in TallyPrime and report it in GSTR-3B (forward charge: Table 4(A)(5); reverse charge: 3.1(d) paid in cash and 4(A)(3); exempt: Table 5). Text only. Guru answers from ITC Desk's own figures and built-in rules; if ITC assistant.bat is running, the small model on your PC can answer other questions too, marked as such. Nothing goes online.
- **Reverse charge on payments follows Tally's GSTR-3B**: reverse charge marked on Payment vouchers is counted as credit, as Tally usually counts it. When Tally's GSTR-3B is dropped in (step 5) and its Table 4(A)(3) is short by exactly the tax of some payments without party GST details, ITC Desk drops those to match Tally and names them in the ledger summary (not counted, why, what to fix). Checked on a client's September (47 such payments, all counted by Tally) and October (one left out by Tally) returns: ITC Desk matches Tally's 4(A)(3) in both.
- **Flags likely reverse charge mistakes**: a ledger such as "Accounting Charges RCM" marked reverse charge in Tally is shown with a Check note (accounting, audit and consultancy fees are forward charge; only an advocate's legal fees are reverse charge). The working itself is not changed.
- **Wrong-ledger check on T4**: on a ledger in T4 (goods for resale), bills from suppliers whose names point to services or supplies (telecom, meal vouchers, bank and payment charges, couriers, packing material, stationery, cleaning) are listed with invoice number and ITC in a Check note. Whole-word matching, one typo forgiven in longer words, so short names such as JIO match only exactly.
- **Launcher installs itself once**: double-click the downloaded ITC Desk.bat one time. It copies itself to a fixed folder (%LOCALAPPDATA%\ITC Desk), makes a Desktop icon "ITC Desk", starts the Tally link with Windows (hidden, no window), and moves its downloaded copies (ITC Desk.bat, ITC Desk (4).bat ...) to the Recycle Bin. After that, open ITC Desk from the Desktop icon; a newer ITC_Desk.html saved in Downloads is picked up by itself. ITC Desk itself (the HTML file) works fully offline without the launcher; only Auto mode needs it, because a browser page cannot read TallyPrime directly.
- **Desk cleanup.bat**: one double-click clears old launcher copies (ITC Desk.bat, ITC Desk (4).bat, office (5).bat, GSTR-9 Desk and Tally / Office Desk launchers) from Downloads, Desktop and Documents into the Recycle Bin, and removes them from Windows startup (Startup folder, registry Run, scheduled tasks). It lists what it found and changes nothing until you type Y.
- **Whole year from Tally, for a notice**: monthly work stays on the Auto tab. For a notice, open the Full year tab, choose the Financial year at the top and click Read whole year from Tally (one company ticked on the Auto tab). ITC Desk reads the twelve months one after another, exactly as single months, and puts them together: all bills, each month's turnover and ITC in the month-wise table, the year's E ÷ F, and the reversal already filed from each month's GSTR-3B. Works for any year from FY 2021-22; law that changed over the years is applied by date (GTA small consignments exempt only before 18-07-2022; reverse charge on commercial rent from 10-10-2024; sections 73/74 or 74A by year).
- **Ledger coach (optional, off by default; tick "Coach" above the ledger summary)**: a Coach button on every ledger asks a few plain questions (what the ledger is for, does the client own the premises, what it is used for, and the reverse charge questions for that kind of expense). It suggests the Rule 42 bucket and whether reverse charge is due, says where Tally differs, teaches the rule in one line with its source, and remembers the answers for the client. Nothing changes until "Use this bucket" is clicked. Works in Auto and file mode. Facts Tally already holds (the supplier's GSTIN) fill the matching answers, marked "Filled from Tally". Saved answers that disagree with Tally (for example reverse charge marked where none is due) show as a Coach note in the ledger summary. Optional switch: "Apply saved coach answers automatically" applies saved answers whenever a month is read; off by default.
- **Reverse charge on freight, was it due?**: freight, lorry and hamali lines marked reverse charge get a Check note listing when no GST was due at all (no consignment note: entry 18; GTA carrying farm produce, food grains, milk or salt, or small consignments up to ₹ 1,500 / ₹ 750: entry 21; hamali for agricultural produce: entry 54(e), Notification 12/2017-CT(Rate)). A note only; nothing changes until Tally is corrected.
- **Tally setup warning**: a ledger that looks like a trading purchase ledger (Purchase, Goods, Trading, or a GST rate in its name) with bills marked "Ineligible ITC" is shown in red, with the two steps to fix it in TallyPrime, because Tally would reverse the whole credit.
- **Find a bill**: search the Bills table by supplier, invoice number or voucher number (one typo forgiven).
- **Banks, same PAN**: in Bank mode, credit on supplies from the bank's own registrations with the same PAN (Tsp) is not cut by 50% (second proviso to section 17(4)).
- **Finalise and seal**: locks the month's working and stamps it with a SHA-256 fingerprint of the client, GSTIN, period, taxpayer type and key figures (to the paisa). A bar shows whether the figures still match; the seal prints on the working paper and is kept in Save backup. Reopen unlocks it and keeps the old seal in the history.
- **Positions ITC Desk takes** (Notes tab): bank capital goods, the 5% D2, capital goods moving from taxable to common use, and when Rule 37 interest starts, each with its rule.
- **ICAI's own words for each ledger (office copy)**: beside each ledger, one or two sentences from the ICAI study material or GST handbooks, picked for that ledger's situation (its bucket, items sold without GST, reverse charge, the blocked clause), with the publication named (no page numbers). The GST terms stay exactly as ICAI writes them; only the legal English around them is made plain ("in respect of" becomes "on", citations in brackets are dropped), each GST term used gets a one-line meaning below, and ICAI's exact words are one click away. wink-nlp, packed inside the office copy, splits and matches the sentences and finds the GST terms offline.
- **ITC Desk data fetch.bat**: double-click, pick the company and type the year; it reads that company's ledgers and the year's vouchers from TallyPrime (read-only, four days at a time) and saves them in one zip on the Desktop, to send for checking.
- **Reverse charge kept outside Tally's GST features**: expense ledgers named "... RCM" (or "reverse charge") paid through Payment or Journal vouchers with no GST lines are found, their credit worked out at the usual rate (5% for transport by a GTA, 18% for the rest) as common credit, and marked Check against GSTR-3B Table 4(A)(3).
- **Mixed sales bills**: where Tally stores no taxability on sales lines, a bill charging GST on only part of its goods is split by how each item is sold elsewhere (only without GST = exempt), so the exempt share comes close to the filed GSTR-3B.
- **Every voucher accounted for**: before reading a month, ITC Desk asks Tally how many vouchers each date has, reads them in batches of at most 1,500 (the method of [tally-database-loader](https://github.com/dhananjay1405/tally-database-loader)), and checks date by date that every voucher Tally counts was received. A shortfall is named by date in the month's notes. If Tally does not answer the count, the month is read four days at a time as before.
- **Check Tally**: on the Auto tab, runs each request ITC Desk makes, one at a time, on the loaded companies, checks after each that Tally still answers, and saves a report (names of companies, ledgers, parties and items replaced by labels) to send for a fix.
- **Whole year without freezing Tally**: every voucher request carries its own dates (SVFROMDATE/SVTODATE), so Tally reads only those days and the year chosen in ITC Desk applies whatever period is open in Tally. The ledger list is read once for the year; capital goods and the 180-day search run once (with March), month by month, the 180-day search starting from the oldest unpaid bill. If Tally runs out of time, nothing more is sent until it answers again, and the slow days are read one at a time (never the whole month at once). If the read stops part-way, the next read carries on from the month that failed instead of starting again from April. For a whole year, Tally's own GSTR-3B report (the heaviest report in Tally) is not asked for: turnover comes from the sales vouchers item by item, and the books check runs once, with March. While waiting for Tally, the progress ring names the last request Tally was sent.
- **Offline private mode badge**: under Ask Guru, a badge shows "Offline private mode: on" while everything stays on this PC (the Tally link and Ask Guru's model). If Ask Guru's address is changed to another computer, the badge turns red and nothing is sent there until you allow that address once.
- **Data kept safe**: the browser is asked not to clear ITC Desk's saved data, and sealing a month saves a backup file at once.
- **Self-test**: press F12 and type `ITCDeskTests.run()` in the console. 28 fixed cases from ICAI illustrations and the rules (Rule 42, Rule 43, Rule 37, Regular and Bank mode); the page's own figures are put back afterwards.

## How to use

A step bar at the top of every tab shows the month's path and what to do next: **Auto** (or **Import** for files) > **Review ledgers** > **Single period** > **Capital goods** > **Post in Tally**. Choose *TallyPrime (Auto)* or *Files (Manual)* in it; steps not needed this month are struck out with the reason.

1. Download `index.html` and open it in Chrome or Edge.
2. In TallyPrime, export for one month, as Excel:
   - **GSTR-3B, Nature View**: Gateway of Tally > Display More Reports > GST Reports > GSTR-3B, Alt+F2 for the month, switch to Nature View, Alt+E > Export.
   - **Reverse-charge voucher register**: in GSTR-3B (Return View), open 3.1(d) and export.
   - **Purchase register, columnar**: Display More Reports > Account Books > Purchase Register, columnar view, export.
3. Drop the three files on the Import tab. Read the notes, settle every ledger marked **Check**, and open **Single period** for the reversal.
   Not on Tally: drop GSTR-2B instead (gst.gov.in > Returns Dashboard > month > GSTR-2B > View > Download Excel) and type Table 3.1 of GSTR-3B in the turnover boxes, or use **Download template**.
4. On the **Vouchers** tab, type the ledger names and GST registration as in Tally, click **Download Tally XML**, and import it in Tally (Alt+O > Import > Transactions). Check GSTR-3B Table 4(B)(1) afterwards.
5. **Save backup** keeps a client's work as a file; the page itself starts empty every time it is opened.

## Auto mode (from TallyPrime, test version)

The **Auto** tab reads straight from TallyPrime and works out every loaded company in one batch, then stops for review. Nothing is posted to Tally.

1. In each TallyPrime window: F1 > Settings > Connectivity > Client/Server configuration: TallyPrime is acting as **Both**, Port **9000** (a second window 9001, and so on).
2. Load the companies (F3, Spacebar to select several). Only loaded companies can be read.
3. Open ITC Desk by double-clicking `ITC Desk.bat` (keep it in the same folder as the HTML file). It opens the page and starts the Tally link in the background, with no extra window. It uses Windows PowerShell, installs nothing, listens only on this computer, and refuses any request that would change Tally. The Auto tab shows which Tally windows and companies are connected, and a "Stop link" button switches the link off.
   The first time, it offers to start the link whenever Windows starts, so Auto mode always finds it.
4. ITC Desk opens on the Auto tab. Follow its numbered steps: 1 choose the month (asked every time, never assumed), 2 Find Tally, 3 tick the companies, 4 Work out selected, 5 Check with Tally's GSTR-3B before filing, 6 review each company. A progress bar shows each company and each step. Open each result to review it like a normal import.

What Auto does for each company, and how it checks itself:

- **Purchases and credit** from the vouchers; reverse charge credit worked out from each reverse-charge line at the rate Tally stores on it; round-off lines get no tax.
- **Turnover item by item**, from the taxability Tally stores on each stock item. Exempt items sold on invoices that also charge GST are counted as exempt, as Rule 42 requires; Tally's own GSTR-3B counts them in 3.1(a).
- **Section 17(3)** items (reverse charge, securities, land, duty credit scrips) are found from the ledgers and kept out of turnover as the law requires.
- **Capital goods (Rule 43)**: assets bought with credit in the last 60 months are found and added to the Capital goods register.
- **Rule 37**: bills of this month's suppliers unpaid after 180 days, with the ITC from each purchase voucher.
- **Ledger names read from Tally**: the journal uses your own GST, reversal and round-off ledgers, recognised even when named differently ("Input CGST", "CGST @2.5%", "ITC reversal", "Roundoff"). If the reversal ledger does not exist in Tally, you are told before posting.
- **Second opinion**: Tally's own ledger totals for the month (GST, sales, purchase and expense ledgers) must equal the vouchers read, to the paisa. Any difference is listed by ledger.
- **Purchase ledgers verified from stock items**: when every item bought with GST was sold only with GST that month, the T4 bucket is confirmed without asking.
- **Check with Tally's GSTR-3B**: choose one or many GSTR-3B Excel exports (detailed view, Alt+F5); each file finds its company by GSTIN. A file for another GSTIN, another Tally company or year, another month or part of a month, or any report other than GSTR-3B itself is refused with the reason, and nothing changes. Differences are shown and explained.
- The month is checked against the dates Tally holds for each company (books from, last entry), not its name, so a company named "2025-2026" that carries on into 2026-27 is read for the month you chose; Stop works at once, and vouchers are read a few days at a time so Tally stays responsive.

**Download diagnostic** saves every request made to Tally with its timing, to help fix a company that fails.

## Optional assistant (offline AI)

Double-click `ITC assistant.bat` on Windows. The first run installs llama.cpp through winget and downloads a model from Hugging Face; later runs work offline. Choose by your computer:

| Key | Model | Size | For |
|---|---|---|---|
| S | Qwen3 4B Instruct | 2.5 GB | Recent i5 or better |
| M | LFM2.5 1.2B Instruct | 0.7 GB | Any 8 GB PC |
| L | Qwen2.5 1.5B Instruct | 1 GB | Light |
| T | LFM2 350M | 0.2 GB | Old PCs; fastest, weakest |

Keep its window open, then open "Assistant on this computer" in ITC Desk and click Test.

## Limits

- Business type is inferred from the client's name and the ledgers; the **Check** marks show where a fact only the client can confirm decides the bucket.
- Not covered: quarterly (QRMP) filers, builders under Rule 42(3) to (6), several GSTINs in one export.
- Tested on TallyPrime exports and on GSTR-2B files built to the portal's published layout; Tally ERP 9 and other software's own exports are untested. GSTR-2B amendments (B2BA, CDNRA) are not read.

## Disclaimer

ITC Desk is a computation and working-paper aid, not a legal opinion or a statutory portal. Have a Chartered Accountant or GST professional verify the buckets and workings before filing GSTR-3B, GSTR-9 or DRC-03.

## Credits

Concept, GST logic and testing by Avinash G. Code written with Claude (Anthropic). Excel reading by SheetJS Community Edition and the styled Excel export by xlsx-js-style (both Apache License 2.0); see `THIRD_PARTY_NOTICES.md`. The RCM search box is adapted from a Uiverse.io design (MIT). Ideas, not code, came from Butler (CherrysButler), wallie-V2 (Alradyin), personality (PigeonPosse) and gstr-wala (quantavil); Tally steps follow TallyPrime Help.

## Manual

`ITC-Desk-Manual.pdf` is a two-page guide (also inside the app: Notes and checklist > How ITC Desk works > Print manual or save as PDF).
