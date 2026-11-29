# TaxSaveUSA: path to $100/day (6-month plan)

Goal: about $3,000/month of channel income by April 2027, the end of US tax season.

## Honest maths
YouTube Shorts pay roughly $0.02 to $0.10 per 1,000 views, so Shorts alone would need
1M+ US views a day. The plan therefore treats Shorts as the front door and earns mainly from:
1. Affiliate commissions (tax filing software, savings accounts, budgeting tools). Peak: Jan to Apr.
2. Long-form ads. Finance pays $8 to $15+ per 1,000 views, about 100x Shorts. Needs YouTube Partner Program (YPP).
3. A free tax checklist that builds an email list, then promoted offers.
4. Website ads (AdSense) once the site has steady traffic.

Realistic outcome: $100/day is a stretch goal. A good result in 6 months is $20 to $60/day,
with the peak in tax season. This plan maximises the chance of the top end.

## Phases
| Phase | Dates | Focus | Target |
|---|---|---|---|
| 1 Foundation | Oct to Nov 2026 | Fix token, post daily, finance-only niche, apply for affiliate programs, set up email list | 300 subs |
| 2 Traction | Dec 2026 | Study analytics, double down on best formats, long video weekly | 1,000 subs |
| 3 Tax season | Jan to Apr 2027 | Heavy tax content, affiliate links in every description, newsletter pushes | YPP + affiliates live, $2 to $5k/month |
| 4 Review | Apr 2027 | Keep what earned, cut the rest | $100/day average if tax season works |

## YouTube Partner Program
- Early tier (500 subs + 3 public uploads in 90 days): fan funding, no ads.
- Full ads: 1,000 subs plus either 4,000 public watch hours in 12 months or 10M Shorts views in 90 days.
- Long videos are the quickest way to watch hours. Keep the daily long video.

## Content pillars (widened 2026-10-22)
Core stays tax and money. Added: US trending news, tech, gadgets, science and space, and "coming up" dates
(Fed meetings, enrollment deadlines, tax dates; `content/upcoming.json`, add rows monthly from official sources).
Shorts rotate across all pillars; tax tip every 6th Short. Long videos by weekday (`WEEKDAY_KIND` in
`scripts/generate_long.py`): Mon week ahead, Tue tax explainer, Wed tech and gadgets, Thu science and space,
Fri trending news, Sat tax explainer, Sun trending news. Each pillar has its own playlist with a description.
Money category still requires a finance keyword (`FINANCE_STRICT`); other pillars are open but pass the safety filter.

## Content rules that raise earnings
- Money, tax, jobs, prices, housing, retirement, benefits only. Off-niche stories are skipped
  (`FINANCE_ONLY` in `scripts/trending.py`).
- Every Short and long video links to one resource (checklist or affiliate) with the disclosure line.
- Facts from primary sources (IRS, SSA, CFPB) for tax content. Trending stories credited to their publisher.
- Do not use clickbait or false urgency: it hurts watch time and risks demonetisation.

## Automated now
- Posting mix, pace review and playlists (see `config/rollout.json`, `scripts/analytics_pace.py`).
- Links and disclosure added from `config/monetization.json` to every video description and the website.

## Needs the owner (accounts only you can create)
1. Refresh the YouTube token (blocks all posting).
2. Turn on GitHub Pages (`docs` folder).
3. Sign up for affiliate programs (tax software, savings, budgeting) via marketplaces such as Impact or CJ,
   then paste the links into `config/monetization.json`.
4. Create a free email list (Buttondown or MailerLite) and a free "2027 tax checklist" PDF; paste the signup link in `config/monetization.json`.
5. Apply for AdSense on the website once it has about 30 posts.

## Weekly check (10 minutes)
Views per Short, subscribers, watch hours, clicks on links, revenue. `state/analytics.json` and `state/pace.json` hold the numbers.

## Growth reset 2026-11-29 (owner gave full control)
Diagnosis (week of 23 Nov): 2 subscribers, 1,986 total views, median 7.5 views on 22 posts a week. The generic tax tips
(business-owner tricks, one salary-tax card per income level) match no one's search, so YouTube never tests them on an audience.
The best post was a short money quote. Volume is not the problem. Match to demand is.

What changed:
1. 37 demand-led Shorts moved to the front of the queue (`demand-*` slugs in `content/topics.json`). Each title is a phrase US viewers
   search (from YouTube Studio Top searches and Content gaps): Social Security 2027 raise, savings interest tax, tax evasion vs avoidance,
   year-end deadlines (401k, FSA, RMD, HSA), Roth limits, credit card debt, mortgage rate math, how to save money, short-term cash options.
   Every figure is from IRS.gov or SSA.gov (checked 29 Nov 2026) or computed in the script note.
2. Hook first. The renderer keeps only the first ~34 words, so the first two sentences must carry the number and the payoff.
3. The 234 older topics (salary-tax tables, niche strategies) run after the demand queue.

Rules for the next review (every Sunday, `reports/LATEST.md`):
- Keep a topic family if its median views beat 2x the channel median. Write 5 more like it.
- Drop a family after 6 posts under 10 views.
- After 14 days (13 Dec): if median views are under 30, switch the Saturday long video to a Short-to-long combo on the best family
  and add 5 more Shorts a week from the winning family. If median is over 100, raise to 4 Shorts a day.
- Seasonal calendar: Dec year-end moves, Jan W-2 and filing opens, Feb refunds and EITC, Mar to Apr deadlines and extensions.
- Do not chase politics or news. Tax-law facts only from irs.gov, ssa.gov, cfpb.gov, fdic.gov.
