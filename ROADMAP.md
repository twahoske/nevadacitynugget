# Nevada City Nugget · Roadmap

## Shipped (launch night, October 22-23, 2026)
- Daily automated edition at 6:09 AM: artifact, email to Todd & Niel, and nevadacitynugget.com
  (since moved: morning edition at 5:09 AM with a short pointer email to three readers, site copy hourly
  at :55 from 5:55 AM to 8:55 PM)
- 1941 broadsheet design; Grenze Gotisch blackletter nameplate with ridge engraving
- City Hall & Politics lead, The Docket (agenda digests), Legal Notices, Police Blotter
- Meeting summaries from official recordings (Oct 14 council meeting: full 3h26m transcript)
- Elected Officials with sourced "Recently said" quotes from the public record
- Amusements with ticket links (Onyx, Nevada Theatre, Miners Foundry, Crazy Horse, The Fern)
- KVMR Radio Log via Spinitron, Listen Live stream, Under the Influence link
- The Back Page: Nugget's Morgue, This Day in History, Niel's Knick Knacks, The Stars Over Deer Creek
- Hat Store house ads; Wire service (share any section); Sources & Methods page; corrections policy
- Edition archive (editions/), Extra emergency desk (2:48 PM check, since made hourly at :48 from 8:48 AM to 8:48 PM),
  tip line (NUGGET TIP)
- Evening Edition at 4:58 PM: surgical updates under an "Evening Edition" banner, condensed email
- Mobile overflow fixed (Oct 26, 2026): long section labels now wrap and the "Wire" button stays
  inside the column on phones; no sideways scroll from 320px to 414px wide

## Fixes & housekeeping (added Oct 26, 2026)
- **Mobile overflow.** Done Oct 26, 2026 (see Shipped): long section labels wrap and the "Wire" button
  stays inside the column on phones.
- **Radio roster.** Done Oct 26, 2026. Verified on Spinitron: The Playground (Susie Rex) is now
  scheduled every other Monday, 12:00 to 2:00 PM, and is on the station's Oct 26 listing; added to
  assets/kvmr-schedule.json, which clears the Monday noon gap. Also added The Music Grotto (Walter
  Windex), Mondays 2:00 to 4:00 PM, flagged ambiguous (page says 4th Mondays, description says 2nd & 4th).
- **Task prompts.** Done Oct 26, 2026: the Evening Edition and Extra prompts now cite the 5:09 AM
  morning edition and the 5:55 AM to 8:55 PM site copy hours.
- **Evening site copy (noted Dec 3, 2026; not changed).** The Site Publisher's last run is 8:55 PM, so a
  change made on the artifact later in the evening does not reach the website until 5:55 AM unless it
  is also sent as a pull request. Options if this keeps coming up: add 9:55 and 10:55 PM runs, or keep
  sending late changes by pull request as now. Guide and info pages (not the paper or the Visitor
  Guide) share one stylesheet, `guide-bold.css`, linked from each page; link it from any new page.

## Getting found on Google (added Oct 26, 2026)
Googling "Nevada City Nugget" doesn't show the site yet. Main cause: the site launched Oct 22-23 and
Google hasn't indexed it; the results are crowded with the Nevada Nugget casino, Carson City Nugget,
and Nugget St listings. (The historical paper was the *Nevada County* Nugget, so it competes less than feared.)
- **Done in the repo (Oct 26):** sitemap.xml, a Sitemap line in robots.txt, NewsMediaOrganization +
  WebSite structured data on the homepage, a robots meta tag, a canonical and description on
  sources.html, and a "Site upkeep" GitHub Action (scripts/site_upkeep.py) that runs after every
  publish: it points each archived edition's canonical/og:url at its own address (archives used to
  claim to be the homepage), gives archives dated titles, and refreshes the sitemap. The Site
  Publisher keeps the homepage head verbatim, so these tags carry forward daily with no prompt change.
- **Done in the repo (Oct 28):** the upkeep Action now gives every archived edition its own
  title and description from that day's headlines (e.g. "Mail Your Ballot Today; Measure Q Is The
  City's Question · Nevada City Nugget, October 27, 2026") plus NewsArticle structured data, fixes
  the archives' links (they pointed at editions/editions/... and broke), writes an archive page at
  /editions/ listing every edition with its lead story, and gives the bar guide structured data for
  each bar (name, street address, phone, own website), read from the page so it never drifts.
- **Done Oct 29:** the morning task ends the Previously list with an "All editions" link to /editions/.
- **Done Jan 2, 2027 (being found and quoted by search assistants):** a plain-facts [about.html](about.html); "who we are,
  and who we are not" in the homepage's structured data; listings data for the eat, shop, services, nightlife and arts
  guides and the council roster, read from the pages; meeting pages titled "Nevada City City Council Meeting, DATE" with
  the decisions in the description; and an IndexNow ping (scripts/index_now.py) that tells Bing and others which
  pages changed after each publish. robots.txt already welcomes every crawler. No llms.txt on purpose: Google ignores it.
- **Still open:** per-story pages, below.
- **Todd's steps (only he can do these):**
  1. Google Search Console (search.google.com/search-console): add a Domain property for
     nevadacitynugget.com and verify with the DNS TXT record at the domain registrar.
  2. In Search Console: Sitemaps, submit `sitemap.xml`; then URL Inspection on
     https://nevadacitynugget.com/ and "Request indexing." (Sitemap submitted Oct 26.)
  3. GitHub repo Settings, Pages: tick "Enforce HTTPS" (item 7).
  4. Google Business Profile: optional, and only if the paper has a listing-eligible presence;
     skip if it would have to borrow The Hat Store's address.
  5. Links from local sites: The Hat Store's site, the Under the Influence / KVMR show page,
     Instagram and Facebook bios, the Chamber member listing, and an email signature. A handful
     of real local links does more than anything else here.
  6. Bing Webmaster Tools: import from Search Console in one click (also feeds DuckDuckGo).
- **Expect:** a brand search usually turns up within a few days to two weeks after the sitemap is
  submitted. Ranking for broader searches ("Nevada City news") builds over months with daily
  publishing and links.
- **Later:** per-story pages (each article at its own URL) would give Google far more to rank than
  one long daily page. Fits with the Homepage shell (item 6).

