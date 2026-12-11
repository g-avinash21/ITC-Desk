# Third-party notices

## SheetJS Community Edition 0.18.5

Embedded in `index.html` to read Excel files offline.
Copyright (C) 2013-present SheetJS LLC. Licensed under the Apache License, Version 2.0:
https://www.apache.org/licenses/LICENSE-2.0
Source: https://github.com/SheetJS/sheetjs

## xlsx-js-style 1.2.0

Embedded in `index.html` to write the Excel export with cell styles (a fork of SheetJS CE 0.18.5).
Copyright (C) 2013-present SheetJS LLC and Brent Ely. Licensed under the Apache License, Version 2.0:
https://www.apache.org/licenses/LICENSE-2.0
Source: https://github.com/gitbrent/xlsx-js-style

## Models used by the optional assistant

Downloaded by `ITC assistant.bat` from Hugging Face at the user's choice; they are not part of this repository and keep their own licences:
Qwen3 4B Instruct and Qwen2.5 1.5B Instruct (Alibaba Qwen, Apache 2.0), LFM2.5 1.2B Instruct and LFM2 350M (Liquid AI, LFM Open License).
llama.cpp (MIT) is installed through winget.

## Uiverse.io search input

The type-to-answer box on the RCM guide tab is adapted from a search input design on Uiverse.io (https://uiverse.io), restyled to ITC Desk's colours. Uiverse elements are shared under the MIT License.

## Ideas from other open-source projects (no code taken)

These projects shaped how parts of ITC Desk look or behave; none of their code is included:
- Butler by CherrysButler (https://github.com/CherrysButler/Butler, Apache 2.0): the release page with download checks (SHA-256 fingerprints and install notes).
- wallie-V2 by Alradyin (https://github.com/Alradyin/wallie-V2, MIT): a helper with a personality that reacts live to what is on screen, which became Guru.
- gstr-wala by quantavil (https://github.com/quantavil/gstr-wala, GPL v3): the Rule 88D (DRC-01C) check against GSTR-2B and random-input invariant tests.
- personality by PigeonPosse (https://github.com/pigeonposse/personality): defining an assistant's tone and manner, used for Guru's voice (simple, warm English).

## TallyPrime Help

The steps for entering forward and reverse charge bills in TallyPrime follow TallyPrime Help (https://help.tallysolutions.com), versions 3.0 and later. TallyPrime is a product of Tally Solutions Pvt. Ltd.

## ICAI material

ITC Desk names the ICAI publications it relies on (without page or paragraph numbers): the study material for Paper 5, Indirect Tax Laws (GST chapters), and the GST & Indirect Taxes Committee handbooks on Blocked Credit, Reverse Charge, Exempted Supplies, Interest, Late Fee and Penalties, Returns and Payments, and Input Service Distributor. Only the citations are included here, with links to https://www.icai.org and https://idtc.icai.org where the publications can be downloaded free of charge.

The text of these publications is copyright of The Institute of Chartered Accountants of India ("All rights reserved"), so it is not reproduced in this repository.

## wink-nlp (office copy only)

The office copy, which carries the ICAI material, also carries wink-nlp 2.4.0 and wink-eng-lite-web-model 1.8.1 (MIT licence, (c) GRAYPE Systems Private Limited, https://winkjs.org/wink-nlp/), packed inside the page. It splits the ICAI passages into sentences and reduces words to their stems, so that the sentence quoted beside a ledger fits that ledger's situation. The copy in this repository does not include it.

## tally-database-loader

ITC Desk reads a month's vouchers the way tally-database-loader does: it first asks Tally for the number of vouchers on each date, then reads the dates in batches of a bounded number of vouchers, and checks the vouchers received against Tally's count. The method and the form of the count request (a voucher collection summarised by date with a count) come from tally-database-loader by Dhananjay Gokhale, https://github.com/dhananjay1405/tally-database-loader. ITC Desk's code is its own; no file of that project is included.

MIT License, Copyright (c) 2021 Dhananjay Gokhale. Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the "Software"), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions: The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software. THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND.

## pdfmake 0.3.16

Client-side PDF generation, embedded in both HTML files and used only by **Save as PDF** to write the working paper.
Copyright (c) 2014-2015 bpampuch, 2016- liborm85. MIT licence. https://github.com/bpampuch/pdfmake

## Roboto (font, embedded through pdfmake's vfs_fonts.js)

Copyright 2011 Google Inc. Apache License, Version 2.0. https://github.com/googlefonts/roboto
