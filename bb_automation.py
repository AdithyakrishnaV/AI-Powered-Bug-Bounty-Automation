import os
import sys
import re
import json
import subprocess
import datetime

# ─── Install check ────────────────────────────────────────────────────────────
try:
    from groq import Groq
except ImportError:
    print("[!] Missing: pip install groq")
    sys.exit(1)

try:
    import google.generativeai as genai
except ImportError:
    print("[!] Missing: pip install google-generativeai")
    sys.exit(1)

# ─── Config ───────────────────────────────────────────────────────────────────
GROQ_API_KEY   = os.environ.get("GROQ_API_KEY", "")
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")

if not GROQ_API_KEY:
    print("[!] Set GROQ_API_KEY environment variable")
    print("    Get free key: https://console.groq.com/keys")
    sys.exit(1)

if not GEMINI_API_KEY:
    print("[!] Set GEMINI_API_KEY environment variable")
    print("    Get free key: https://aistudio.google.com/app/apikey")
    sys.exit(1)

# ─── AI Setup ─────────────────────────────────────────────────────────────────
groq_client = Groq(api_key=GROQ_API_KEY)
genai.configure(api_key=GEMINI_API_KEY)
gemini_model = genai.GenerativeModel("gemini-2.0-flash-exp")

HACKER_SYSTEM = """You are an elite bug bounty hunter with 10+ years experience on HackerOne and Bugcrowd.
You think offensively like an attacker. Given any recon data you:
1. Immediately identify the highest-value attack surface
2. Prioritize by bounty value: SSRF/RCE > Auth bypass > IDOR > SQLi > XSS > Info disclosure
3. Suggest EXACT commands to run - not generic advice
4. Flag specific CVEs for detected tech versions
5. Think about business logic flaws, not just technical bugs
6. Be ruthlessly specific, technical, and actionable - no fluff"""

conversation_history = []

# ─── AI Functions ─────────────────────────────────────────────────────────────
def groq_chat(msg, remember=True):
    """Fast inference - Llama 3.3 70B via Groq free tier (14,400 req/day)"""
    if remember:
        conversation_history.append({"role": "user", "content": msg})

    response = groq_client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[
            {"role": "system", "content": HACKER_SYSTEM},
            *conversation_history[-12:]  # Keep last 12 turns for context
        ],
        max_tokens=2048,
        temperature=0.3  # Lower = more focused/technical
    )

    reply = response.choices[0].message.content

    if remember:
        conversation_history.append({"role": "assistant", "content": reply})

    return reply


def gemini_chat(msg):
    """Large context window - Gemini 2.0 Flash (1M tokens free)
    Use for: big scan files, full JS analysis, complete reports"""
    try:
        response = gemini_model.generate_content(
            f"{HACKER_SYSTEM}\n\n{msg}"
        )
        return response.text
    except Exception as e:
        print(f"[!] Gemini error: {e}, falling back to Groq")
        return groq_chat(msg, remember=False)


def smart_ai(msg, data_size=0, task="analysis"):
    """Auto-select best free model based on context size"""
    if data_size > 4000 or task == "report":
        print("   [AI] Using Gemini (large context)")
        return gemini_chat(msg)
    else:
        print("   [AI] Using Groq/Llama3 (fast)")
        return groq_chat(msg)


# ─── Tool Runner ──────────────────────────────────────────────────────────────
def run(cmd, timeout=60):
    """Execute shell command, return output"""
    print(f"\n   ⚡ {cmd}")
    try:
        result = subprocess.run(
            cmd, shell=True, capture_output=True,
            text=True, timeout=timeout
        )
        output = result.stdout.strip() or result.stderr.strip()
        preview = output[:400] + "..." if len(output) > 400 else output
        if preview:
            print(f"   {preview}")
        return output
    except subprocess.TimeoutExpired:
        return "[timeout]"
    except Exception as e:
        return f"[error: {e}]"


