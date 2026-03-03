# AI-Powered-Bug-Bounty-Automation

 Fully automated bug bounty pipeline that uses free online AI models (Groq/Llama3.3-70B + Gemini 2.0 Flash) to guide, analyze, and report your entire recon and vulnerability discovery workflow — no expensive API, no local GPU, no nonsense.

```
export GROQ_API_KEY="your_free_key"

export GEMINI_API_KEY="AIzaxxxxx"

python3 -m venv venv

source venv/bin/activate

```

---

## ⚡ What It Does

Chains together industry-standard open-source recon tools and feeds every result into AI for real-time analysis. The AI acts as your senior bug bounty mentor — it reads scan output, tells you what's worth attacking, generates PoCs, and writes your HackerOne report.

```
You run one command → AI guides everything → You collect the bounty
```

---

## 🗺️ Hunt Pipeline

```
Target Domain
     │
     ▼
┌─────────────────────────────────────────────────────────────┐
│  PHASE 1: Subdomain Recon                                   │
│  subfinder → AI categorizes & prioritizes by attack value   │
└──────────────────────────┬──────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────┐
│  PHASE 2: HTTP Probe & Tech Detection                       │
│  httpx → AI flags CVE-worthy versions, finds admin panels   │
└──────────────────────────┬──────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────┐
│  PHASE 3: Nuclei Vulnerability Scan                         │
│  nuclei → AI triages findings, estimates bounty value ($)   │
└──────────────────────────┬──────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────┐
│  PHASE 4: JavaScript Secret Hunting                         │
│  katana → AI hunts API keys, tokens, internal endpoints     │
└──────────────────────────┬──────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────┐
│  PHASE 5: Parameter Discovery                               │
│  waybackurls + gau → AI picks SQLi/SSRF/XSS targets        │
└──────────────────────────┬──────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────┐
│  PHASE 6: Directory Fuzzing                                 │
│  ffuf → AI selects high-value targets, reviews results      │
└──────────────────────────┬──────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────┐
│  AUTO REPORT: HackerOne-ready Markdown report generated     │
│  Full AI conversation log saved as JSON                     │
└──────────────────────────┬──────────────────────────────────┘
                           │
                           ▼
              💬 INTERACTIVE CHAT MODE
         Ask AI anything about the target
```

---

## 🤖 AI Models Used (All Free)

