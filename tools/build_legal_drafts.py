import os
import json

ROOT = r"C:\Users\Agatka\.gemini\antigravity\scratch\uk-previews"
LEGAL_DIR = os.path.join(ROOT, "legal")
os.makedirs(LEGAL_DIR, exist_ok=True)

DOCS = [
    ("terms.html", "Terms and Conditions", "Governs purchases of ENTIU website templates (ZIP packages), customisation services, hosting, and domain registration. Includes clear renewal terms, delivery scope, and consumer rights."),
    ("privacy.html", "Privacy Policy (GDPR)", "Explains what personal data ENTIU collects, legal basis for processing, retention periods, third-party processors (e.g. Stripe), and user rights (access, export, correction, erasure)."),
    ("cookies.html", "Cookie Policy", "Details strictly necessary storage (cart, language, consent record) and optional categories (functional, analytics, marketing) which remain blocked without explicit user consent."),
    ("refunds.html", "Refund & Cancellation Policy", "Explains statutory EU/UK consumer withdrawal rights for digital content, explicit consent before immediate ZIP download, complaint/non-conformity handling, and subscription cancellation."),
    ("license.html", "Digital Product License", "Defines Standard Single-Site Commercial License vs Extended/Exclusive licenses. Clarifies permitted modifications, prohibition of template resale/redistribution, and third-party asset terms."),
    ("company.html", "Company Information & Seller Details", "Legal entity name, registered address, registration number, Tax/VAT ID, and complaint contact details — pending owner input before live global launch.")
]

TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{title} — ENTIU (Draft)</title>
  <meta name="robots" content="noindex, follow" />
  <script src="https://cdn.tailwindcss.com"></script>
</head>
<body class="bg-[#f6f6f7] text-zinc-900 font-sans antialiased">
  <header class="border-b border-zinc-200 bg-white">
    <div class="mx-auto flex max-w-4xl items-center justify-between px-6 py-4">
      <a href="../index.html" class="font-extrabold tracking-tight text-zinc-950">ENTIU<span class="text-zinc-400 font-semibold">.store</span></a>
      <a href="../index.html" class="text-xs font-semibold text-zinc-600 hover:text-zinc-950">← Back to ENTIU</a>
    </div>
  </header>
  <main class="mx-auto max-w-4xl px-6 py-12">
    <div class="rounded-2xl border border-amber-300 bg-amber-50 p-4 text-xs font-semibold text-amber-950 mb-8">
      DRAFT DOCUMENT (v1.0) — Pending Seller Legal Entity Details &amp; Qualified Legal Review before final commercial activation.
    </div>
    <h1 class="text-3xl font-extrabold tracking-tight text-zinc-950">{title}</h1>
    <p class="mt-4 text-sm leading-relaxed text-zinc-600">{summary}</p>
    <section class="mt-8 rounded-2xl border border-zinc-200 bg-white p-6 space-y-4 text-sm text-zinc-700 leading-relaxed">
      <h2 class="text-base font-bold text-zinc-950">1. Seller Identification (To Be Completed by Owner)</h2>
      <p>Legal Entity Name: <code>[PENDING OWNER INPUT]</code><br/>
      Registered Address: <code>[PENDING OWNER INPUT]</code><br/>
      Registration / VAT ID: <code>[PENDING OWNER INPUT]</code><br/>
      Contact: <a href="mailto:legal@entiu.store" class="underline font-semibold">legal@entiu.store</a> · General: <a href="mailto:hello@entiu.store" class="underline font-semibold">hello@entiu.store</a></p>
      <h2 class="text-base font-bold text-zinc-950">2. Scope &amp; Transparency</h2>
      <p>ENTIU clearly distinguishes between static downloadable ZIP website templates and optional managed hosting/domain subscriptions. No hidden automatic renewals or unverified claims are permitted.</p>
      <h2 class="text-base font-bold text-zinc-950">3. Consumer Rights &amp; Complaints</h2>
      <p>Mandatory statutory consumer rights in the customer's jurisdiction apply. Customers may request data export, correction, deletion, or submit complaints directly through official support channels.</p>
    </section>
  </main>
</body>
</html>
"""

for fname, title, summary in DOCS:
    with open(os.path.join(LEGAL_DIR, fname), "w", encoding="utf-8") as f:
        f.write(TEMPLATE.format(title=title, summary=summary))

print(f"Created {len(DOCS)} draft legal documents in legal/.")
