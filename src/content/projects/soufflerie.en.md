---
translationKey: 'soufflerie'
lang: 'en'
slug: 'soufflerie'
name: 'Soufflerie: A Wind Tunnel of Synthetic Users for Web Products'
summary: 'A wind tunnel for web products: a population of synthetic users who use a product the way newcomers would, in a real browser and over several days, before the real ones arrive. Soufflerie is a code name.'
stack:
  - 'Synthetic users'
  - 'Real browser'
  - 'LLM'
  - 'CLI'
  - 'CI gate'
status: 'active'
links: []
publishState: 'published'
year: '2026'
highlights:
  - 'Each synthetic person knows only the hook that brought them and their own situation. Nobody tells them where to click, and they act on what a real browser shows them at their own screen size'
  - 'People are drawn from a described population: trade, age, device, network quality, ease with technology, disabilities, time available. The same draw can be replayed'
  - 'Patience is a budget that waiting, errors and confusion use up. When it runs out the person closes the tab, whatever the model driving them would like to do'
  - 'The engine enforces a slow network, a phone''s screen and touch keyboard, and a slow reader''s reading time'
  - 'A study lasts several days. Between visits people forget part of what they learned, and on return the tool measures how long they take to find their place again'
  - 'What one person tells a friend after a visit is all the next cohort knows of the product. A comparison group arrives without it'
  - 'Problems come out ranked by who they hit and how often, as counts, each backed by sessions replayable step by step. Rates appear only after calibration against the product''s real usage data'
  - 'Limits are enforced on the network: the product''s own site, allowed pages, forbidden actions blocked, costly actions capped, a budget that stops the spending, and proof of ownership before any test'
  - 'First real trial on the fictional product Notely, personas played by a real model: 0 of 16 went in on the first hook, 6 of 16 on the rewritten one, and 0 of those 6 got what they came for'
metrics:
  - value: '16'
    label: 'synthetic people in the first real trial'
  - value: '6'
    label: 'went in once the hook was rewritten, 0 before'
  - value: '5'
    label: 'findings no test written in advance was looking for'
architecture:
  caption: 'From a described population to a decision record'
  layers:
    - label: 'Operator'
      nodes:
        - 'cockpit'
        - 'command line'
        - 'CI gate'
    - label: 'Control plane'
      nodes:
        - 'study schedule'
    - label: 'Runners'
      nodes:
        - 'browser'
        - 'model'
        - 'user''s machine or cloud'
    - label: 'Network limits'
      nodes:
        - 'allowed pages'
        - 'blocked actions'
        - 'capped actions'
        - 'spending budget'
        - 'proof of ownership'
    - label: 'Extension points'
      nodes:
        - 'models'
        - 'browsers'
        - 'access methods'
        - 'data connectors'
        - 'ticket trackers'
    - label: 'Results'
      nodes:
        - 'ranked findings'
        - 'replayable sessions'
        - 'segments'
        - 'decision record'
gallery:
  - src: '/work/soufflerie/live.png'
    alt: 'The Live tunnel page of the cockpit on fictional example data: twelve personas using the fictional product Notely, each card with the person''s trade and device, what they just said and a patience bar'
    caption: 'Live tunnel: twelve synthetic people on the fictional product Notely, with what each one says and the patience they have left (example data)'
  - src: '/work/soufflerie/replay.png'
    alt: 'The replay of one session on fictional example data: a phone frame showing the Notely home page, a patience bar, and a timeline of nine steps from opening the home page to leaving during sign-up'
    caption: 'Replay: one session step by step, with what the person saw at their screen size and what they said (example data)'
  - src: '/work/soufflerie/findings.png'
    alt: 'The Findings page on fictional example data: a table of problems with the page concerned, who is hit, how often as counts such as 11 of 14, and a severity'
    caption: 'Findings: problems ranked by who they hit and how often, as counts, each with a session to watch (example data)'
---

Soufflerie is a code name, French for wind tunnel. This page is dated 5 December 2026, and on that date the software exists and runs. Software factories now ship features faster than anyone can check whether real people can use them. Tests say the code works. They do not say that a person understands the page, finds the button, or comes back next week. Soufflerie puts a population of synthetic users in front of a web product before the real ones arrive.

Each synthetic person knows only what a real newcomer would know: the hook that brought them, an ad line or a friend's sentence, and their own situation. Nobody tells them where to click. They see the product through a real browser, at their own screen size, and act on what they see. People are drawn from a described population, by trade, age, device, network quality, ease with technology, disabilities such as low vision or keyboard-only use, and time available, and the same draw can be replayed. Every person has patience that waiting, errors and confusion use up. When it runs out they close the tab, whatever the model driving them would like to do. Many never go in at all because the hook does not speak to them, and that is a result too. The engine enforces the mechanical constraints itself: a slow network is slow, a phone has a phone's screen and a touch keyboard, a slow reader takes the time to read.

A study lasts several days. Between visits people forget part of what they learned, may receive the product's e-mails, and decide whether to come back, and on a return visit the tool measures how long they take to find their place again. What one person tells a friend after a visit becomes the only thing the next cohort knows of the product, while a comparison group arrives without it.

A study produces problems ranked by who they hit and how often, each backed by sessions that can be replayed step by step with what the person saw, thought and said. It also shows who stayed and who left, by segment, and keeps a decision record of what to fix, what to keep and what to check again. A release can be gated on a study. Results are counts and ranks. Rates appear only once the synthetic population has been calibrated against the product's real usage data.

The limits sit on the network, where a model cannot argue: a study stays on the product's own site, on allowed pages, with forbidden actions such as deleting or paying blocked, costly actions capped, and a budget that stops the spending. A site can be tested only by someone who proved they own it, and the synthetic visitors identify themselves.

Soufflerie is made of a control plane that schedules the study, runners that play the visits with a browser and a model on the user's machine or in the cloud, one cockpit to set up studies and read results, a command line and a CI gate, and extension points for models, browsers, access methods, data connectors and ticket trackers.

The first real trial ran on Notely, a fictional note-taking product, with personas played by a real model. Sixteen people were given the hook "Ask your notes anything", and 0 of 16 went to look. With the hook rewritten for students, 6 of 16 went in, and 0 of those 6 got what they came for. Five findings came out, among them an answer that only repeated the question, and a "Delete my notes" button sitting next to "Ask" that made four of the six hesitate. No test written in advance was looking for these. The screenshots on this page show the cockpit on separate, fictional example data.
