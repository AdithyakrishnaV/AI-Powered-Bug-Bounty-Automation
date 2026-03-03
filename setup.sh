#!/bin/bash
# ╔══════════════════════════════════════════════════════╗
# ║     BB GOD - One-Shot Setup Script                  ║
# ║     Installs all free tools for AI bug hunting      ║
# ╚══════════════════════════════════════════════════════╝

echo ""
echo "╔══════════════════════════════════════════════════════╗"
echo "║         BB GOD SETUP - Installing Everything         ║"
echo "╚══════════════════════════════════════════════════════╝"
echo ""

# ── Python packages ───────────────────────────────────────
echo "[*] Installing Python packages..."
pip install groq google-generativeai arjun --quiet

# ── Check Go is installed ─────────────────────────────────
if ! command -v go &> /dev/null; then
    echo "[!] Go not installed. Install from: https://go.dev/dl/"
    echo "    Then re-run this script."
    exit 1
fi

echo "[*] Installing Go-based recon tools..."

# ── ProjectDiscovery suite (all free/open source) ─────────
go install github.com/projectdiscovery/subfinder/v2/cmd/subfinder@latest
echo "  ✅ subfinder"

go install github.com/projectdiscovery/httpx/cmd/httpx@latest
echo "  ✅ httpx"

go install github.com/projectdiscovery/nuclei/v3/cmd/nuclei@latest
echo "  ✅ nuclei"

go install github.com/projectdiscovery/katana/cmd/katana@latest
echo "  ✅ katana"

go install github.com/projectdiscovery/naabu/v2/cmd/naabu@latest
echo "  ✅ naabu (port scanner)"

# ── Fuzzing ────────────────────────────────────────────────
go install github.com/ffuf/ffuf/v2@latest
echo "  ✅ ffuf"

# ── URL collection ─────────────────────────────────────────
go install github.com/tomnomnom/waybackurls@latest
echo "  ✅ waybackurls"

go install github.com/lc/gau/v2/cmd/gau@latest
echo "  ✅ gau"

go install github.com/tomnomnom/anew@latest
echo "  ✅ anew"

go install github.com/tomnomnom/qsreplace@latest
echo "  ✅ qsreplace"

# ── Screenshots ────────────────────────────────────────────
go install github.com/sensepost/gowitness@latest
echo "  ✅ gowitness"

# ── Nuclei templates ──────────────────────────────────────
echo "[*] Updating Nuclei templates..."
nuclei -update-templates -silent 2>/dev/null
echo "  ✅ nuclei templates updated"

# ── Create .env template ──────────────────────────────────
if [ ! -f ".env" ]; then
cat > .env << 'EOF'
# BB GOD API Keys - Free, no credit card needed
# Groq: https://console.groq.com/keys
GROQ_API_KEY=gsk_your_key_here

# Gemini: https://aistudio.google.com/app/apikey
GEMINI_API_KEY=AIza_your_key_here
EOF
echo "  ✅ Created .env template - add your free API keys!"
fi

echo ""
echo "╔══════════════════════════════════════════════════════╗"
echo "║  SETUP COMPLETE                                      ║"
echo "║                                                      ║"
echo "║  Next steps:                                         ║"
echo "║  1. Add API keys to .env file                        ║"
echo "║     Groq  → https://console.groq.com/keys            ║"
echo "║     Gemini→ https://aistudio.google.com/app/apikey   ║"
echo "║                                                      ║"
echo "║  2. Source keys & run:                               ║"
echo "║     source .env && python3 bb_god_online.py target.com║"
echo "╚══════════════════════════════════════════════════════╝"
echo ""
