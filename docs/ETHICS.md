ETHICS.md

This project scrapes public pages on FanGraphs’ The Board to extract non-sensitive prospect metrics (e.g., FV, tool grades) and compute a simple “trend_score.” It does not log in, bypass paywalls, or copy narrative scouting text.

1) Legal analysis (with citations)

U.S. law

Computer Fraud and Abuse Act (CFAA), 18 U.S.C. §1030.
Accessing public pages without bypassing technical barriers is generally outside CFAA. See Van Buren v. United States, 593 U.S. ___ (2021) (narrowing “exceeds authorized access”) and hiQ Labs, Inc. v. LinkedIn Corp., 938 F.3d 985 (9th Cir. 2019); 31 F.4th 1180 (9th Cir. 2022) (scraping public profiles not CFAA where no circumvention).
Continuing after explicit blocking or technical measures can trigger liability (e.g., Facebook v. Power Ventures, 844 F.3d 1058 (9th Cir. 2016)).
Mitigation in this repo: no auth/cookies; stop on persistent 429/5xx; exponential backoff; single-threaded; polite User-Agent.

DMCA anti-circumvention, 17 U.S.C. §1201.
Do not defeat “technological measures” (no paywall/session bypass).
Mitigation: request only public URLs; no headless login flows.

Contract / Terms of Service.
ToS restrictions can create breach‐of‐contract risk and, in some cases, trespass-to-chattels arguments (compare eBay v. Bidder’s Edge, 100 F. Supp. 2d 1058 (N.D. Cal. 2000) with Intel v. Hamidi, 30 Cal.4th 1342 (Cal. 2003)).
Mitigation: review FanGraphs ToS; respect robots.txt; keep load low; provide a takedown contact.

Copyright.
Facts (numbers like FV, pitch grades, ages) are not copyrightable (Feist Publications, Inc. v. Rural Tel., 499 U.S. 340 (1991)).
But selection/arrangement and narrative text can be protected.
Mitigation: collect only atomic metrics; do not copy prose; add transformative outputs (trend_score, filters).

U.S. state privacy laws (illustrative): CCPA/CPRA (Cal. Civ. Code §1798.100 et seq.). If you qualify as a “business,” be transparent, avoid “selling/sharing” profiles, and honor deletion/access requests.
Mitigation: project outputs contain public professional metrics; no contact or sensitive data; provide removal channel.

Bottom line. Stay on public pages, don’t bypass controls, minimize data, transform it, keep load low, and document a contact path.

2) Impact on website operations

Potential impacts

Elevated server load or rate-limit triggers through rapid, parallel requests.
Hitting dynamic endpoints that are expensive to serve.
Confusing abuse protection if headers look like a botnet.

What the code already does
Respectful scraping: exponential backoff + jitter; retry cap; small post-success delay; single thread.
Clear identity: custom User-Agent.
Scope economy: org-scoped URLs to reduce extra page fetches; no headless browsers.

Additional recommended guardrails (easy to add)
Robots.txt check and optional crawl delay.
Caching (avoid duplicate fetches in a run).
Off-peak scheduling if you ever batch runs.
Hard caps (e.g., max pages / minute) with a “fail closed” policy.
Immediate cease on any explicit block or request from FanGraphs ops.

3) Privacy considerations for scraped data

Data we handle

Public, professional performance metrics for prospects (FV, tool grades, position, org).
No contact info, credentials, or sensitive categories.
Risks & mitigations
Personal data classification (GDPR/CCPA). Names + metrics can be personal data.
Mitigation: Legitimate-interests basis; metrics-only scope; publish a short “Data Use Notice” in README.md; provide an email for questions/removal.

Data minimization & purpose limitation.
Mitigation: Field allowlist; exclude narrative scouting prose; no cross-linking to non-public sources.

Security.
Mitigation: No cookies/tokens stored; version outputs in repo with least-privilege access; no raw request logs with IPs.

Retention.
Mitigation: Keep only current-season extracts; archive or aggregate older CSVs; process removals promptly.

4) Our team's ethical framework & Alternative approaches considered

We originally planned to scrape the prospect data from MLB.com. However, we found out that they prohibited web scraping in their terms of service and we knew we had to make a change. After doing some research on other websites with similar prospect data and checking ToS to see if they prohibited web scraping, we ended up with Fangraphs–The Board as our top choice.
Fangraphs is much more open to webscraping than MLB.com, as evident by the fact that their robots.txt file only has a few disallows and they do not prohibit web scraping in their ToS.

Ultimately, we believe that our project was done very ethically. We respected Fangraphs’ Robots.txt, did not violate their terms of service, and our scraper has no negative effects on the operations of their website. We only used public data, and we used the data in an ethical way – transforming it to provide a “trend score” to help users inform their purchase decisions. 
