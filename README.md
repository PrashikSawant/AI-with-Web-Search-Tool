# 🔎 Day 23 — AI with Web Search Tool (DuckDuckGo)

Part of my **100-Day AI Engineering Bootcamp** Day 23 of building one AI project a day to become job-ready.

## 🤔 The Problem I Set Out to Solve

Yesterday I taught the AI it can't trust its own math. Today's lesson is the same idea, different flavor: the AI also can't trust its own sense of *time*. Its knowledge has a hard cutoff — anything after that date doesn't exist to it, frozen forever, unless I give it eyes onto the live internet. So today's goal was simple on paper: bolt on a web search tool, reuse yesterday's pattern, done by lunch.

It did not go that way. And honestly, the way it *didn't* go that way taught me more than a clean success would have.

## 🪲 The Three Things That Actually Broke

**1. The library renamed itself mid-research.**
I went looking for `duckduckgo-search`, the package everyone references. Installed it, ran one line of code, and got a deprecation warning: it's been renamed to `ddgs`. Five minutes lost, lesson learned — check for renames before trusting a tutorial's exact `pip install` line.

**2. I learned the hard way this isn't a real API — it's a scraper wearing an API's clothes.**
`ddgs` doesn't call an official, documented DuckDuckGo endpoint. It scrapes DuckDuckGo's actual search result pages. That means: no uptime guarantee, no rate-limit contract, nothing. I built the search function assuming it would sometimes just... fail. That assumption turned out to be correct, repeatedly, within the same testing session.

**3. The model itself broke its own tool call.**
This was the one I didn't see coming. Groq threw this back at me:
```
groq.BadRequestError: tool_use_failed
failed_generation: '<function=search_web{"query": "latest AI news today"}</function>'
```
Not my code's fault — the model generated malformed syntax *trying* to call my function. LLaMA 3.3 70B is fast, but apparently not flawless at the exact tool-calling grammar every single time. I added a fallback: if this specific error fires, retry the same question without tools, so the app degrades gracefully instead of crashing in front of a user.

## 🕵️ The Bug Inside the Fix

Here's where it got genuinely interesting. My fallback worked — no more crashes. But then I tested it with a real question: *"Who won Jordan vs Argentina in the 2026 World Cup?"*

The tool call failed (again — these things are flaky), so my fallback kicked in. And the model answered, very confidently:

> *"The 2026 FIFA World Cup has not occurred yet according to my knowledge cutoff... I cannot predict or confirm the outcome."*

Sounds reasonable. It's wrong. Today's date is 28 June 2026 — the tournament is happening *right now*. The model wasn't lying — it was reasoning correctly from data that's simply stale, and presenting that stale reasoning as current fact.

So I went back in and rewrote the fallback to explicitly tell the model: *"Live search failed. You do not have current information. Don't assume your training data is still accurate."*

Result, second attempt: the model said it couldn't confirm the *result* and to check a live source — genuinely better, properly hedged. But it still slipped in one residual line: *"the 2026 World Cup has not occurred yet according to my knowledge cutoff."* Still technically wrong about the event's timing, even while being correctly humble about not knowing the score.

**Partial fix. Real, honest progress — not 100%, and I'm naming that instead of hiding it.**

## ⚙️ What It Actually Does (when everything cooperates)

- 🔎 Calls a real web search for current events, prices, or time-sensitive questions
- 🧠 Answers general knowledge directly, skipping search when it's not needed
- 🛡️ Falls back to the model's own knowledge if search fails or the tool call itself is malformed — and now tells the model explicitly to be uncertain, not confidently wrong, when that fallback fires
- 📝 Always tells the user honestly whether an answer came from live search or from the model's memory

## 🛠️ Tech Stack

- **Python**
- **Groq API (LLaMA 3.3 70B)** — tool-calling enabled model
- **ddgs** (unofficial DuckDuckGo search wrapper)
- **Streamlit**

## 🚀 How to Run

```bash
git clone https://github.com/PrashikSawant/AI-with-Web-Search-Tool
cd Day23-WebSearchTool
python -m venv venv
.\venv\Scripts\activate
pip install -r requirements.txt
# Add GROQ_API_KEY to .env
streamlit run app.py
```

**Heads up:** search reliability genuinely varies request to request. That's not a bug in this code — it's the nature of an unofficial, scraped data source. The app is built to fail honestly rather than fail silently.

## 💡 What I Actually Learned

- An "API" you find in a tutorial isn't automatically a *stable* API — `ddgs` works, until it doesn't, and production systems need to plan for that gap from day one
- Tool calling can fail on the model's side, not just the code's side — that's a failure mode most beginner tutorials never show you
- The hardest bugs aren't always crashes. The most dangerous one here was *the AI being confidently, fluently wrong* — and that almost slipped past me because the fallback technically "worked" (no crash, clean message)
- Fixing a bug fully sometimes takes more than one pass — and saying "this is 80% fixed, here's the remaining edge case" is more honest, and more useful to a future reader of this code, than claiming it's perfect

## 🔮 What's Next

**Day 24 — Research Agent**, combining the calculator (Day 22) and web search (Day 23) tools into one multi-tool agent that decides which tool, or tools, a complex question actually needs.

## 👤 About Me

I'm Prashik, building one AI project a day for 100 days to become a job-ready AI Engineer. Follow my journey on [LinkedIn](https://www.linkedin.com/in/prashik-sawant-ds)
