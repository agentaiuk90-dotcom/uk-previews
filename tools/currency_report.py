"""
ENTIU GLOBAL 4.0 — AUTOMATED PLN CURRENCY PARITY REPORT
Compares all 20 storefront regions in js/i18n.js against PLN baseline and flags >3% deviation.
"""
import re
import os

ROOT = r"C:\Users\Agatka\.gemini\antigravity\scratch\uk-previews"
I18N_PATH = os.path.join(ROOT, "js", "i18n.js")
OUT_MD = os.path.join(ROOT, "docs", "ENTIU_CURRENCY_REPORT.md")

# Reference mid-market FX rates to 1 GBP (explicitly documented; update via live ECB/Stripe feed in P2)
GBP_TO_PLN = 5.00
REF_GBP_TO_CCY = {
    "en": ("GBP", 1.00), "en-us": ("USD", 1.27), "pl": ("PLN", 5.00), "de": ("EUR", 1.17),
    "es": ("EUR", 1.17), "pt": ("BRL", 7.20), "fr": ("EUR", 1.17), "it": ("EUR", 1.17),
    "nl": ("EUR", 1.17), "en-au": ("AUD", 1.94), "ar": ("AED", 4.66), "ru": ("RUB", 125.0),
    "zh": ("CNY", 9.18), "ja": ("JPY", 193.0), "ko": ("KRW", 1760.0), "hi": ("INR", 107.0),
    "sv": ("SEK", 13.4), "cs": ("CZK", 29.8), "tr": ("TRY", 43.5), "ro": ("RON", 5.82)
}

def parse_num(s):
    digits = re.sub(r"[^0-9.]", "", s)
    return float(digits) if digits else 0.0

def main():
    txt = open(I18N_PATH, "r", encoding="utf-8").read()
    rows = re.findall(r'code:\s*"([^"]+)",\s*label:\s*"([^"]+)".*?zip:\s*"([^"]+)",\s*turnkey:\s*"([^"]+)"', txt)
    base_zip_pln = 15 * GBP_TO_PLN      # 75.00 PLN
    base_tk_pln = 60 * GBP_TO_PLN       # 300.00 PLN

    lines = [
        "# ENTIU GLOBAL 4.0 — CURRENCY PARITY REPORT (PLN BASELINE)",
        "",
        f"**Baseline:** ZIP = £15 (~{base_zip_pln:.2f} PLN) | Turnkey = £60/yr (~{base_tk_pln:.2f} PLN) | Alert Threshold: `> 3.0%`",
        "**Note:** Static Stripe fallback links currently settle in GBP until server-side Stripe Checkout Sessions (`T-010`) are enabled.",
        "",
        "| Region | Currency | ZIP Price | ZIP in PLN | ZIP Diff | Turnkey Price | Turnkey in PLN | Turnkey Diff | Status |",
        "| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |"
    ]

    alerts = 0
    for code, label, zip_s, tk_s in rows:
        ccy, fx = REF_GBP_TO_CCY.get(code, ("GBP", 1.0))
        z_val = parse_num(zip_s)
        t_val = parse_num(tk_s)
        z_pln = (z_val / fx) * GBP_TO_PLN
        t_pln = (t_val / fx) * GBP_TO_PLN
        z_diff = ((z_pln - base_zip_pln) / base_zip_pln) * 100
        t_diff = ((t_pln - base_tk_pln) / base_tk_pln) * 100
        flag = abs(z_diff) > 3.0 or abs(t_diff) > 3.0
        if flag:
            alerts += 1
        st = "REVIEW (>3%)" if flag else "OK"
        lines.append(f"| `{code}` ({label.split('·')[0].strip()}) | {ccy} | {zip_s} | {z_pln:.1f} zł | {z_diff:+.1f}% | {tk_s} | {t_pln:.1f} zł | {t_diff:+.1f}% | **{st}** |")

    lines.append("")
    lines.append(f"**Summary:** {len(rows)} regions audited. {alerts} regions exceed ±3% psychological rounding threshold (intentional marketing price points vs strict FX parity — owner approval recommended).")

    with open(OUT_MD, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print(f"Generated {OUT_MD} ({len(rows)} regions, {alerts} >3% alerts).")

if __name__ == "__main__":
    main()
