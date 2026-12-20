![Japan Robotics](./assets/repo-cover.svg)

# Japan Robotics & Career Atlas
Research snapshot: 12 December 2026. This is a local-first personal application tool, not a live job feed.

## Start here
1. Unzip the entire folder. Open `index.html` for the atlas and `application_tracker.html` for the application pipeline. They are self-contained and can run offline (links require internet). For reliable shared shortlist storage, start a local web server in the folder with `python -m http.server 8765 --bind 127.0.0.1` and visit `http://127.0.0.1:8765/` in your browser. On Android you can open the HTML directly, but file URLs may have separate storage; use shortlist JSON export/import in that case. No data is sent to a server by the pages themselves.
2. Search/filter and shortlist by field or region; click Track application/inquiry or import the shortlist. Enter your real profile and each exact role. For example, robotics software, computer vision, gaze-HCI, embedded/firmware, controls, automation, or graduate research. Do not claim skills or qualifications you do not have.
3. Check the official recruitment or admissions route, role eligibility, language and visa requirements, salary/fees, deadline and safety. Apply using the portal if the organization requires one. Add submitted date, reply and outcome manually; the tracker calculates your personal reply/offer/rejection rates. Follow-ups are suggested 10 days after submission, adjustable. Export JSON backups periodically.

## Email automation (optional, computer required)
- Verify an official recruiting contact and that email applications/inquiries are allowed for that exact role. Enter the address and source URL yourself. The database does not automatically populate legacy email addresses. Select Email as the channel, enter the exact role, personalized reason, generate/edit English or Japanese draft, set stage Ready, check both verification and approval, and save. If the employer requires a portal, use it instead.
- Export approved email queue from the tracker. Copy it into the same folder. Preview (no sending):
  `python send_applications.py approved_email_queue.json`
- For Gmail, enable 2-Step Verification and create an app password if your account supports it. For other providers configure their SMTP settings. No password is stored by the script. Actual send (you must confirm each message):
  `python send_applications.py approved_email_queue.json --send --from-email YOUR_EMAIL@gmail.com --attach CV.pdf`
- `--attach` is optional, repeat for separate PDF files (e.g. rirekisho and shokumukeirekisho); only attach what each recipient needs. Split batches when attachments differ. By default five messages per run; hard cap ten, minimum 30 seconds between successful sends. Use the same SQLite ledger path across runs. An ambiguous failure is blocked from retry; verify Sent folder manually. SMTP acceptance is not proof of inbox delivery. Do not delete the ledger to bypass protection. The tool does not log into portals, auto-follow-up, scrape private contacts, or automatically classify incoming mail.
- Import `send_results.json` using the tracker Import backup / send results button. It merges by ID and update timestamp; keep a backup and avoid editing the same record while sending. Your application profile and records stay in browser storage unless exported. Protect backups, queue, CV and ledger; do not share publicly.

## Evidence and coverage
The database preserves all 75 original company entries, 90 original university entries and 43 original lab/program entries, with original data nested under `legacy`. The expanded dataset contains 171 company/research leads, 120 university records and 48 lab/program records. Some original entries are historical, ambiguous, or non-employers (e.g. an association or an acquired business); verify identity and hiring status. The original rankings, professor affiliations, funding, acceptance rates, tuition, language and emails are not validated and should not be used without checking. Science Tokyo, University of Osaka, OIST (PhD not standalone MSc) and Fukuoka Institute of Technology type have targeted corrections. The directory is not exhaustive, and website/career leads outside the checked subset have not been link-tested. Where a career page is unknown, the homepage and recruitment search are provided explicitly rather than inventing a URL. Some international company pages are global; filter for Japan. The fit score counts selected robotics-related keywords; it is neither a ranking nor a probability of hiring. No employee safety rating is fabricated. Organization-specific safety and ratings are not verified; tracker allows evidence-based personal evaluation and notes.

### Evidence sources
- Japan Robot Association: https://www.jara.jp/e/list/regular.html
- J-Startup: https://www.j-startup.go.jp/en/startups/index.html
- MHLW workplace comparison: https://shokuba.mhlw.go.jp/
- Japan Dev discovery: https://japan-dev.com/robotics-jobs-in-japan
- Official checked links are stored per entry (source + date). A checked source means a relevant page was retrieved during research, not that the role remains open or that all details on the row were verified.
- `database.json` is the machine-readable snapshot. Both HTML files embed this same snapshot; editing JSON alone does not automatically update their embedded data. Original file preserved separately as `original_index.html`.

---

[← Varad Naik · Project index](https://github.com/17vrdnyk)