def check_tool(tool):
    """Check if a tool is installed"""
    return subprocess.getoutput(f"which {tool}").strip() != ""


def tools_check():
    """Verify required tools are available"""
    tools = {
        "subfinder":  "go install github.com/projectdiscovery/subfinder/v2/cmd/subfinder@latest",
        "httpx":      "go install github.com/projectdiscovery/httpx/cmd/httpx@latest",
        "nuclei":     "go install github.com/projectdiscovery/nuclei/v3/cmd/nuclei@latest",
        "katana":     "go install github.com/projectdiscovery/katana/cmd/katana@latest",
        "waybackurls":"go install github.com/tomnomnom/waybackurls@latest",
        "gau":        "go install github.com/lc/gau/v2/cmd/gau@latest",
        "ffuf":       "go install github.com/ffuf/ffuf/v2@latest",
        "gowitness":  "go install github.com/sensepost/gowitness@latest",
    }
    print("\n🔧 TOOL CHECK:")
    missing = []
    for tool, install in tools.items():
        status = "✅" if check_tool(tool) else "❌"
        if status == "❌":
            missing.append((tool, install))
        print(f"   {status} {tool}")

    if missing:
        print("\n⚠️  MISSING TOOLS - Install with:")
        for tool, cmd in missing:
            print(f"   {cmd}")
        print()


# ─── Phase 1: Subdomain Recon ─────────────────────────────────────────────────
def phase_subdomain_recon(target):
    print(f"\n{'='*55}")
    print(f"  PHASE 1: SUBDOMAIN RECON")
    print(f"{'='*55}")

    subs = ""

    if check_tool("subfinder"):
        subs += run(f"subfinder -d {target} -silent -timeout 30")

    # Merge, deduplicate
    all_subs = list(set([s.strip() for s in subs.split('\n') if s.strip()]))
    sub_count = len(all_subs)

    print(f"\n   [+] Found {sub_count} subdomains")

    if sub_count == 0:
        print("   [!] No subdomains found. Check target or tool installation.")
        return subs, []

    ai_response = groq_chat(f"""
Target: {target}
Subdomains discovered ({sub_count} total):
{chr(10).join(all_subs[:80])}

Tasks:
1. Categorize each subdomain (api/admin/cdn/mail/dev/staging/prod/auth)
2. Which 10 are highest priority to attack first and WHY?
3. Any that look like internal/dev accidentally exposed?
4. What attack types fit each category?
""")

    print(f"\n🤖 AI ANALYSIS:\n{ai_response}")
    return '\n'.join(all_subs), all_subs


# ─── Phase 2: Live Host Detection ─────────────────────────────────────────────
def phase_http_probe(subs_text, target):
    print(f"\n{'='*55}")
    print(f"  PHASE 2: HTTP PROBE & TECH DETECTION")
    print(f"{'='*55}")

    if not check_tool("httpx"):
        print("   [!] httpx not installed - skipping")
        return ""

    # Write subs to temp file
    with open("/tmp/bb_subs.txt", "w") as f:
        f.write(subs_text)

    live = run(
        "httpx -l /tmp/bb_subs.txt -silent -title -tech-detect "
        "-status-code -content-length -timeout 10 2>/dev/null",
        timeout=120
    )

    if not live:
        print("   [!] No live hosts found")
        return ""

    ai_response = groq_chat(f"""
Live hosts for {target} with tech stack:
{live[:3000]}

Analyze:
1. List ALL tech versions - check each for known CVEs
2. Find admin panels, login pages, dashboards
3. Identify API endpoints (/api/, /v1/, /graphql, /rest/)
4. Find dev/staging with potentially weaker security
5. Give me 5 specific curl/httpx commands to run RIGHT NOW
""")

    print(f"\n🤖 AI ANALYSIS:\n{ai_response}")
    return live