| Model | Provider | Free Tier | Used For |
|-------|----------|-----------|---------|
| **Llama 3.3 70B** | [Groq](https://console.groq.com) | 14,400 req/day | Fast recon analysis, command suggestions |
| **Gemini 2.0 Flash** | [Google AI Studio](https://aistudio.google.com) | 1,500 req/day | Large scan files, JS analysis, report writing |

Both require **no credit card** to sign up. The tool auto-selects the right model based on data size.

---

## 🔧 Tools Stack (All Free & Open Source)

| Tool | Purpose | Install |
|------|---------|---------|
| [subfinder](https://github.com/projectdiscovery/subfinder) | Subdomain enumeration | Go |
| [httpx](https://github.com/projectdiscovery/httpx) | HTTP probing + tech detection | Go |
| [nuclei](https://github.com/projectdiscovery/nuclei) | Vulnerability scanning | Go |
| [katana](https://github.com/projectdiscovery/katana) | JS crawling | Go |
| [ffuf](https://github.com/ffuf/ffuf) | Directory fuzzing | Go |
| [waybackurls](https://github.com/tomnomnom/waybackurls) | Historical URL params | Go |
| [gau](https://github.com/lc/gau) | Get all URLs | Go |
| [gowitness](https://github.com/sensepost/gowitness) | Screenshots | Go |

---

## 🚀 Quick Start

### 1. Clone the repo

```bash
git clone https://github.com/AdithyakrishnaV/AI-Powered-Bug-Bounty-Automation.git
cd AI-Powered-Bug-Bounty-Automation
```

### 2. Run setup (installs everything)

```bash
chmod +x setup.sh && ./setup.sh
```

### 3. Get your free API keys

| Service | Link | Time |
|---------|------|------|
| Groq | [console.groq.com/keys](https://console.groq.com/keys) | 30 seconds |
| Gemini | [aistudio.google.com](https://aistudio.google.com/app/apikey) | 30 seconds |

### 4. Add keys and hunt

```bash
# Add to .env file (created by setup.sh)
GROQ_API_KEY=gsk_your_key_here
GEMINI_API_KEY=AIza_your_key_here

# Source and run
source .env
python3 bb_automation.py target.com
```
### or
```
export GROQ_API_KEY="your_free_key"

export GEMINI_API_KEY="AIzaxxxxx"

python3 -m venv venv

source venv/bin/activate

./setup.sh

python3 bb_automation.py

```
---

## 💬 Interactive AI Chat Feature

After the automated scan completes, BB GOD drops you into an **interactive chat session** with the AI — with full context of everything found during the hunt.

```
╔══════════════════════════════════════════════════════╗
║  INTERACTIVE AI CHAT MODE                            ║
║  Type 'quit' to exit, 'report' to generate report   ║
╚══════════════════════════════════════════════════════╝

🔍 You: that /api/v2/users endpoint returned 403, how do i bypass it?

🤖 AI: Based on what I found - the target runs Apache with mod_security.
   Try these bypass techniques in order:
   
   1. Method override:
      curl -X POST https://target.com/api/v2/users -H "X-HTTP-Method-Override: GET"
   
   2. Path traversal bypass:
      curl https://target.com/api/v2/../v2/users
      curl https://target.com/%2Fapi%2Fv2%2Fusers
   
   3. IP spoof headers (common misconfiguration):
      curl https://target.com/api/v2/users -H "X-Forwarded-For: 127.0.0.1"
      curl https://target.com/api/v2/users -H "X-Real-IP: 127.0.0.1"
   
   Given the Varnish proxy in front (I saw it in phase 2), try:
      curl https://target.com/api/v2/users -H "X-Original-URL: /api/v2/users"
```

### Chat Commands

| Command | Action |
|---------|--------|
| `report` | Generate full HackerOne report from current session |
| `quit` / `exit` | End session |
| Any question | AI answers with full scan context |

### What You Can Ask the AI

```bash
# Exploitation guidance
"the login page has no rate limiting, how do I test for account takeover?"

# Payload generation  
"give me XSS payloads for the search parameter that bypass their WAF"

# Severity escalation
"this IDOR just reads data, how do I prove write access to increase bounty?"

# Report writing
"write the impact section for the SSRF I found on api.target.com"

# Recon follow-up
"I see they use Elasticsearch on port 9200, what should I check?"

# Bypass techniques
"the /admin path returns 403, give me 10 bypass techniques for nginx"
```

The AI **remembers everything from the scan** — all subdomains, tech stack, nuclei findings, JS secrets — so its answers are specific to your target, not generic.


---
## 📁 Project Structure

```
AI-Powered-Bug-Bounty-Automation/
├── bb_automation.py     # Main hunt engine
├── setup.sh              # One-shot tool installer
├── .env                  # Your API keys (gitignored)
├── .gitignore
├── README.md

```

---

## ⚙️ Configuration

You can customize behavior at the top of `bb_automation.py`:

```python
# Change AI aggression/focus
HACKER_SYSTEM = """Your custom prompt here..."""

# Swap models
model="llama-3.3-70b-versatile"   # or "llama-3.1-8b-instant" for faster/lighter

# Adjust scan depth
"-depth 3"    # katana crawl depth
"head -30"    # limit results
```

---

## ⚠️ Legal & Ethics

> **Only use on targets you have explicit written permission to test.**
> 
> This tool is for authorized bug bounty programs (HackerOne, Bugcrowd, Intigriti, etc.) and penetration testing with written scope agreements only.
>
> The author is not responsible for misuse. Unauthorized scanning is illegal.

**Before running:**
- Confirm the target is in-scope on the bug bounty platform
- Check the program's rules for automated scanning
- Some programs require you to notify them before scanning

---

## 🤝 Contributing

PRs welcome. Ideas for contribution:

- [ ] Add support for Anthropic/Claude API (free tier)
- [ ] GraphQL introspection phase
- [ ] Slack/Discord notification on critical findings  
- [ ] Automatic Burp Suite integration
- [ ] Docker container for clean isolated runs
- [ ] Support for multiple targets from file

---



<div align="center">

**Built for the bug bounty community. Hunt responsibly. Get paid. 🏆**

⭐ Star this repo if it helped you find a bug

</div>