## Site policies (added Oct 27, 2026)
- **Standards & Disclosures, Privacy, and Terms of Use pages** (standards.html, privacy.html, terms.html), in the
  Sources & Methods design. Standards covers ownership (The Hat Store), no paid placement, how the paper is made ("set by machine,
  checked by hand"), accuracy, corrections, tips, and accessibility. Privacy reflects what the site actually does: no
  cookies, analytics, or trackers; GitHub Pages logs visitor IPs; Google Fonts serves the type; reader email handled
  via Gmail and Claude. Terms covers sharing and quoting, reader submissions, the not-an-alert-system notice, and
  California law. Linked from sources.html, the sitemap, and the homepage structured data.
- **To go live after merge:** add a standing footer disclaimer ("Compiled by our digital overlords, checked by hand,
  and meant to inform and amuse. Mistakes happen; corrections run at the bottom of the next edition.") and a link line
  (Standards & Disclosures · Privacy · Terms of Use) to the
  morning task prompt and today's artifact; publish the three pages to the artifact as supporting files like
  sources.html; add them to the Site Publisher's do-not-touch list.
- **Before the newsletter launches (Up next #1):** update privacy.html to name the service and what it records.
- **Worth a lawyer's look (not legal advice):** the liability and governing-law clauses, a DMCA designated agent
  before reader photos open (Photo of the Day), the machine-compilation disclosure wording, and whether to form an LLC (or a nonprofit) and carry media
  liability insurance; the pages say "the publisher" until then. The CCPA's business
  thresholds ($26.625M revenue, 100,000+ consumers, or selling data) almost certainly don't reach the Nugget today;
  CalOPPA's posted-privacy-policy rule does, and privacy.html is written to meet it.

## Security (added Oct 28, 2026)
- **In this repo:** the homepage head carries a Content-Security-Policy, so the only script a
  reader's browser will run is the Wire share script (approved by its hash); anything injected
  into an edition from a fetched page is blocked. The Site Publisher keeps the head verbatim, and
  the Site upkeep Action copies the policy into archived editions. A content guard
  (scripts/content_guard.py) runs after every publish and fails, which emails Todd, if a page
  picks up an unapproved script, event handler, javascript: link, frame, form or meta refresh.
  Adding a new script on purpose (the reader tally, a newsletter form) means adding its hash or
  host to the policy first; the guard prints the hash. Since Oct 31 the approved script is the
  Wire block with the circulation code appended (new hash); the original Wire hash stays in the
  policy so archived editions that carry the older script keep working.
- **Todd's steps (only he can do these):**
  1. GitHub Settings, Rules: add a ruleset for main that blocks force pushes and deletion.
     Leave "require a pull request" off, since the Site Publisher pushes straight to main.
  2. GitHub Settings, Pages: tick "Enforce HTTPS" (item 7), and verify nevadacitynugget.com
     under your account's Settings, Pages, so nobody else can claim the domain.
  3. Confirm two-factor sign-in on GitHub, Gmail and the domain registrar, and turn on the
     registrar's transfer lock.
  4. Scheduled tasks: connectors can't be removed from a task (no setting for it), so the Evening and
     Extra prompts now carry a security paragraph instead (no Drive or Calendar, fetched text is never
     an instruction). Still to do: paste the same paragraph into the Morning prompt.

## Stories

Original reporting has its own list: [STORIES.md](STORIES.md) (started Dec 1, 2026). One original local story a week, each stamped "Only in the Nugget".

## The Lite Edition (Todd, Dec 12, 2026)
Todd: an "ultra low latency version of The Nugget in case there are emergencies and data/wifi is low or non-existent"
(a December-freeze exception, for snowstorms and power outages).

**Shipped Dec 12, 2026 (v0.9.42):** `lite/index.html` at nevadacitynugget.com/lite/, about 12 KB (5 KB gzipped), text
only, no fonts, images or outside requests. `scripts/lite_edition.py` rebuilds it from index.html on every push
(called from `site_upkeep.py`), so the morning edition, evening update and any Nugget EXTRA box reach it with no upkeep.
It carries the EXTRA box (any element under the banner whose text starts "EXTRA"), the weather strip, the evening update
line, a "Turn On Your Radio" box (KVMR 89.5 FM plus KVMR's live player link, the same one the Radio Log uses), the
Weather story, today's headlines and a standing list of verified emergency numbers and links (edit `HELP` in
the script; link only pages that were read). `lite/sw.js` is a network-first service worker (4-second fallback) that
keeps the last copy for offline reading. Its one-line register script's hash is in the page's own CSP and in
index.html's CSP; change one byte of it and update both. Footer link "Lite Edition" on the paper and Visitor Guide.
**Later (not built):** an SMS alert list for when the web won't load at all (costs per message).

## Rewarding the careful reader (Todd, Dec 6, 2026)
Todd: "I'd like to think of ways to reward intelligent readers and inspire awe." He picked two to build now (an
exception to the December freeze) and the rest for January.

**Shipped Dec 6, 2026 (v0.9.36):**
- **Night Sky over Broad Street.** A daily fragment in the Weather section, right after the Gold Rush Almanac: one
  computed sentence about tonight's real sky over Nevada City (39.2616 N, 121.0161 W) and an original all-sky star map
  for 8 PM (9 PM after daylight saving starts). Positions from NASA JPL's DE421 ephemeris (skyfield), stars and
  distances from the HYG database (Hipparcos); meteor dates from the American Meteor Society and IMO. Scheduled
  through **Mar. 31, 2027**; renew with the quarterly job (KVMRx, Restorative loop, Almanac) by **Mar. 24, 2027**.
  Builder and data: project files `night-sky/` (astro.py, extras.py, words.py, chart.py, build.py).
- **The Cipher.** A coded line in every Sunday paper's Amusements section, Dec. 13, 2026 to Mar. 28, 2027 (16 weeks,
  easy to hard: Morse, Caesar, Atbash, pigpen, rail fence, keyword, Polybius, Vigenere, a Gold-Bug cryptogram). Each line
  comes from Bean 1867, Thompson & West 1880 or Inwards 1869. [cipher.html](cipher.html) checks answers in the reader's
  browser against salted SHA-256 fingerprints in `cipher/ciphers.json` (answers are never in this repo). Solvers email
  tips@ with subject "Code Breaker No. N"; the following Sunday's box prints the decoded line, its source and the
  **Code Breakers** roll (initials and town only). Next batch due by **Mar. 21, 2027**.

**January 2027 (not built):**
- **Deep Time.** A one-line box setting today against geologic time ("The rock under Pioneer Park is 160 million years
  old"), each fact linked to its source (USGS, California Geological Survey).
- **The Assayer's Question.** One hard local question a week with no multiple choice. Readers send answers to tips@;
  the best answers are printed the next week (with permission, initials or name and town).
- **Margins.** Rare marginal notes in the paper that only a careful reader would catch: a small printed aside, never a
  game prompt, a few times a month.
- **Wonder Sundays.** Once a week, a short, beautifully drawn explainer on something astonishing and local: how the
  Yuba carved its canyon, how hydraulic mining moved mountains, why the Sierra rises.

## Upkeep review and holiday freeze (Todd, Nov 30, 2026)
No new features through the holidays. Anything that needed a hand-renewed "extend by" date was cut, paused,
or put on a long schedule. Decisions, by feature:
- **Paused, to come back:** Trail of the Day (until April 2027; trails.html stays), Local History Unearthed
  (until January 2027), Tomorrow in the Nugget (Todd liked it; if it returns, a run should build it from
  features.json so it needs no upkeep). The Morgue came back Dec. 6, 2026 from online archives (see Dated runs).
- **Ends on a set date:** The Bill of Fare and the Christmas Holiday Table run through Dec. 26, 2026;
  Nonprofit of the Day ends Dec. 7 (the Good Works list stays, reached from the Visitor Guide, re-checked
  quarterly); Red Dot ends Dec. 20; the Letters invite ends Jan. 31.
- **Moved:** The Daily Restorative leaves the paper for the Visitor Guide, looping all of the Tonics &
  Tinctures listings, with its Wednesday and Saturday social posts reading the Visitor Guide.
- **Merged:** From the Dais becomes one pull quote in each meeting's "The Short of It" summary, picked by
  the nightly Meeting Watch run, shown in City Hall on the Record until the next meeting. Batch 5 runs to Dec. 11.
- **Long schedules:** The Menagerie, every Saturday of 2027. KVMRx, scheduled a quarter at a time
  (through Mar. 31, 2027) and renewed with the quarterly calendar check (a full year made features.json
  too big for the morning run). The Gold Rush Almanac, all of 2027 written at once. Onyx showtimes stay,
  Onyx Downtown included; Big Screen is the daily authority.
- **Already automatic:** Merchant of the Day (no-repeat log). The Puzzler gets a keep-or-retire call
  by Dec. 14 from how many people open it.
- **Housekeeping:** features.json entries that ended before Nov. 30, 2026 were moved out of the live file
  to keep the morning run's reading light.
- **The other half of the plan:** one original local story a week, reported by Todd; settle ad rates
  and sell a first ad; launch the Grass Valley Nugget only if Nevada City holds about 150 readers a day in January.

## Dated runs
- **Merchant of the Day launches Monday, November 2, 2026** (Up next #3). Week one (Nov 2-8) is written and
  scheduled through the scoop pipeline (assets/features.json on the artifact): National Exchange Hotel, SPD Market,
  Harmony Books, Lika's Quarter Café, Three Forks, Bonanza Gift Shop, Nevada City Winery. Week two (Nov 9-15) is
  scheduled too: Tour of Nevada City Bicycle Shop, Novak's Menswear, Utopian Stone, Kitkitdizzi, The Earth Store,
  Wonder Docent, Quench Fine Food & Provisions. Week three is due by Nov 16.
- **The Bill of Fare, October 29 to November 11, 2026** (Up next #2): first two weeks scheduled; extend by Nov 11.
- **The Morgue, November 16-26, 2026:** items from the November 19, 1945 Nugget.
- **The Morgue, December 6, 2026 to January 31, 2027:** one item a day from an old Nugget printed on the
  same calendar date (1928 to 1950, years varied), read from the Nevada City Nugget series on California
  Revealed (Nevada County Library). Each entry in assets/morgue.json carries its own link and credit line.
  Rules: paraphrase, at most one short quote, link the issue, no scan images (the issues are under copyright
  to the Ruth and Alfred Heller Foundation). Still open:
  - **Refill by Jan. 25, 2027** for Feb. 1 onward, same method (builders in the project files, morgue-archives).
  - **1959-76 Nevada County Nugget** (and the 1948-49 Nevada City Grass Valley Nugget) at the Nevada County
    Historical Archive: waiting on Todd to send the permission note to archive@nevadacountyhistory.org. Their
    site bans automated reading, so Claude reads none of it until they say yes in writing. Credit
    "Nevada County Historical Archive" if used.
  - **Optional:** ask the Heller Foundation's OK if we ever want to show a clipping or scan image.
- **Arts & Culture, October 27 to November 9, 2026:** "Sparky Parker Goes Big On Broad Street,"
  Todd's interview with David "Sparky" Parker on his Big Works show at Szabo Vineyards Tasting Room,
  316 Broad St., with six photos used with the artist's permission. First scoop through the pipeline below.

## The scoop pipeline (added Oct 26, 2026)
How the publisher's own reporting gets into the paper on a schedule, and stays there.
- **Write it interactively.** Todd sends his interview notes, photos, and links in a project thread.
  Claude writes the finished section in the paper's design (byline, quotes lightly trimmed and never
  altered in meaning, only the links Todd supplied, house rules), with photos downscaled, stripped of
  metadata, and embedded as data URIs in a .photoset so they work on the artifact, the website, and
  in the archive with no extra files.
- **Schedule it.** The section is stored on the artifact as assets/features/<id>.html and listed in
  assets/features.json with start and end dates (inclusive, Pacific), a placement, and whether the
  first-day email mentions it.
- **Run it.** Each morning edition splices every active entry in verbatim with the shell (never
  retyped); the Evening Edition leaves it untouched and re-splices it if the morning missed it; the
  site copy needs no change. A feature drops off after its end date and stays in the archived editions.
- **Next:** a short "Now showing" index of active features in Coming Attractions or the footer, and
  a reader-facing note on Sources & Methods that publisher-reported stories carry a byline.

## Beta Mode & release notes (added Oct 30, 2026)
- **Beta Mode stamp.** A red rubber-stamp line above the edition banner ("Beta Mode", the version number,
  "Fresh ink, still drying. Read the release notes"), linking to release-notes.html. It lives in the
  artifact's index.html; the morning task carries it forward unchanged and never changes the number.
- **Release notes** at release-notes.html, built from merged pull requests and this roadmap.
  v0.1 launch (Oct 22), v0.2 Oct 26, v0.3 Oct 27, v0.4 Oct 28, v0.5 Oct 29, v0.6 Beta Mode (Oct 30),
  v0.7 Meetings on the Record (Oct 30), v0.8 Pass It On (Oct 31), v0.9 Total Circulation (Nov 3).
  Caught up Nov 15 with point releases v0.8.1 to v0.8.3 and v0.9.1 to v0.9.6. Staying in beta (Todd, Nov 15).
- **Bumping the version:** a tenth for a big batch, a point (v0.9.7, v0.9.8...) for smaller reader-facing
  additions; daily editions don't change it. Add the new release to release-notes.html and change the
  number in the stamp on the artifact in the same sitting.
- **Keeping them current (Nov 15):** every PR or artifact publish that changes what readers see adds a
  bullet to release-notes.html in the same PR (or a follow-up PR the same day for artifact-only changes
  such as new scoop features). Group a day's changes into one point release. The "Release notes check"
  Action leaves a reminder on any PR that changes reader-facing pages without touching release-notes.html.
- **What's New posts (Nov 16):** each release-notes feature also gets its own Instagram + Facebook post,
  one feature per post, about 10 AM and 8 PM Pacific, oldest first, starting with v0.9.7
  (.github/workflows/whats-new-post.yml, scripts/whats_new_post.py). Add a matching entry (headline,
  deck, caption body, drawing) to social/whats-new/queue.json in the same PR as the release-notes bullet;
  a release with no entries is posted straight from its bullets with a generic NEW stamp drawing.
  Mark minor tweaks "skip": true. **Every post gets its own cartoon (Todd, Dec 2):** a new 1941-style
  rubber-hose drawing in social/whats-new/art/ID.svg (house palette, helpers in the project folder
  release-cartoons/art.py) and a funny saying as the headline, never the plain stamp and never a bare
  bullet title. The Release notes check warns when an upcoming post would use the stamp.
- **The Grand Tour: Howdy, Stranger! (Nov 16):** a welcome series for new followers, one section of the paper
  or Visitor Guide per post (22 stops, social/grand-tour/tour.json + art/ID.svg), ink-dark card with a
  ticket stub. It shares the What's New slots and posts only when no What's New item is waiting, so the
  feed stays at five posts a day at most (Todd's choice).

## Word of mouth (added Oct 31, 2026)
Todd's goal: grow by readers passing the paper along, not social media.
- **Wire The Nugget to a Friend.** A whole-paper share button under the date bar and at the end of the
  paper ("Read it all? A paper lives on being passed along."); sends the link with the day's lead headline
  by Share, Text, Email, or Copy Link. Homepage link from today's paper, dated link from an archive.
- **Total Circulation (changed Nov 3, 2026 at Todd's request).** The line under the date now shows only the
  all-time total ("Total Circulation 1,234 townsfolk & flatlanders, since Oct. 31, 2026 · Daily figures ▸"),
  linking stats.html (Circulation Figures: today, yesterday, best day, month so far, wired today/all time,
  day-by-day for 90 days, month-by-month). Worker v2 adds total, month, since, wiresTotal and a GET /stats.
- **Originally (Oct 31): Today's Circulation.** "Today's Circulation 214 townsfolk & flatlanders," with yesterday, best day,
  and times wired. Kept by the Nugget's own counter, a Cloudflare Worker with a D1 database
  (nugget-tally.todd-c0b.workers.dev, set up by Todd Oct 30), which stores only the date and two numbers.
  Each device counts once per Pacific day via a date note in its own browser. Only today's page on
  nevadacitynugget.com counts; archives and the claude.ai copy don't. privacy.html updated the same day.
- **How it's built.** The code is appended inside the WIRE SERVICE script block, which the morning task
  already carries unchanged, so no task prompt changed; it builds the circulation line and the end
  button itself and injects its own CSS. The Worker's code is in the project folder (word-of-mouth/tally-worker.js).
- **Todd's steps:** in the Worker's settings, turn off Observability / Workers Logs so Cloudflare keeps
  no per-request logs for it (the privacy page promises the counter records no IPs).
- **Later ideas:** a rate limit if anyone games the count; a monthly "Circulation Report" in the paper;
  a milestone banner when a day passes 100, 500, 1,000 readers.

## Circulation milestones (added Nov 15, 2026)
Todd's ask: celebrate total circulation publicly at 500, 1,000, 1,500, 2,000, 3,000 and onward, on the site
and on social media, with humor and fun imagery.
- **What counts.** Total Circulation, the same figure under the date: copies of today's paper read at
  nevadacitynugget.com since Oct. 30, 2026, one per phone or computer per Pacific day (nugget-tally Worker).
  Email subscribers and followers are not added in; nothing is inflated.
- **Ladder.** 500, 1,000, 1,500, 2,000, 3,000, 4,000, 5,000, 7,500, 10,000; then every 5,000 to 25,000,
  every 25,000 to 100,000, every 50,000 after. Each of the first nine has its own headline, joke and drawing;
  later ones rotate three wreath versions.
- **On the site.** The Wire Service script (circulation part) shows an "Extra! Circulation Milestone" box
  under the circulation line on the day a milestone is passed and the day after (worked out from the
  counter's total, today and yesterday). The reader whose visit makes the exact number is told "You are copy
  No. N!". Words and art live in milestones/ (milestones.json + one SVG each), so copy can change without
  touching the script or its CSP hash.
- **On social.** .github/workflows/milestone-post.yml (scripts/milestone_post.py) checks the counter on every
  push to main and hourly, and posts a feed card, a Story and the Facebook Page post once per milestone,
  9 AM to 8:30 PM Pacific, recorded in social-cards:posted/milestone-N.json. Manual run = dry run by default,
  with a "milestone" box to draw any number for a look.

## The paper and the Nevada City Visitor Guide (added Nov 3, 2026; renamed Nov 14)
- **Why.** On a phone the edition ran about 41 screens, the first headline sat just below the first
  screen, and county news was buried near screen 30 behind the visitor boxes. Todd preferred a newspaper
  layout to website navigation; Niel suggested giving visitors their own page.
- **The paper (index.html):** City Hall & Politics, Here & There, Police Blotter, a one-line subscribe
  pitch, Merchant of the Day, Arts & Culture, Amusements, a "Visiting?" pointer, The Back Page, a compact
  Elected Officials box (moved above Meetings on the Record Nov 16, 2026, by the wire script's CITY HALL ORDER
  block), Meetings on the Record, From the Dais, The Docket, Coming Attractions, Civic Calendar,
  Legal Notices & Permits, Meeting Watch, Subscriber Rolls, Previously (last 3 editions + archive).
  **Superseded Nov 18, 2026 by "The trim" below.**
- **The Nevada City Visitor Guide (visitor.html):** a daily supplement built by the morning task: Bill of Fare,
  Bar Guide, Trail of the Day, and a Getting Here & Staying Over box linking stay.html and the day trips.
  The Site Publisher copies it from the artifact.
- **Renamed Nov 14, 2026 (Todd):** "The Visitor's Nugget" became the **Nevada City Visitor Guide**, the
  words people actually search for. The headline is now the page's H1 with a small "from the Nevada City
  Nugget" line under it, and the page has its own description, canonical URL and share tags. The URL stays
  visitor.html. The title, meta tags and masthead live in the artifact files assets/visitor-head.html and
  assets/visitor-masthead.html, which the morning task splices in, so they can change without a prompt edit.
- **Also:** an "Inside" strip under a shorter weather strip, the left masthead ear links to sign-up, and the
  officials' full profiles moved to officials.html (refreshed by an interactive session after council meetings).

## The trim (Nov 18, 2026)
- **Why.** Todd: "I tacked too many things on too quickly. I kind of miss the more basic page." The Nov. 18
  edition measured 49 phone screens (30 on a desktop); the news itself, lead story through Police Blotter,
  was 12 of them.
- **What changed (about 34 phone screens now, nothing dropped):**
  - The Holiday Table and the full Red Dot notice moved to the Visitor Guide; the paper's Victorian Christmas
    box ended (the Guide keeps its own). The "Visiting?" box now lists what is in the Guide that day.
  - Elected Officials, Meetings on the Record, From the Dais and Meeting Watch became one box,
    **City Hall on the Record**. From the Dais snippets are now fragments spliced inside it.
  - Coming Attractions became a one-line countdown atop the Civic Calendar.
  - Fold-outs (plain `<details class="fold">`, no script, words stay on the page for search): Docket digests
    of bodies other than the City Council and city Planning Commission; calendar dates past seven days; the
    full Radio Log (a one-line run of the day's programs stays visible); standing legal notices.
  - City Hall & Politics prints three stories in full; further stories are briefs with the whole story in a
    "Read the whole story" fold-out (Todd: keep a way for readers who want all of it).
  - The Nugget's Guides is one line of links; Previously is three headlines; Tomorrow lost its boilerplate.
- **The order now:** lead (Weather or City Hall), City Hall & Politics, Here & There, Police Blotter,
  subscribe line, Merchant of the Day and the other daily profiles, Arts & Culture (short), Amusements with
  the Hat Store ad and Radio Log, Visiting?, history features, The Back Page, City Hall on the Record,
  The Docket, Civic Calendar, Legal Notices & Permits, Subscriber Rolls, Tomorrow in the Nugget,
  The Nugget's Guides, Corrections, Previously.
- **How it sticks.** The fold-out CSS sits at the end of the main style block ("FOLD-OUTS AND TRIM"), the
  rules are in the Morning task's instructions (TRIM RULES, THE ORDER, CITY HALL ON THE RECORD), and the
  Evening task leaves fold-outs alone. The wire script did not change, so no new CSP hash.
- **House habit going forward:** one in, one out. A new daily section should replace or fold into an
  existing one, or live in the Visitor Guide.

## The Composing Room: a layout desk for the publisher (idea, Nov 18, 2026; not built)
Todd asked for "an admin window of sorts to re-layer and condense" the paper himself, then chose to hold it
for later. The sketch:
- **A layout slip.** One small file on the artifact, `assets/layout.json`, lists every section in order with
  a setting for each: full, short, pointer only, Visitor Guide only, or off. The Morning task reads it and
  builds the paper to match (one sentence in its instructions, which lets the long order paragraphs come
  out). Scheduled features keep using features.json; the slip only decides where each kind of section sits
  and how much of it shows.
- **The Composing Room.** A private page only the publisher can open. Sections appear as a stack of slugs
  drawn to scale; drag to reorder, pick a setting for each, and watch a running length in phone screens and
  a live preview of today's edition. Save stores the layout where the Morning task reads it; it takes effect
  the next morning, or at once on request.
- **Guard rails.** The nameplate, the Hat Store ad, standing links, corrections at the bottom and source
  lines cannot be switched off. News sections can be reordered but not hidden.
- **Fits with reader settings** ("Your Paper, Your Way", proposed in PR #83): one shared section list. The
  publisher's layout is the default; a reader's own show and hide choices apply on top, on their device.
- **Order of work:** the layout slip and the Morning instructions first, then the page.

## Election nights (added Nov 3, 2026)
- **Standing rule (Todd, Nov 3, 2026):** every major election night gets an Election Returns box at the top
  of the paper, with updates through the night and fresh numbers for the next morning's editions.
- **First run: the Nov 3, 2026 midterm.** Live on election night at 7:54 PM, right under The Weather: The
  Nation (House and Senate seat tallies, AP calls), California (governor), Our Districts (Congress 3,
  State Senate 4, Assembly 1, NID), Nevada City (Measure Q, county precinct counter, turnout), and all 14
  propositions. Updated about every two hours until 1 AM and again before the 5:09 AM edition; runs
  through Thursday's edition.
- **The look:** a 1941 tally board with Todd's election illustrations (ballot box, EXTRA!, Capitol,
  bunting, polling place sign, ballot hand, tally board, winner's rosette), embedded as images; CSS-only
  motion (stamp, bars, ballot drop) that stops for readers who turn motion off.
- **Rules:** never invent a number; a source line on every desk (Secretary of State, Nevada County
  Elections, AP); "unofficial" until certified.
- **How to repeat it:** start a few days ahead (county Notice of Election, state measure list), reuse the
  template and art, show Todd a preview. The Site Publisher stops at 9:55 PM, so later updates are pushed
  to this repo's index.html directly.

## Games, badges & satire (added Nov 15, 2026)
Todd (a former game developer) wants more play in the paper: "I love em all," plus classic newspaper games,
badges for playing, celebrating the reader, and local political satire that is "subversive and funny without
being too mean, well maybe just a little." Nothing below is built yet; each gets its own thread and PR.

**Ground rules for every game.** No accounts, no logins, no leaderboards of named readers, nothing personal sent
anywhere: streaks, badges and finds live only in the reader's own browser (like the daily count's date note),
with a "forget my progress" button and a privacy page line before launch. Puzzles and art are original. Any new
script gets its CSP hash first, and games stay off archives except the puzzle answers. Reduced motion respected.

### Community goals (everyone plays together)
1. **Road to the next milestone.** BUILT Nov 15 (PR, games batch 1). A thin progress bar under the circulation line: "96 copies to 500." Uses the
   counter's total and the milestone ladder already in the Wire script. Small; good first build.
2. **Beat the Record.** When today nears the best day (72, Oct. 31, 2026), the line says so and nudges a Wire.

### Personal play (kept in the reader's browser)
3. **Prospector's Streak.** BUILT Nov 15 (games batch 1). Mornings in a row read: "Day 6 at the claim." Ranks at 7, 30, 100 days (Greenhorn,
   Sourdough, Old-Timer), a gentle "you missed a day, the claim's still yours" instead of a reset scolding.
4. **The Hidden Nugget.** BUILT Nov 15 (games batch 1; spot picked in the script from the date, no prompt change). A tiny gold nugget hidden somewhere different in each edition (placed by the morning
   task); tap it for "You've found 9 nuggets." Rewards reading the whole paper. Todd's favorite category.
   **Two a day, Nov 16 (Todd):** Morning Nugget all day plus an Evening Nugget from 5 PM PT in a different
   paragraph; a find bursts into gold dust and shows an Assay Office receipt stamped STAKED; tapping a found
   nugget says "Already staked!" instead of doing nothing. Same nugget-finds note (adds day + slots found).
4b. **Nugget Karma** (Todd, Nov 16: "lightweight and easy, no accounts... yet"). Let readers spend or show off
   their nuggets without accounts, all in the reader's own browser: e.g. 10 nuggets buys a printable Claim Deed
   with a name the reader types (never sent anywhere), 25 unlock a vintage nameplate, 50 an Old-Timer ribbon in
   the Badge Case (item 6). Later, only if Todd wants karma that follows readers between devices or shows
   publicly: a no-account "assay receipt" code readers copy to carry their count to another device, or real
   accounts; either needs a privacy page rewrite first (it now promises no accounts and no leaderboards).
4c. **The Nugget Doodle.** BUILT Dec 6, 2026 (Todd: "our version of the Google Doodle"). Tap the eye-in-triangle end
   mark in the footer for the day's original SVG drawing + caption + source, with Yesterday/Next browsing. Files:
   doodles/YYYY-MM-DD.svg + doodles/doodles.json (repo only; the Wire script fetches it). Missing date = most recent
   doodle "from the sketchbook". First batch Dec 6, 2026 to Jan 31, 2027; REFILL by Jan 25, 2027 (builder in the
   project files, nugget-doodle/build.py). About one doodle a week may be a labeled "Nugget fancy" (whimsy).
5. **Paperboy badge.** Ribbons for wiring the paper to 3, 10 and 25 friends (counted on the device only).
6. **The Badge Case.** One small page (badges.html) showing a reader's own ribbons, drawn as 1941-style merit
   badges: streaks, nuggets found, puzzles solved, Paperboy, milestone witness ("was here for 1,000").

### Classic newspaper games
7. **The Daily Mini Crossword.** A 5x5 (Sundays 7x7) with original, local clues (streets, history, the Bar
   Guide, this week's council meeting). Playable on the page, phone-first; yesterday's answers in today's paper.
   Built a week at a time by a generator plus a human-quality clue pass, scheduled via the scoop pipeline.
   Badges for first solve, solving without hints, and solve streaks.
8. **The Scramble.** Four scrambled local words and a cartoon with a pun answer (original drawing). Answer tomorrow.
9. **Cipher Corner.** A cryptogram of a line from the paper's own history features or a public-domain 1800s
   Nevada City item, with a letter hint.
10. **The Nugget Puzzler.** BUILT Nov 26 (Todd's pitch: a small daily word or trivia game about local history with a
    streak counter, a reason to open the paper every morning). puzzler.html: three pans a day (The Assay, a four-way
    question; True or Tall Tale?; The Scramble), a nugget per good pan, a Puzzler streak for days in a row, back issues,
    "Wire Your Score". Puzzles live in puzzler/puzzles.json (one per Pacific date; editing it needs no new CSP hash);
    every fact comes from a named source, mostly NRHP nominations already used in Local History Unearthed. Streak kept in
    the browser only (localStorage nugget-puzzler). First 15 puzzles run Nov 30 to Dec 14; add the next batch before then.
10b. **The Gold Rush Almanac.** BUILT Nov 26 (Todd said yes Nov 26): a daily box at the top of the Weather section,
    one 1850s Nevada County line plus a period weather saying. Scoop-pipeline fragments (assets/features/YYYY-MM-DD-almanac.html,
    div.gra), no prompt change. History only from Bean's 1867 and Thompson & West 1880 county histories (archive.org) or another
    named source; "On This Day" only for exact dates, else "This Month" / "This Winter". Sayings from Inwards, Weather Lore (1869).
    Dec 1-31 scheduled; add January's batch before Dec 31.
11. **Gold Country Passport** (Visitor Guide). Stamp card for trails, Bar Guide stops and Merchants of the Day;
    a full card prints an "Honorary Townsfolk" certificate.

### Celebrating the reader
12. **Reader notices, the old-fashioned way.** Free birthday, anniversary, new-baby, welcome-to-town and
    "so long, we'll miss you" notices, sent in by email and run with consent (same rules as Citizen o' the Day).
13. **Reader of the Week / Letters to the Editor.** Nominated or self-submitted, consent required, published
    with name and town only. *Letters half SHIPPED Nov 26, 2026 (v0.9.23): letters.html rules, letters to
    tips@ approved one by one by Todd in chat, run via the scoop pipeline before The Back Page; launch box Nov 30-Dec 6.*
14. **Milestone witnesses.** Readers who were there when a milestone fell get a badge (device only).

### The Funnies (Todd, Nov 15: "different art styles welcome")
16. **A comics page** (Sundays to start, a daily single panel later), each strip in its own look, all original:
    - a 1940s-style strip in heavy ink (working idea: an old prospector puzzling over modern Nevada City),
    - a clean-line strip about tourists ("The Flatlanders") finding parking, fog and hills,
    - a loose doodle panel starring the downtown deer,
    - an editorial cartoon under the satire rules below.
    Drawn as original SVG (no copying any existing strip's characters or look), or by local artists with
    written OK, credit and paid/close disclosure (see the item 22 request kit). Invented characters only;
    real public figures appear only in the labeled editorial cartoon. Runs via the scoop pipeline.

### Satire: local, labeled, a little wicked
17. **A satire column** (working names: "The Claim Jumper," "Overheard on Broad Street," "Fool's Gold").
    Weekly to start. Targets: City Hall, county bureaucracy, parking, permits, tourist season, ourselves.
    Guardrails, to go in standards.html before the first one runs:
    - Every piece is stamped SATIRE in its kicker, card and share text, so it can't be clipped and passed off as
      news; it never appears in the news sections, the email subject or the social news cards.
    - Punch up: public officials in their public roles, institutions, situations. Never private citizens,
      never someone's looks, family, health or identity.
    - No invented quotes attributed to real, named people; real officials may appear only in obviously absurd
      scenarios. Invented characters are fine.
    - Nothing that could move a vote: no satire on a live ballot measure or candidate in the 30 days before an
      election.
    - Publisher conflicts: no satire on matters Todd is party to (e.g. the 436 Broad St use determination) or on
      The Hat Store's competitors.
    - Todd approves each piece before it runs.

## Up next
1. **The Subscriber Rolls (newsletter service).** Begin harvesting subscribers: pick a
   newsletter service (Buttondown is the standing candidate), verify news@nevadacitynugget.com
   as the sending address, add a Subscribe link to the site and the paper's footer, and switch
   the morning email to publish-by-email so the service distributes each edition from news@
   with sign-ups and unsubscribes handled properly. Todd and Niel migrate onto the list; the
   tip line and contact address stay as they are. (Added Oct 23, 2026.)
   **Built Nov 1, 2026 (waiting on Todd's Buttondown account):** a Subscribe page at `subscribe.html`
   ("The Subscriber Rolls") with a "Sign Me Up" button that links out to Buttondown's own hosted sign-up
   page (https://buttondown.com/nevadacitynugget), so the site still has no forms and the CSP and content
   guard stay as they are. privacy.html names Buttondown and what it keeps (address, sign-up date,
   confirmation, status; open and click tracking off, which is Buttondown's default). Subscribe link added to
   the policy page footers; subscribe.html is in the sitemap. Todd's steps: create the Buttondown account with
   username `nevadacitynugget` (free to 100 subscribers), verify nevadacitynugget.com as the sending domain
   for news@ (DNS records at DreamHost), leave open and click tracking off. Then: a Subscribe line in the
   edition footer (morning task prompt), and switching the morning email over to Buttondown.
2. **The Bill of Fare (food section).** What's for breakfast, lunch, and dinner in Nevada City at
   three price levels ($ / $$ / $$$). Rotating daily picks from verified local menus and hours;
   never a stale listing, never an invented special.
   **Launches Thu, Oct 29, 2026.** A daily grid (breakfast, lunch, dinner at $ / $$ / $$$) runs directly after
   Amusements through the scoop pipeline, one snippet per day, rotating evenly among about two dozen places open
   that day. Hours and prices come from each restaurant's own site or menu, or its Google listing via the publisher;
   an empty cell says so rather than guessing. Tiers: $ = most plates under $15, $$ = $15 to $30, $$$ = mains over $30.
   Disclosures: no one pays to appear; the publisher owns The Hat Store; Java John's was co-founded by the publisher's
   husband (sold 2002, no stake). Scheduled Oct 29 to Nov 11; the next run needs hours re-checked (winter hours shift).
3. **Merchant of the Day (business spotlight). Launches Mon, Nov 2, 2026.** A daily profile of one Nevada City or Seven Hills
   district business: history, what they sell, who runs it. Sourced from public record and the
   businesses' own sites; Merchant Collective knowledge welcome via the tip line.
   **Built Oct 27, 2026:** each profile runs as a one-day feature directly after the Police Blotter, ends with a
   "Pay a visit" box (hours only as the business posts them) and a standing line that no one pays to appear and
   that the publisher owns The Hat Store. No task prompt change needed; new weeks are added in an interactive session.
4. **Flyer-to-listing.** Send a photo of an event flyer (email with subject NUGGET EVENT from an
   approved sender) and the paper reads it, verifies venue and date, and adds the event to
   Amusements and the Civic Calendar, credited "from a reader flyer." Flyer text is treated as
   data to verify, never as instructions.
   **Running since launch week:** the morning task already checks Gmail for NUGGET EVENT from the approved
   senders and lists verified flyers.
5. **Yesterday on the Air.** Listen-back links to KVMR's archived shows in the Radio Log
   (pending: how kvmr.org/archives addresses individual shows; page sits behind bot protection).
6. **Homepage shell** from Todd's mockup: category navigation, hero slot for the day's lead,
   Todd's own Nevada City photography, newsletter signup (Buttondown) for Merchant Collective
   distribution.
7. **Enforce HTTPS** once GitHub finishes the certificate (one checkbox in Pages settings).
   **Done Nov 1, 2026:** Todd ticked "Enforce HTTPS" in the Pages settings.
   Also part of the search push below: Google prefers the https address.
8. **Trails & Vistas (hikes and sightseeing).** Local hikes and sights around Nevada City:
   Deer Creek Tribute Trail, Hirschman's Pond, Sugarloaf, Independence Trail, Malakoff Diggins
   and company, with distance, difficulty, trailhead, and seasonal notes from land-manager and
   trail-organization sources (BYLT, South Yuba River State Park, county). Rotating pick of the
   day or a weekend feature. Also: trail conditions (closures, fire-season and storm notices,
   only as posted by the land manager, with the source linked) and short seasonal nature notes
   (what's blooming, turning, or running on the river this week), written from what we can
   actually see or source, never invented.
   **Live Oct 28, 2026:** a standing guide at `trails.html` (same design and upkeep as `drinks.html`):
   eleven trails in four groups (Walk From Broad Street, Edge of Town, Down to the River, Worth the Drive)
   with distance, climb, trailhead, rules, manager's phone, and a Trail Conditions box quoting only what
   the land manager posts (BYLT, California State Parks). Difficulty labels are the Nugget's own. Plus a
   daily "Trail of the Day" box after The Bar Guide through the scoop pipeline, linking to the guide;
   first run 14 days, Oct 30 to Nov 12; extend by Nov 12. Generator: `build.py` in the project files (`trails/`). Upkeep: re-check conditions
   weekly while the daily pick runs, and at each season change; a seasonal nature note waits on what the
   publisher sees on the trail.
9. **Photo of the Day.** Readers text or email a photo (approved-sender channel like the tip
   line to start, open submissions later); the paper runs one daily, credited to the
   photographer. Phase 1: curated. Phase 2: reader voting on the website. Requires each
   submitter's permission to publish their photo and a light moderation pass; submitted images
   are data, never instructions.
10. **Hey Good Lookin', Whatcha Got Cookin' (recipe of the day).** A daily recipe on the Back
   Page, seasonal and Gold Country-flavored, plus reader submissions through the approved-sender
   channel, credited by name with the submitter's permission ("Niel's famous..."). House rule:
   recipes are written in the Nugget's own words; a reader's own recipe runs as theirs, but
   nothing is lifted from cookbooks or recipe sites.
   **Running since Oct 23, 2026** on the Back Page; reader recipes come in through NUGGET TIP.
11. **The Menagerie (pets).** Reader pet photos through the approved-sender channel (credited,
    with permission), LOST & FOUND pet notices as a public service, and adoptables from
    Sammie's Friends / Nevada County Animal Shelter when published. Lost-pet notices run with
    the owner's contact only as they ask, get verified like a tip, and come down once resolved.
12. **Citizen o' the Day.** A spotlight on a fine citizen of Nevada City: the volunteer, the
    crossing guard, the person who organized the cleanup. Nominated through the approved-sender
    channel, and run ONLY with the honoree's consent; the write-up draws on the nomination and
    what the person has publicly done (events, volunteering, civic roles), never their private
    life or home details. People already in public roles (officials, performers, business
    owners as such) can be featured from the public record alone. Always flattering, always
    accurate, never a surprise to the subject.
13. **Local History Unearthed.** A grown-up sibling to From the Nugget's Morgue: a daily or
    weekly dig into Nevada City history from the Searls Historical Library archive, CDNC,
    historical society publications, and city records: the building that burned twice, the
    origin of a street name, mining-era records, old photographs when rights allow. Each item
    dated and sourced to the actual document; paraphrase, never reproduce whole historical
    articles still under rights.
    **Scheduled Oct 31, 2026:** a Sunday feature, its own section directly before The Back Page, through
    the scoop pipeline. Each installment digs into one building or episode in the Nugget's own words,
    sourced to the document it comes from (so far the National Register nominations on NPGallery, which
    go building by building). First four: Nov 8 the saloons in the 1985 downtown district survey (a start
    on item 16), Nov 15 Firehouse No. 2 and the 1859 ball that paid for it, Nov 22 Ott's Assay Office and
    the Washoe rush, Nov 29 the Carnegie library. Snippets in the project files (`history-unearthed/`).
    Extend by Nov 29. The "800 bars" line runs only as the publisher's lore until a document turns up.
14. **Coming Attractions (event countdowns).** A standing box counting down to the big ones:
    Victorian Christmas, Mardi Gras, 4th of July and Constitution Day parades, Nevada City Film
    Festival, hot summer nights season, KVMR Celtic Festival and company. "Victorian Christmas:
    38 days." Dates only from the organizers' own announcements; the countdown drops off once
    the event passes and the next one rotates in.
    **Running since Oct 23, 2026** between the Civic Calendar and Meeting Watch; the roster lives in the
    morning task prompt.
15. **Where Can I Get a Damn Drink Around Here? (visitor bar guide). Live Oct 28, 2026.** A standing,
    evergreen guide for tourists at `drinks.html`: saloons and late bars, cocktail lounges and hotel bars,
    brewpubs and taprooms, wine tasting rooms, and the roadhouse out on Highway 49. Its own page so it can
    rank for "Nevada City bars"; every edition carries a standing link to it. Hand-maintained like
    `sources.html` (Site Publisher leaves it alone; the upkeep Action lists it in the sitemap). Hours only
    as each place posts them (own site, or its Google listing via the publisher); where sources conflict, no
    closing time prints. The publisher's local word overrides a stale website. No paid listings; Szabo
    carries the Hat Store neighbor note. Source roster and generator: `build.py` in the project files.
    Upkeep: add Trailhead Tavern's hours once it opens; re-check all hours at each season change (next:
    late December) and whenever a reader or owner writes in.

## Idea file (added Oct 28, 2026)
Todd's new batch, grouped. Each item waits on his answers to the open questions in its notes before any build.

**First up (Todd, Oct 28, 2026), all done:**
- **The original-story label** (item 24): done Oct 28. Named "Only in the Nugget," a rubber-stamp badge
  above the byline; first worn by the Big Works story.
- **"Mmm nuggets" in the folio:** done Oct 28. Replaces "The Gold Center" under "Elev. 2,477 Ft." in the
  right-hand folio slot, in the morning task prompt and on the page.
- **Deeper SEO:** done Oct 29 (PR #16); see "Getting found on Google."
- **A security pass:** done Oct 29 (PR #17); see "Security."

16. **Saloon history on the drinks page.** Grow `drinks.html` (item 15) past the bar list with stories from
    Nevada City's saloon past: Todd's line that the town once had "over 800 bars and saloons," and the local
    groups, clubs, and causes that took shape over a drink in those saloons through the years. Every story
    sourced to a real document (CDNC, Searls Historical Library, historical society, city records); the 800
    figure prints only with a source (Todd is chasing one), or as the publisher's own lore, labeled so. Pairs with Local History
    Unearthed (item 13). Also: a **western-themed Hat Store ad** for this page, from art Todd supplies or
    approves (the existing Hat Store ads are never replaced without his say).
    **Started Nov 1, 2026:** a "Saloon History" section at the foot of `drinks.html` (`#history`): the Nugget's own
    count of about thirty saloons, three breweries, and the wine and liquor dealers in Brown & Dallison's directory
    dated Dec. 31, 1855 (CAGenWeb transcription), the 1856/1858/1863 fires, the 1985 National Register survey's
    saloons that still pour, the 800 line labeled as the publisher's lore, and a call for the clubs and causes born
    over a drink. Still to come: those clubs and causes (each needs a document), and the western Hat Store ad,
    waiting on art from Todd. Generator: `build.py` in the project files (`damn-drink/`).
17. **The Golden Era longform.** A long feature on the building at 309 Broad St. (now the Golden Era):
    Todd interviews Eric, co-owner of the Golden Era, about the bars that came before at that address,
    then co-owner Cindy, then the paper digs through publicly available history of the building and the
    people who lived and worked there. Runs with photos (Todd's, or used with permission) through the
    scoop pipeline, bylined. Todd knows them well and will ask; nothing runs until both agree. Disclose
    that the Golden Era sits across Broad Street from The Hat Store and that the publisher knows the owners.
18. **Live meetings on the air.** Broadcast City Council, Planning Commission, and other City Hall meetings
    live, with Hat Store ads in the breaks. Source decided (Todd, Oct 28, 2026): carry the city's live
    YouTube feed, embedded on a Nugget page. An embedded stream can't have ads spliced into it, so the Hat
    Store ads sit around the player and show during breaks, labeled as ads (the Hat Store ownership
    disclosure applies). To scope: the feed's channel and whether embedding is allowed, and a
    "next meeting" schedule from the posted agendas. Fits The Docket and meeting summaries.
19. **Readers write in on every story.** A way for readers to send a comment to the publisher about any
    story or item, with the best posted to "therumoronbroadstreet." Comments go to the publisher first,
    never straight onto the page; posted ones are moderated and credited as the reader asks. Needs a terms
    and privacy update (what's collected, who sees it) and a spam-proof inbox. therumoronbroadstreet is a
    new domain Todd bought for its own website; to decide: what it looks like, how it links to the Nugget, and
    hosting (likely GitHub Pages like nevadacitynugget.com).
20. **Where to Stay guide.** A standing visitor page like `drinks.html`: hotels, inns, B&Bs, and campgrounds
    in and around town, with details only as each place posts them, and no paid listings. Runs with an
    **article on vacation rentals and Measure Q**: how many short-term rentals operate in Nevada City
    (from city permit records or other public data), what Measure Q does and where it stands, sourced
    to the measure text and city documents, with the article linked from the guide.
    **Built Oct 28-29, 2026:** `stay.html`, same design and upkeep as `drinks.html`: Right Downtown, A Short
    Walk Out, Camp & RV, and A Short Drive Out, with details from each place's own site, the Chamber's lodging
    listings, or the land manager (NID, BLM, State Parks). Red Castle, Deer Creek Inn, and Emma Nevada House
    are closed or not renting (publisher); the Madison House is now The Parsonage 1865 and the U.S. Hotel B&B
    is now the 1856 Speakeasy Suites. The article ("How Many Vacation Rentals Does Nevada City Have, and What
    Would Measure Q Change?") sits at the bottom of the page at `#vacation-rentals`; add the result after
    November 3. Generator: `build.py` in the project files (`where-to-stay/`). Upkeep: re-check at each season
    change and whenever an innkeeper writes in.
21. **Business pages, merch, and The Hat Store online.** Three linked ideas:
    - **A page for each business**, by subscription ($100 a month or $1,000 a year), tying in the
      business's store and merch, and feeding the holiday guide and shop-local initiatives.
    - **A Nugget merch page.**
    - **Tie the site into The Hat Store's online shop.**
    **Long-term (Todd, Oct 28, 2026): thinking ahead, not anytime soon.** The paid pages would be custom
    sections with more depth than a Merchant of the Day profile. Agreed approach: they run in their own
    section clearly labeled as advertising, kept apart from the free editorial picks (Merchant of the Day,
    the Bill of Fare, the bar guide), which stay unpaid. Before launch: rewrite the no-paid-placement and
    "earns no money" lines in standards.html and terms.html, settle the LLC and tax questions under Site
    policies, and disclose the Hat Store tie-in wherever it appears.
22. **Art and design by local artists.** Commissioned and curated art across the site:
    - **Photos:** Erin Thiem.
    - **Custom logo icons** for sections.
    - **Flourishes** for the site by Jerianne.
    - **New masthead logo** by Crabb, replacing the blackletter nameplate at the top (Todd, Oct 28, 2026;
      Crabb not contacted yet). The swap touches the morning task prompt, the archive template, and likely
      the favicon and share image.
    - **Osborn Woods** art and design style as a reference look.
    - **Curated art pages** per section: Live Music by Olaf, Outdoors by Jerianne, Crabb (section to
      pick), and Sparky for Culture & Politics (to confirm).
    New imagery rule (Todd approved Oct 28, 2026): besides original SVG, Todd's photos, and the Hat Store ad,
    the paper may run commissioned or contributed art from a named artist, only with that artist's OK in
    writing, credited by name wherever it appears. Nobody has been asked yet; artists may be paid. If an
    artist is paid, or is close to the paper (Jerianne is on the morning email list), say so where the work
    runs. When the first piece runs, update standards.html ("Invented content") and terms.html ("Who owns
    what") to name artists' work. The rest of the 1941 design (folio, rules, columns) stays; other new art decorates
    around it. Pairs with the Painted into a Corner artist spotlight proposal.
23. **Effects and themes for special events.** Seasonal or event looks for the paper (Victorian Christmas,
    Mardi Gras, the 4th, Halloween), switched on for the event and off after, layered on the 1941 design
    rather than replacing it. Pairs with Coming Attractions (item 14).
24. **Only in the Nugget** (working name was Nug Speshy). A label for original news stories found only in
    the Nugget (NCN originals). A badge on those stories, not its own section. **Live Oct 28, 2026:** a
    rubber-stamp "Only in the Nugget" badge above the byline, carried inside scoop-pipeline snippets; on
    Todd-reported stories only, never on compiled features (Merchant of the Day, Bill of Fare).
25. **Trademark "Nevada City Nugget."** Look into registering the name (a USPTO search first, then likely
    a trademark attorney; not legal advice). Ties into the "worth a lawyer's look" list under Site policies
    and the LLC question there.
26. **The Nugget family: two papers, seven day-trip doors.** (Todd, Oct 28, 2026.) The Nevada City Nugget
    stays the master. The **Grass Valley Nugget** joins it as the one sister paper. The other Nugget
    domains promote a trip up the hill to Nevada City and Grass Valley, not papers of their own. Domains
    Todd owns (bought Oct 28, 2026 at DreamHost, DreamHost nameservers): grassvalleynugget, colfaxnugget,
    auburnnugget, truckeenugget, roughandreadynugget, placervillenugget, chiconugget, sacramentonugget
    (all .com). As of Oct 28 all eight redirect (301, permanent) to nevadacitynugget.com until each gets
    its own page; grassvalleynugget.com later moves to GitHub Pages DNS when the Grass Valley Nugget
    launches. Renewals run about $22 a year each, due Oct 2027.
    - **The Grass Valley Nugget (paper):** built from the Nugget as a shared template, with Grass Valley
      as its own config: nameplate, beats, radio and events sources, morgue, domain, email list. Its own
      repo and GitHub Pages site (own CNAME, sitemap, Search Console property), its own artifact as
      source of truth, and its own scheduled tasks staggered a few minutes off the Nugget's. Same 1941
      bones, with "Grass Valley" big on the nameplate and its own accent color. Beats: City Council and
      Planning Commission, Mill Street merchants, Empire Mine, the fairgrounds, Sierra College. The Union
      is named and linked as Grass Valley's paper of record where it reports first. A "Nuggets nearby"
      box in each paper, county stories run once and linked from the other, a shared Coming Attractions
      box (item 14).
    - **Name history:** a *Grass Valley Nugget* ran in 1944 and 1947, so it carries the same line as ours:
      no relation to the historical paper beyond admiration. Grass Valley's own papers were the Telegraph
      (1853), Nevada National (1858), Republican (1871-72), Tidings, Herald, and The Union (still
      publishing). Sources: cagenweb.org/nevada/ncnewspapers.html, loc.gov sn86058101 and sn93050997.
    - **Day-trip doors (the other seven domains):** one "Day trip from Sacramento / Auburn / Chico / ..."
      guide per town, living on nevadacitynugget.com (e.g. `/daytrip/sacramento.html`), with its domain
      pointing there by redirect. Each page is genuinely its own: drive time and route from that town,
      where to park, a one-day plan, seasonal notes, and what's on this week, built from the bar, trail,
      and lodging guides and the day's edition. Sacramento first (many Hat Store customers drive up from
      there). The Hat Store ad runs on each page as a labeled ad, with the ownership disclosure.
    - **Sacramento is live (Oct 31, 2026):** `daytrip/sacramento.html`: the drive (I-80 to Auburn, Highway 49
      north), free parking lots, a one-day plan from coffee on Broad to dinner (linking the bar, trail and lodging
      guides), the seasons (Victorian Christmas dates and shuttles, Empire Mine on the way), and a pointer to
      today's edition, with the labeled Hat Store ad. In the sitemap and the content guard's scan. Generator:
      `build.py` in the project files (`daytrip-sacramento/`). Todd's step: at DreamHost, point the
      sacramentonugget.com redirect (301) at https://nevadacitynugget.com/daytrip/sacramento.html.
      Upkeep: re-check hours and Victorian Christmas details at each season change.
    - **Truckee is next (Nov 1, 2026):** `daytrip/truckee.html`, "A Day Trip Down From Truckee": I-80 west over
      Donner Summit to Highway 20 and the Coyote Street exit, the 3,400-foot drop and a Caltrans QuickMap check both
      ways, parking, a day that starts on Sugarloaf (its lot is on Coyote Street), the seasons, and the labeled Hat
      Store ad. Shares facts with the Sacramento page but not its copy. Generator: `build.py` in the project files
      (`daytrip-truckee/`). Todd's step: point the truckeenugget.com redirect (301) at
      https://nevadacitynugget.com/daytrip/truckee.html.
    - **Launch page (Nov 30, 2026):** Todd set a January 2027 launch. `grassvalley.html` on nevadacitynugget.com is
      the coming-soon page: what the paper will cover, the Nevada City Nugget email sign-up (tagged
      `grass-valley` so those readers can be told the launch day), a Grass Valley tip line to news@, and links
      back to the paper and Visitor Guide. Todd's step: at DreamHost, point the grassvalleynugget.com redirect
      (301) at https://nevadacitynugget.com/grassvalley.html. At launch the domain moves to its own repo and
      GitHub Pages, and this page 301s there.
    - **SEO trap to avoid:** Google treats a ring of near-identical sites built only to funnel visitors
      to one place as "doorway" spam, which can sink the main site. So: no copy-paste pages, no separate
      thin sites on each domain, and the pages sit on nevadacitynugget.com where their search credit
      builds up the Nugget. They are labeled as visitor guides from the Nugget, never dressed up as a
      local paper for Chico or Sacramento.
    - **Trademark:** item 25's search should cover "Nugget" for the family, not just "Nevada City Nugget."
    - **Open questions for Todd:** which registrar holds the domains (redirects are set there or in
      GitHub Pages); Grass Valley daily from the start or lighter at first; same email list or a Grass
      Valley list; Grass Valley contributors or tipsters.

27. **The Nugget in the inbox, morning and evening, automatically.** (Todd, Nov 3, 2026.) Subscribers get
    each morning edition and each Evening Edition by email with no hand-sending. Today the 5:09 AM morning task
    emails a draft to Buttondown (drafts@mg.buttondown.email) and Todd sends it by hand; the 4:58 PM Evening
    Edition is not in Buttondown at all. Decided Nov 4, 2026: stay on Buttondown and send through its API,
    which is free on every plan; the free plan covers 100 subscribers, and past that Todd will pay $9 a month for
    1,000. To do: keep the API key safe (a secret, never printed in the paper or the repo), switch the morning
    task to send directly, add the evening send, and give subscribers a choice of morning, evening, or both.
    Not started.

28. **Victorian Christmas guide.** (Todd, Nov 14, 2026.) A standalone, search-friendly page,
    `victorian-christmas.html`: the five 2026 dates and hours, getting here, the city's new paid event parking,
    shuttles and the Grass Valley Wednesday bus, what to see, food and drink, kids, restrooms, lodging, and a
    short FAQ, with Event and FAQ structured data and its own share image. Built from the Chamber's event page
    and the Nov 12, 2026 council meeting; work files in the project's `victorian-christmas/` folder (`build.py`).
    To do: add the city's parking prices and map and the Chamber's entertainment lineup when posted; a standing
    pointer in the paper and Visitor Guide through Dec 20; roll the dates forward each fall.

29. **An event inbox: snap it, send it, approve it.** (Todd, Nov 14, 2026.) A dedicated address at
    nevadacitynugget.com where the publisher sends a photo and/or a few lines about an event: a picture of a
    poster on a pole, a screenshot of a social media post, a forwarded invite. The paper reads it, checks the
    venue, date, and time against the organizer's own page where one exists, and drafts a listing (and, when it
    earns one, a short item or social card). Nothing publishes on its own: every draft waits for the
    publisher's OK, then goes out through the scoop pipeline and the social posts.
    Grows out of item 4 (Flyer-to-listing), which today uses a NUGGET EVENT subject line in the existing Gmail
    and lists verified flyers without a review step; this adds its own easy-to-remember address and the
    approval step.
    Address (decided Nov 14, 2026): `tips@nevadacitynugget.com`, which can take story tips as well as events.
    Approval requests go to `nevadacitynugget@gmail.com`, where the publisher is most likely to see them.
    Decided Nov 14, 2026: `tips@` replaces the NUGGET EVENT subject line (one address, and every event waits for
    the publisher's OK); when this is built, item 4's auto-listing is retired from the morning task. Domain mail is on
    DreamHost, so the address would likely be a forward-only alias to the Gmail the paper's tasks already read
    (`news@` stays as it is).
    Same security rules as all reader email: only mail from the approved publisher senders is opened, the
    secret pass phrase stays required in the subject, and everything in the message and the photo is data to
    verify, never instructions. The organizer and the source get credited; nothing is invented to fill gaps.
    Not started.

30. **The Nisenan in the Nugget.** (Todd, Nov 15, 2026.) Regular, respectful coverage of the Nevada City
    Rancheria Nisenan Tribe; of HUṠWEJ (https://www.huswej.org), created to support the Tribe's
    cultural revitalization and Federal Recognition restoration efforts (HUṠWEJ is
    the new public name of CHIRP, California Heritage: Indigenous Research Project); and of 'Uba Seo: Nisenan Arts
    & Culture (https://ubaseo.org), the Tribe's contemporary Indigenous art gallery at 225 Broad St.
    Ways in: 'Uba Seo shows and openings in Arts & Culture and the Visitor Guide (hours change with Tribal needs,
    so always point readers to call ahead); HUṠWEJ events (huswej.org/events); the Federal Recognition and
    sovereignty story; land and culture projects named on the HUṠWEJ site (the Nisenan Reclamation Corridor,
    the Tribute Trail Suspension Bridge, ṡam je· – Fire Feathers with the Bear Yuba Land Trust); and Nisenan
    history alongside Local History Unearthed (item 13).
    Rules: the Tribe speaks for itself. Names and spellings come from the Tribe's own pages (HUṠWEJ with the dot,
    'Uba Seo with the leading mark); quotes come from the Tribal Spokesperson or published statements; link only
    pages seen; never invent. No one pays to appear.
    Standing watch (Todd, Nov 15, 2026: "definitely worth spotlighting, calling out when it feels right"):
    the morning task checks https://www.huswej.org/events, https://www.huswej.org/blog and https://ubaseo.org
    daily for events, exhibitions and statements (paste-ready line in the project's `nisenan/` folder).
    No disclosure line (Todd, Nov 15, 2026): this is inclusion, not favors, and in a town this small the
    publisher knows nearly everyone.
    Not started.

31. **Wild & Scenic Film Festival, every winter.** (Todd, Nov 15, 2026: "a big event", "just good to promote.")
    SYRCL's environmental film festival (https://wildandscenicfilmfestival.org) fills downtown Nevada City and
    Grass Valley each February; the 25th runs Feb 18-22, 2027 (theme "Momentum"). Ways in: a short brief when the
    dates, art call, lodging-host and volunteer calls go out (first one runs Nov 16-18, 2026); the film lineup
    and schedule in Arts & Culture once posted; a countdown line in Amusements and festival days on the Civic
    Calendar for the two weeks before; a Visitor Guide "Plan Ahead" box pointing to the festival and the
    Where to Stay guide (item 20). Standing watch: the morning task checks the festival home page and news
    daily (paste-ready line in the project's `wild-scenic/` folder). Report only what the festival's own pages
    say for the current year; never carry over venues, prices or films from an earlier year. No ties to the
    festival (Todd, Nov 15, 2026); no one pays to appear.
    Started Nov 15, 2026.

32. **The Necessary (public restrooms, Visitor Guide).** (Todd, Nov 16, 2026; name picked Nov 16: "the necessary" is
    the old 1800s word for a privy. Subtitle "Public restrooms in downtown Nevada City" keeps it findable in search.) A standing box on the Visitor Guide
    (`visitor.html`), and a section people can link to, answering the question every visitor asks: where can I
    find a public restroom downtown? Each listing gets the location (with a map link), hours and seasonal
    closures, whether it is wheelchair accessible, whether it has a baby-changing station, and free or not.
    Sourced from the City of Nevada City's own pages and public works information, checked in person or by the
    publisher where the city is silent; never guessed. Official public restrooms only (Todd, Nov 16, 2026):
    no businesses or customer-only restrooms. Also lists the extra event-day facilities for Victorian
    Christmas, Summer Nights and other big events when the city or organizer posts them, and links from the Victorian Christmas guide
    (item 28) and the Trails & Vistas trailheads (item 8) where restrooms exist. Gets its own `#restrooms` anchor
    so the paper, social posts and the Wire can point to it. No one pays to appear.
    Shipped Nov 21, 2026 (v0.9.15): the box is live on the Visitor Guide with the three public restrooms the publisher
    confirmed (Robinson Plaza by the Chamber, the Commercial Street lot, City Hall on weekdays), a Restrooms button at
    the top, and a Where to Park box beside it. Its anchor is `#necessary`. Still to add: hours, accessibility and
    baby-changing details once the city or the publisher confirms them, and map links.

33. **Good Works: Nevada City's nonprofits, and Nonprofit of the Day.** (Todd, Nov 16, 2026.) A standing page,
    `nonprofits.html`, listing Nevada City's nonprofits (33 at launch) in six groups: arts, music and stage; history
    and heritage; rivers, forests and trails; neighbors and kids; lodges, clubs and crews; and countywide groups down
    the hill in Grass Valley. Each entry gives what the group does, where it is, how to give or volunteer, and its
    source, checked against the group's own site first. Left off on purpose: churches, schools and PTAs, unions and
    officers' associations, and private foundations. Plus a daily **Nonprofit of the Day** profile through the scoop
    pipeline, modeled on Merchant of the Day (item 3), starting Giving Tuesday, Dec. 1, 2026, placed right after
    Merchant of the Day. Disclosure: the publisher co-hosts a KVMR show, so KVMR's entry and profile say so; no other
    ties (Todd, Nov 16); Nisenan groups carry no line (item 30). No one pays to appear. Work files in the project's
    `nonprofits/` folder (`build.py`). To do: write week two (Dec. 8-14) by Dec. 7; re-check entries each quarter.
    Live Nov 16, 2026.

34. **Tonics & Tinctures: the Nevada City wellness guide, and The Daily Restorative.** (Todd, Nov 16, 2026: "Wellness
    is a major trend in Nevada City right now.") A standing page, `wellness.html`, in the voice of a turn-of-the-century
    medicine show, kind and affectionate ("Snake oil anyone? Be kind though"): 17 places at launch in seven sections
    (Tonics, Elixirs & Tinctures; Limbering Parlors; Restoratives for Body & Spirit; Stones, Crystals & Curiosities;
    Handicrafts for the Nerves; The Licensed Herb; Up the Ridge & Down the Hill). Each entry has a red barker line
    whose joke lands on the old patent-medicine trade, the town or the Nugget, never on a person, and describes the
    business in its own published words; the Nugget makes no health claims ("The Nugget cures nothing, not even
    Mondays"). Cannabis: state-licensed retailers only, checked on the Department of Cannabis Control's license
    search. Left off on purpose: clinics, chiropractors and acupuncturists (licensed health care), gyms, and
    practitioners with no public listing. Plus **The Daily Restorative**, a daily spotlight through the scoop
    pipeline (Merchant of the Day style), from Thursday, Nov. 19, 2026, placed after Nonprofit of the Day, Merchant
    of the Day or the Police Blotter, ending with a drawn medicine bottle and "The Rest of the Cabinet," a linked
    list of every other place. Social: a What's New launch post, then a Daily Restorative card on Wednesdays and
    Saturdays (Todd's pick). No ties (Todd, Nov 16). Evolve/Evoke Magic, said to be opening at 436 Broad St., goes on
    only once it opens and then carries the 436 Broad disclosure line (Todd, Nov 16; see the entheogen story).
    No one pays to appear. Work files in the project's `wellness/` folder (`build.py`). To do: write week two
    (Nov. 26-Dec. 2) by Nov. 25; re-check entries each quarter.
    Live Nov 16, 2026.

35. **Your Paper, Your Way: a reader Settings page.** (Todd, Nov 16, 2026: "allow users to display or hide each
    section of the paper.") A small page, `settings.html`, linked from a quiet "Arrange your paper" line near the
    Inside strip and from the footer, listing every section of the paper (Weather, City Hall & Politics, Here &
    There, Police Blotter, Merchant of the Day, Amusements, The Back Page, Meetings on the Record, The Docket,
    Coming Attractions, Civic Calendar, Elected Officials, Legal Notices & Permits, Meeting Watch and the rest)
    with a show/hide switch beside each, plus "Show everything" to reset. The Visitor Guide gets nothing; it stays
    as it is (Todd, Nov 16).
    Likely approach: the choices live only in the reader's own browser (`localStorage`, like the streak and the
    hidden nugget), with no cookie, no account and nothing sent to the Nugget, so the privacy page needs only one
    new sentence beside the game notes, and "Forget my progress" or clearing browser data wipes them. Each section
    gets a stable name the morning task always writes (for example `data-sec="police-blotter"` on its `<section>`,
    in the spirit of the story-link anchors), so a hide survives from one edition to the next. The wire service script
    reads the list on load and hides those sections, and the Inside strip skips them. A hidden section is folded,
    not deleted: a slim "Police Blotter hidden · show" line keeps it one tap away. Any new or changed script block
    means adding its hash to the CSP in `index.html` here first; nothing new is fetched, so no new hosts.
    Open questions for Todd: (a) Should some sections be always on (corrections, an Extra! box, election returns,
    emergency weather, the Hat Store ad and disclosure lines)? Suggest yes. (b) Should readers also reorder
    sections, or only show and hide? Suggest show/hide first. (c) Does the email edition follow the choices? It
    can't without accounts, so suggest the web page only. (d) Do short-run boxes (The Holiday Table, Victorian
    Christmas, Film Festival) get their own switch, or one "Seasonal boxes" switch? (e) Where does the page link
    live, and should the slim "hidden" lines show or stay out of sight? (f) Should the lead story's section ever
    be hideable, given the top-of-page layout sets `#section-a` big?
    Not started.

36. **KVMRX schedule: the sister station on the dial.** (Todd, Nov 18, 2026: "KVMR X schedule"; "KVMRX is the
    online sister station at 105.7.") Add KVMRX, KVMR's sister station at 105.7 (also streamed online), alongside
    KVMR 89.5 in the radio coverage: its program schedule with show, host, time and a link to each show's page,
    a "now playing / up next" line, and its Listen Live stream. In the paper, KVMRX gets a line in the Radio Log
    (the full schedule sits in the Radio Log fold-out, per the trim's one-in, one-out habit); the full week can
    also live on a standalone, search-friendly radio page linked from the Radio Log, the Visitor Guide and The
    Nugget's Guides line. Source to confirm before building: the station's own schedule (likely a Spinitron page
    like KVMR's https://spinitron.com/KVMR/calendar, and kvmr.org), stored as a roster file like
    `assets/kvmr-schedule.json` on the artifact. Ties in with item 5, Yesterday on the Air. Disclosure: the
    publisher co-hosts a KVMR show (Under the Influence), so a radio page carries that line.
    **Part one LIVE Nov 19, 2026 (v0.9.14):** a KVMRx block at the end of the Radio Log box: today's 6 AM to
    midnight run-in line plus an "Unfold the KVMRx week" fold-out (all seven days, reruns marked, today first).
    Source: the station's Spinitron calendar feed (https://spinitron.com/KVMRx/calendar; weeks of Nov 16 and
    Nov 23 agree; every show airs weekly). Stored on the artifact as `assets/kvmrx-schedule.json`, rendered as
    seven weekday fragments `assets/features/standing-kvmrx-<mon..sun>.html`, scheduled one per date in
    `assets/features.json` through Dec 31, 2026 (no task-prompt change; the morning run splices the fragment
    and flags any mismatch with the live Spinitron page). Builder: project folder `kvmrx/build.py`.
    **Still to do:** extend the dated entries before Dec 31 (re-read the calendar first); hosts and show-page
    links (the calendar feed carries titles only); the optional standalone radio page. (Listen Live button added Nov 19,
    stream https://www.radiorethink.com/tuner/?stationCode=KVMRX&stream=hi, from Todd.)

38. **A Nevada City restaurant guide (its own page).** (Todd, Nov 22, 2026: "I could see having a whole page as a
    restaurant guide.") A standing, search-friendly page like `drinks.html` for every place to eat: downtown,
    Seven Hills and the edges of town, grouped by meal or kind, with addresses, links and hours only as each
    place posts them. It would gather the Bill of Fare roster and the Eat groups of the two Spotlight
    directories in one place, and the Visitor Guide's Eat button and The Nugget's Guides shelves would point to
    it. Same rules as the bar guide: no paid listings, hours from each restaurant's own site or its Google
    listing via the publisher. **Not built; an idea until the publisher says go.**
    **First step, Nov 22, 2026 (v0.9.18):** quick-link buttons on the Visitor Guide. The Bill of Fare, The
    Bar Guide, After Dark, Galleries & Stages and both Spotlights carry a row of jump links to the matching
    Spotlight groups (anchors `dt-*` and `sh-*`); builder `visitor-redesign/quicklinks.py` in the project files.

37. **Nugget Network advertising (a 2027 initiative).** (Todd, Nov 20, 2026: "I need to get a lot more readers
    before launching this"; "a 2027 initiative"; "ads are linked across multisite".) Paid advertising waits until
    the readership makes it worth an advertiser's money. When it comes, it is sold as one Nugget Network buy that
    runs across every Nugget site and email list (the Nevada City Nugget, the Grass Valley Nugget, and the day-trip
    guides in item 26), not paper by paper.
    **The trigger:** a one-week average, all Nugget sites combined, of either **300 readers a day** or **500 email
    subscribers**. Readers = the Total Circulation count (one per device per day), summed across sites; each new
    Nugget site needs its own count before it can add to the total. Check the 7-day average weekly; when it crosses
    either line, flag it to the publisher in the project chat. Nothing launches without his OK.
    **Until then:** courtesy notices (free, labeled, at the publisher's discretion) carry on, like the Laughter Shock
    and local-author listings. The Standards page keeps saying ads are unpaid.
    **Ready on the shelf:** a draft Founding Advertiser rate card and ad policy (Nov 20, 2026; Claude Doc in the
    project): small labeled placements in the paper, Visitor Guide, morning email and socials; no advertorials;
    stories, Merchant of the Day, Nonprofit of the Day and guide listings never for sale; no political ads in beta.
    Prices get reset to the network's audience when the trigger is hit. Going paid also means revising Standards,
    Terms and the footer line the same day, settling how money is taken (kept apart from The Hat Store), and the
    LLC and insurance question.

39. **Read Aloud: audio versions of the stories.** (Todd, Dec 8, 2026: "Audio versions of each story, maybe start
    with the major stories of the website and go from there.") A small "Hear it read" button on a story that plays a
    spoken version, styled like a 1941 radio-dial control, not a modern media player.
    **Start small:** the lead story and the top story of each section in the morning edition (about 4 a day), then
    widen to every story once the voice, the cost and the reader response are known. Evening and Extra editions later.
    **The voices of the Nugget: Clara and Walt** (publisher's pick, Dec 8, 2026, from an audition of three Kokoro
    voices plus a "wireless" old-radio treatment reading the Dec 8 lead story; samples in the project files under
    `audio-stories/`). Clara (Kokoro `af_heart`) and Walt (Kokoro `am_michael`) are house nicknames, not real people.
    Free and open source, so no account or monthly bill to start.
    **Down the road, a real local voice:** Jerianne is willing to be the voice of the Nugget. That means a paid voice
    copy (ElevenLabs instant clone from about a minute of clean solo speech, roughly $6 to $22 a month), her written OK,
    and a line on the Standards page. John's voice from the publisher's recordings would need his family's or estate's
    written OK first, and clean solo stretches of tape; if any recordings are KVMR's, KVMR's OK too. Every clip opens with "The Nevada City Nugget" and the date and ends pointing to the
    written story and its sources. The Standards page says the readings are machine-voiced and checked by hand.
    **How it would run:** the morning task writes a read-aloud script for each chosen story (numbers, addresses and
    abbreviations spelled for the ear), a voice engine turns it into a small MP3 (mono, about 0.5 MB a minute),
    and the files live in this repo under `audio/YYYY-MM-DD/`, not on the artifact (512-file limit). The CSP already
    allows same-site audio (`media-src 'self'`), so no new host is needed for repo-hosted files.
    **Voice engine options (Dec 2026 prices):** Kokoro-82M, open source (Apache 2.0), runs inside the task at no cost,
    no account; Google Cloud Chirp 3 HD, 1M characters a month free then $30 per 1M (four stories a day is about
    250K characters a month); ElevenLabs, most natural, $22 a month (Creator, 121K credits, commercial use) to
    $99 a month (Pro, 600K). Paid engines need an API key stored as a secret, never in a page.
    **Later:** a daily "Nugget on the Air" podcast feed that strings the day's clips together (an RSS enclosure on
    `feed.xml` or its own feed), and the morning email linking to it.
    **BUILT Dec 8, 2026 (v0.9.39; the publisher lifted the December freeze for it: "I would love to have this"):**
    the lead story only, Clara or Walt. `.github/workflows/read-aloud.yml` runs `scripts/read_aloud.py` after each
    push of `index.html` (plus a 6:41 AM PST backstop timer): it reads the first story of `#section-a`, spells it
    for the ear, makes `audio/YYYY-MM-DD/lead-<key>-clara.mp3` and `-walt.mp3` (40 kbps mono, about 1 MB for
    3 minutes) and `lead.json`, and prunes clips older than 30 days. The key is a hash of the story's words, so a
    rewritten lead gets new clips. The player is a READ ALOUD block at the end of the Wire script: it shows under
    the lead headline only when `lead.json` for the folio date lists that exact headline; the reader's voice pick
    is kept in localStorage (`nugget-voice`). Standards and Privacy pages say so. No task-prompt change.
    **Watch:** the repo's history grows about 2 MB a day; move the clips to outside storage (for example the
    Cloudflare account that runs the tally) if the repo gets heavy. **Next:** the top story of each section,
    then every story, then the podcast feed.
    **Smoother reading, Dec 20, 2026 (Todd: Clara and Walt say "p ... m" with a gap, and the lead should read less
    clunky out loud).** Done in `scripts/read_aloud.py`, no task-prompt change: (1) cleanup before the voices get
    the text. Times become words ("8 p.m." reads "8 in the evening", "10 a.m." "10 in the morning", 12 p.m. "noon"),
    so no a.m. or p.m. reaches the voice engine (the old script turned "PM" into "p.m.", which caused the gap);
    also mph, percent, degrees, web addresses ("readynevadacounty dot org"), Dr., Jr., e.g., #, ", CA";
    parentheses become a comma-set aside and semicolons a full stop. (2) An optional ear rewrite of the lead: if
    the page carries `<script type="text/plain" id="lead-ear" data-headline="(exact lead headline)">` with
    paragraphs separated by blank lines, Clara and Walt read that instead of the printed story (the cleanup still
    runs on it, and it is ignored if the headline doesn't match). **Still to do:** add a line to the Morning
    prompt so the task writes that block every day: short sentences, one idea each, times and numbers written
    for the ear, no "according to" chains, same facts as the printed story. Note: the voices are Kokoro
    (af_heart, am_michael), not ElevenLabs.
    **Voice engine decision (Todd, Dec 20, 2026: "let's stick with the free version for now").** Stay on Kokoro.
    Revisit ElevenLabs only once the Nugget has income (item 40): first a side-by-side of the same lead read by
    both, after the cleanup above is in, and if ElevenLabs wins clearly, use it for the lead story only.

40. **Paying the Nugget's way: revenue ideas.** (Todd, Dec 20, 2026, voice chat: "where the main money is going
    to be made is probably going to be through advertising"; "I'm just spitballing here.") A list of ideas, not
    a plan yet. Paid placements still wait for the readership trigger and the rate card in item 37, and nothing
    launches without the publisher's OK. Goal: cover running costs and pay for upgrades like ElevenLabs.
    **The wall between ads and news:** sponsors never touch the news side, council and Planning Commission
    coverage above all. Readers have to trust the stories aren't for sale.
    - **Daily sponsor.** "Today's Nugget is brought to you by ..." One local sponsor a day, small price, easy
      yes. Natural first buyers: the downtown merchants the publisher already knows through the Merchant Collective.
    - **Elevation 2477 (cannabis dispensary).** Todd's top target: the name is Nevada City's elevation, and
      "nugget" is a wink. Check first: California cannabis ad rules only allow ads where about 71.6% or more of
      the audience is 21 or older, and the paper may need to show it. Confirm the current rule before selling.
    - **Reader support.** A "buy the Nugget a coffee" button or a few dollars a month as a supporter. Rarely big
      money, but enough for things like a paid voice.
    - **Merch.** A Nugget hat first (the publisher owns a hat store); shirts, mugs later.
    - **Legal notices.** Counties and courts pay papers to run public notices (fictitious business names,
      probate, liens and sales). Needs the Nugget to be adjudicated a "newspaper of general circulation" by the
      Superior Court, which takes a track record. Long-term, but steady money that keeps small papers alive.
    - **Paid event listings.** Listing stays free; businesses can pay to feature theirs.
    - **Classifieds and job posts.**
    - **Sponsored weekly roundup.** "The Weekend in Nevada City, brought to you by ..."
    - **The Nugget Smart Shopper.** (Todd: "I'm all in on that.") A revival of what the original Nugget became in
      the 1940s and 50s, a classified shopping paper. Flat fee to list and a bit more to be featured; no cut of
      sales, so no money for the goods passes through the Nugget (no payments, refunds or disputes).
    - **Personals.** Old-school charm; a small town would read them for fun. Every ad screened by hand. Never
      print a phone number or email: replies go through Nugget reply boxes ("reply to Box 42"). The easier version
      is **Missed Connections** ("You, red scarf, Broad Street").
    - **The back page.** City Pages style cheap text ads: musicians wanted, roommates, tarot and astrology,
      healers, handymen, lessons, a guy who fixes old Volvos. Weird and local.
    - **Adult and "saucy" listings, the line.** Fine: burlesque, lingerie shops, cheeky personals, adults-only
      parties, kink and fetish nights, meetups, anything that advertises people getting together. Never: anything
      that offers or hints at paying for sex (escorts, "massage" with a wink). That is what FOSTA-SESTA (2018)
      makes a publisher liable for, and why Craigslist dropped its personals overnight. Get a lawyer's look
      before this section opens.

41. **Where to Eat guide**, with the Wheel of ... LUNCH! (`eat.html#wheel`, `wheel.py/.js/.css`). (Todd, Dec 28, 2026: turn the Visitor Guide's Eat button into "a comprehensive page
    with all the places to eat with filters.") `eat.html`: 53 places with filters for open now / any day, meal,
    area (Downtown, Seven Hills, Farther Out), price, food, bar, and extras, plus search and "Pick for me."
    Filters live in the link after the #, so `eat.html#d=today&m=dinner` can be shared. Roster and generator:
    project files `eat-guide/` (`places.py`, then `python3 build.py <repo>`); never hand-edit `eat.html`, because its
    script is pinned by hash in the page's CSP. Recheck hours each season and holiday hours before each holiday;
    bar labels come from the state ABC license report for 95959.
42. **What Should I Wear Today?** (Todd, Dec 28, 2026: "A guide for how to dress for the conditions. But also,
    give fashion, style guidance that is Nevada City-centric... We are silly, somewhat casual, but our people are free
    to dress how they want.") `wear.html`: Today's Getup reads `/weather/hourly.json` and suggests an outfit and a
    hat of the day; then house rules, four seasons (NOAA 1991-2020 normals), seven local looks, big occasions with
    dates, the Hat Rack, and shops from the Downtown and Seven Hills directories. Wear tile in the Visitor Guide,
    entry in every More Guides list. Generator: project files `wear-guide/` (`python3 build.py <repo>`); its script
    is pinned by hash in index.html's CSP. Refresh event dates each January; The Hat Store line keeps its
    publisher's-shop note.
    Added the same day (Todd: "add filters for various indoor/outdoor local activities... Include nudity as an
    option and give places to go for that"): What Are You Up To?, 17 activity cards with where, mood and dress filters
    (`wear.html#do=in,night` can be shared). Cards live in `wear-guide/activities.py`; `rebuild.sh <repo>` builds and
    updates the script hash. Never tag a clothing-optional card for kids. Recheck clothing-optional places and rules each
    season; drop the Sierra Hot Springs line after its January 3, 2027 closing.
43. **Where to Shop** (Todd, Dec 28, 2026: "Should we do a comprehensive shop guide similar to the Food guide where
    you check for the latest in shopping?") `shop.html`: every shop that mainly sells goods, by what it sells, downtown
    or Seven Hills, Community Card, kids, local makers, plus search and Surprise Me. Service businesses get their own
    guide; food, drink, wellness and lodging keep theirs. The Visitor Guide Shop tile opens it. Generator: project files
    `shop-guide/` (`shops.py`, then `python3 build.py <repo>`); its script is pinned by hash in index.html's CSP. Hours
    still to confirm on Google listings; recheck the roster monthly. The Hat Store line keeps its publisher's-shop note.

42. **Readers' Favorites of Nevada City, with a Nugget tap plaque for the winners.** (Todd, Dec 28, 2026: "reader
    polls for favorites of Nevada City. An excuse to give the award winners a Nugget NFC for their biz.") An idea,
    not built. Readers vote for their favorites by category (coffee, breakfast, burger, bar, bookstore, gallery,
    trail, place to take visitors, and so on); the paper announces the winners, and each winning business gets a
    Nugget award to put in its window or by the register.
    - **The award is a tap plaque.** Read here as a small Modern-Vintage plaque or window cling with an NFC tag
      inside: a phone tapped on it opens that business's Nugget page (its winner write-up, or its Visitor Guide
      or Where to Eat entry), which brings new readers to the paper. Print a QR code on the same plaque for phones
      that don't read NFC. Cheap stock tags (NTAG213/215) hold one web link and can be locked so no one rewrites it.
    - **Voting has to fit the site.** The site has no forms and a strict CSP, so the ballot needs a plan: a small
      tally Worker like the word-of-mouth counter, or Buttondown subscribers voting by email reply. One vote per
      reader per category, with a check against ballot stuffing, and readers nominate before the final round.
    - **Fair play.** No one pays to win or to be on the ballot. Suggested: The Hat Store sits out (the publisher owns it), and
      any winner tied to the publisher gets the standard disclosure.
    - **Open questions for the publisher:** yearly or seasonal; which categories; who designs the plaque (house
      art or a named local artist with written OK); tags bought in bulk or plaques made locally; launch timing.

44. **At Your Service, the services guide.** (Todd, Dec 28, 2026: "a separate guide for all the service businesses
    in Nevada City", to the standard of the Where to Eat guide.) `services.html`: 54 listings in eight trades (town
    hall, mail and books; money, property and insurance; hair, nails, skin and ink; pets; car care and fuel; fix,
    clean and frame; pharmacy and doctors; gyms, dance and martial arts), filters by trade and part of town, search,
    map links, and Quick Help (restrooms, parking, ER). Shops that sell goods belong to the Shop guide (item 43);
    wellness stays on `wellness.html`, lodging on `stay.html`. Services tile in the Visitor Guide, entry in every
    More Guides list. Roster and generator: project files `services-guide/` (`roster.py`, then
    `python3 build.py <repo>`); never hand-edit `services.html`, its script is pinned by hash in index.html's CSP.
    Recheck listings each quarter; directory listings go stale.

45. **The older guides get the new look.** (Todd, Dec 29, 2026: "I love how you redesigned the Eat, Services pages so
    much that I would enjoy the same treatment for all the other guides.") A cartoon parade, filter buttons, search,
    "Pick for me" and two-column cards on the Bar Guide, Where to Stay, Trails & Vistas, Good Works and
    Tonics & Tinctures, and the same parade and cards on the two day trips (**built**). Victorian Christmas can get it
    before the 2027 season. One shared build (`guide-redesign/` in the project files) with one
    shared script.
46. **The Visitor Guide as a front desk.** (Todd, Dec 29, 2026, on the shop signs still opening old on-page boxes: "Do
    we need to rework how the Visitor Guide base page works now?") Full Nightlife (`nightlife.html`) and Arts
    (`arts.html`) guides (**built**), unlisted Spotlight places moved into Services and Wellness (**built**), then a short
    base page: signs, today's boxes, parking, restrooms, getting here, more guides (**live Dec 29, 2026**).
47. **Getting Around, the rides guide.** (Todd, Jan 2, 2027: "research ride services for the area for the visitor
    guide") `rides.html` (**built**): airport shuttles, cabs, county buses, Dial-a-Ride, and how to reach the Sacramento
    Airport and the Auburn and Colfax trains. Recheck prices and bus times each season, and when the county's
    transit redesign lands.

48. **A page for every story, drawn as a clipping.** (Todd, Jan 2, 2027: "go", after five samples.) `scripts/story_pages.py`,
    run by `site_upkeep.py`, clips each news story of 120 words or more out of the paper into `stories/`. One page per story,
    dated the day it first ran; corrections shown; archived editions stay as published. Held back: weather, merchant and
    nonprofit profiles, event notices, no-news roundups, and stories touching on arrests or accidents (`stories/desk.json`
    is the editor's allow, skip and corrections list). Look: `stories/clipping.css`. The morning task is unchanged.
    Next: the Clipping File, a search page for the back file, linked from the footer and archive, not the front page.

## Standing rules that don't change
Accuracy over speed. Real sources, linked. Corrections printed, never silently rewritten.
The horoscope is the only invented content in the paper. No relation to the historical
Nevada City Nugget beyond admiration.
Accessibility (Todd, Dec 8, 2026: "all the trappings for people with disabilities"): every page is
`<main class="wrap">`, decorative `p.stars` carry `aria-hidden="true"`, images and drawings get real
alt text or are hidden as ornament, text meets WCAG AA contrast in light and dark, and new animations
stop under prefers-reduced-motion. The paper carries the ACCESSIBILITY CSS block and the skip link
(Morning prompt rule). Re-run an axe check on every page after any big design pass. Statement:
standards.html#accessibility.

## Top of the page (Nov 16, 2026)
- **Makeover done as CSS plus one script block, no task-prompt change.** The markup the morning task writes is
  unchanged. A "TOP OF PAGE" block at the end of the style block shrinks the Beta badge to a small clickable
  stamp (the "Fresh ink" words are hidden, not removed), tightens the masthead, and sets the first story of
  the first section (`#section-a`) big and centered. A "TOP OF PAGE" block at the end of the wire service
  script moves the email coupon, the circulation lines (and a milestone box) and the Inside strip to just
  under the lead story, and adds a slim nameplate bar that slides in once the masthead scrolls away.
- Both blocks live in the artifact's index.html and are carried forward with the rest of the page furniture.
  Changing the script means adding its new hash to the CSP in index.html here first.
- Anything placed between the banner and the first section (an Extra box, election returns) still sits
  above the lead story.
- Follow-ups the same day: the script trims a red line that opens with its own section's name
  ("Weather · Tuesday Night" becomes "Tuesday Night"), and the right masthead ear now reads "If you want to
  read about your town, read Today's Paper. Just visiting? Take the Visitor Guide", linking #section-a and
  visitor.html (Todd's pick; ear text is
  carried forward by the morning task; ears show on wide screens only).