# ─── Phase 3: Nuclei Vulnerability Scan ───────────────────────────────────────
def phase_nuclei_scan(subs_text, target):
    print(f"\n{'='*55}")
    print(f"  PHASE 3: NUCLEI VULNERABILITY SCAN")
    print(f"{'='*55}")

    if not check_tool("nuclei"):
        print("   [!] nuclei not installed - skipping")
        return ""

    # Update templates first (silent)
    run("nuclei -update-templates -silent 2>/dev/null", timeout=60)

    nuclei_out = run(
        "nuclei -l /tmp/bb_subs.txt "
        "-severity low,medium,high,critical "
        "-silent -no-color "
        "-timeout 10 2>/dev/null",
        timeout=300
    )

    if not nuclei_out or nuclei_out == "[timeout]":
        print("   [!] No nuclei findings (or timeout)")
        return ""

    print(f"\n   [+] Nuclei found results - sending to AI for triage...")

    # Use Gemini for large nuclei output
    ai_response = gemini_chat(f"""
Nuclei vulnerability scan results for {target}:

{nuclei_out}

For each finding:
1. TRUE POSITIVE or FALSE POSITIVE? (be decisive)
2. Severity justification
3. Estimated bounty value range ($)
4. Exact PoC steps to confirm it's real
5. Draft HackerOne report title

Sort by: highest bounty value first.
""")

    print(f"\n🤖 AI TRIAGE:\n{ai_response}")
    return nuclei_out


# ─── Phase 4: JavaScript Secret Hunting ───────────────────────────────────────
def phase_js_secrets(target):
    print(f"\n{'='*55}")
    print(f"  PHASE 4: JAVASCRIPT SECRET HUNTING")
    print(f"{'='*55}")

    if not check_tool("katana"):
        print("   [!] katana not installed - skipping")
        return []

    js_urls = run(
        f"katana -u https://{target} -silent -jc -depth 3 "
        f"-timeout 10 2>/dev/null | grep -E '\\.js($|\\?|#)' | sort -u | head -30",
        timeout=120
    )

    if not js_urls:
        print("   [!] No JS files found")
        return []

    js_list = [u.strip() for u in js_urls.split('\n') if u.strip()]
    print(f"   [+] Found {len(js_list)} JS files to analyze")

    secrets_found = []

    for url in js_list[:10]:  # Limit to 10 files
        content = run(f"curl -sk --max-time 10 '{url}' | head -c 3000")

        if not content or len(content) < 50:
            continue

        result = groq_chat(f"""
JS file: {url}
Content (first 3000 chars):
{content}

Hunt for:
- API keys/tokens (AWS, Google, Stripe, Twilio, etc.)
- Internal endpoints/URLs not meant to be public
- GraphQL queries with sensitive operations
- S3 bucket names
- Hardcoded credentials (user/pass)
- Debug/admin endpoints
- JWT secrets

Format findings as:
CRITICAL: [finding]
HIGH: [finding]
INFO: [finding]
NONE: if nothing found
""", remember=False)

        has_finding = any(x in result for x in ['CRITICAL:', 'HIGH:', 'AWS', 'token', 'key', 'secret', 'password', 'bucket'])

        if has_finding:
            secrets_found.append({"url": url, "findings": result})
            print(f"\n🔑 FINDING IN: {url}")
            print(f"   {result[:300]}")

    print(f"\n   [+] JS scan complete. {len(secrets_found)} files with potential secrets.")
    return secrets_found


# ─── Phase 5: Parameter Discovery & Fuzzing ───────────────────────────────────
def phase_parameter_discovery(target):
    print(f"\n{'='*55}")
    print(f"  PHASE 5: PARAMETER DISCOVERY")
    print(f"{'='*55}")

    params = ""

    # Method 1: waybackurls
    if check_tool("waybackurls"):
        wb_params = run(
            f"echo {target} | waybackurls 2>/dev/null | "
            f"grep '=' | sort -u | head -60",
            timeout=60
        )
        params += wb_params

    # Method 2: gau (get all URLs)
    if check_tool("gau") and not params:
        gau_params = run(
            f"echo {target} | gau --subs 2>/dev/null | "
            f"grep '=' | sort -u | head -60",
            timeout=60
        )
        params += gau_params

    # Method 3: katana crawl for params
    if check_tool("katana") and not params:
        katana_params = run(
            f"katana -u https://{target} -silent -depth 3 2>/dev/null | "
            f"grep '=' | sort -u | head -40",
            timeout=90
        )
        params += katana_params

    if not params:
        print("   [!] No parameters found")
        return ""

    param_count = len([p for p in params.split('\n') if '=' in p])
    print(f"   [+] Found {param_count} parameterized URLs")

    ai_response = groq_chat(f"""
Parameterized URLs for {target}:
{params[:3000]}

Identify top 15 attack targets:

SSRF candidates (url=, redirect=, fetch=, dest=, host=, proxy=):
SQLi candidates (id=, user_id=, search=, query=, filter=):
XSS candidates (q=, search=, name=, msg=, comment=):
IDOR candidates (id=, uid=, account=, order=, file=):
Open Redirect (next=, return=, to=, goto=, redirect=):

For each: give exact ffuf/sqlmap/dalfox command with payload.
""")

    print(f"\n🤖 AI ANALYSIS:\n{ai_response}")
    return params


# ─── Phase 6: Directory Fuzzing ───────────────────────────────────────────────
def phase_dir_fuzzing(live_hosts_text, target):
    print(f"\n{'='*55}")
    print(f"  PHASE 6: DIRECTORY & ENDPOINT FUZZING")
    print(f"{'='*55}")

    if not check_tool("ffuf"):
        print("   [!] ffuf not installed - skipping")
        return

    # AI picks the best targets to fuzz
    targets_ai = groq_chat(f"""
Live hosts:
{live_hosts_text[:2000]}

Pick the TOP 3 most valuable hosts to directory fuzz.
Focus on: APIs, admin panels, unusual ports.
Return ONLY the URLs, one per line, nothing else.
""", remember=False)

    urls = [u.strip() for u in targets_ai.split('\n') if u.startswith('http')][:3]

    wordlist = "/usr/share/wordlists/dirb/common.txt"
    if not os.path.exists(wordlist):
        wordlist = "/usr/share/seclists/Discovery/Web-Content/common.txt"
    if not os.path.exists(wordlist):
        print("   [!] No wordlist found. Install: apt install seclists")
        return

    for url in urls:
        print(f"\n   [*] Fuzzing: {url}")
        fuzz_result = run(
            f"ffuf -u {url}/FUZZ -w {wordlist} "
            f"-mc 200,201,301,302,403 -silent -timeout 10 "
            f"-rate 50 2>/dev/null | head -30",
            timeout=120
        )

        if fuzz_result and len(fuzz_result) > 10:
            ai_fuzz = groq_chat(f"""
Directory fuzzing results for {url}:
{fuzz_result}

Which paths are most interesting?
- /admin, /api, /backup, /config, /.git, /swagger = HIGH value
- What should I check manually?
- Any paths that suggest misconfigs or sensitive files?
""", remember=False)
            print(f"\n🤖 {ai_fuzz}")


# ─── Report Writer ────────────────────────────────────────────────────────────
def generate_report(target, all_findings):
    print(f"\n{'='*55}")
    print(f"  GENERATING BUG BOUNTY REPORT")
    print(f"{'='*55}")

    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")

    # Full conversation summary for report
    report_prompt = f"""
You are writing professional bug bounty reports.
Target: {target}
Date: {datetime.datetime.now().strftime('%Y-%m-%d')}

Findings summary:
{json.dumps(all_findings, indent=2)[:5000]}

Full recon conversation:
{json.dumps(conversation_history[-20:], indent=2)[:5000]}

Write a complete bug bounty report with:

# Bug Bounty Report: {target}

## Executive Summary
[2-3 sentence overview of what was found]

## Findings

For each finding use this format:
### [SEVERITY] Finding Title
- **CVSS Score**: X.X
- **Affected URL**: 
- **Parameter/Vector**: 
- **Description**: 
- **Steps to Reproduce**:
  1. 
  2.
  3.
- **Impact**: [business impact focus]
- **Evidence**: [what was observed]
- **Remediation**: 

## Attack Surface Summary
[Overview of recon findings]

## Recommendations
[Top 5 security improvements]

Make this professional, clear, and suitable for HackerOne submission.
"""

    report_content = gemini_chat(report_prompt)

    # Save report
    report_file = f"bb_report_{target}_{timestamp}.md"
    with open(report_file, 'w') as f:
        f.write(f"# Bug Bounty Report - {target}\n")
        f.write(f"**Generated**: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
        f.write(report_content)

    print(f"\n   ✅ Report saved: {report_file}")

    # Also save conversation log
    log_file = f"bb_log_{target}_{timestamp}.json"
    with open(log_file, 'w') as f:
        json.dump({
            "target": target,
            "timestamp": timestamp,
            "findings": all_findings,
            "ai_conversation": conversation_history
        }, f, indent=2)

    print(f"   ✅ Full log saved: {log_file}")
    return report_file


# ─── Interactive Mode ─────────────────────────────────────────────────────────
def interactive_mode(target):
    """Chat with AI about the target after automated scan"""
    print(f"\n{'='*55}")
    print(f"  INTERACTIVE AI CHAT MODE")
    print(f"  Type 'quit' to exit, 'report' to generate report")
    print(f"{'='*55}\n")

    while True:
        try:
            user_input = input("🔍 You: ").strip()
        except (KeyboardInterrupt, EOFError):
            break

        if user_input.lower() in ['quit', 'exit', 'q']:
            break
        elif user_input.lower() == 'report':
            generate_report(target, {"manual_session": True})
            continue
        elif not user_input:
            continue

        response = groq_chat(f"[Target: {target}] {user_input}")
        print(f"\n🤖 AI: {response}\n")


# ─── Main ─────────────────────────────────────────────────────────────────────
def main():
    print("""
╔══════════════════════════════════════════════════════╗
║         BB GOD - AI Bug Bounty Automation            ║
║         Free: Groq/Llama3.3 + Gemini 2.0 Flash       ║
╚══════════════════════════════════════════════════════╝
""")

    # Get target
    if len(sys.argv) > 1:
        target = sys.argv[1].replace("https://", "").replace("http://", "").strip("/")
    else:
        target = input("🎯 Enter target domain (e.g. example.com): ").strip()
        target = target.replace("https://", "").replace("http://", "").strip("/")

    if not target:
        print("[!] No target specified")
        sys.exit(1)

    print(f"\n🎯 TARGET: {target}")
    print(f"⏰ Started: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    # Check tools
    tools_check()

    # Run all phases
    all_findings = {}

    subs_text, subs_list = phase_subdomain_recon(target)
    all_findings["subdomains"] = subs_list[:20]

    if subs_text:
        live_hosts = phase_http_probe(subs_text, target)
        all_findings["live_hosts"] = live_hosts[:500] if live_hosts else ""

        nuclei_results = phase_nuclei_scan(subs_text, target)
        all_findings["nuclei"] = nuclei_results[:1000] if nuclei_results else ""

        js_secrets = phase_js_secrets(target)
        all_findings["js_secrets"] = js_secrets

        params = phase_parameter_discovery(target)
        all_findings["parameters"] = params[:500] if params else ""

        if live_hosts:
            phase_dir_fuzzing(live_hosts, target)

    # Generate report
    report_file = generate_report(target, all_findings)

    print(f"""
{'='*55}
  ✅ HUNT COMPLETE
  Target: {target}
  Report: {report_file}
  
  Enter interactive mode to ask AI follow-up questions
  or manually test anything flagged above.
{'='*55}
""")

    # Drop into interactive chat
    interactive_mode(target)


if __name__ == "__main__":
    main()





